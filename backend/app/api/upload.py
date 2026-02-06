"""
Upload API Routes

Handles video uploads from WeChat mini-program users.
"""
import os
import uuid
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.config import get_db, TencentCOSConfig, Video, User
from app.services.cos_service import COSService

router = APIRouter()

# Initialize COS service
cos_service = COSService()


@router.post("/video", status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    user_id: int = None,
    db: Session = Depends(get_db)
):
    """
    Upload a video file for analysis.

    Args:
        file: Video file to upload
        user_id: User ID (optional, will be verified in production)
        db: Database session

    Returns:
        Upload result with video ID and status
    """
    # Validate file type
    allowed_extensions = ['.mp4', '.mov', '.avi', '.mkv']
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed types: {', '.join(allowed_extensions)}"
        )

    # Validate file size (max 100MB)
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
    file_size = 0
    content = await file.read()
    file_size = len(content)
    await file.seek(0)  # Reset file pointer

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds 100MB limit"
        )

    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}{file_ext}"

    # Check if COS is configured
    if TencentCOSConfig.is_configured():
        # Upload to Tencent COS
        try:
            cos_url = await cos_service.upload_file(unique_filename, content)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload file: {str(e)}"
            )
    else:
        # Save locally (for development)
        upload_dir = "uploads"
        os.makedirs(upload_dir, exist_ok=True)
        local_path = os.path.join(upload_dir, unique_filename)

        with open(local_path, "wb") as f:
            f.write(content)

        cos_url = f"/uploads/{unique_filename}"

    # Create database record
    video_record = Video(
        user_id=user_id or 1,  # Default to user 1 for testing
        filename=unique_filename,
        cos_url=cos_url,
        file_size=file_size,
        status="pending"
    )

    db.add(video_record)
    db.commit()
    db.refresh(video_record)

    return {
        "status": "success",
        "video_id": video_record.id,
        "filename": unique_filename,
        "file_size": file_size,
        "cos_url": cos_url,
        "message": "Video uploaded successfully"
    }


@router.get("/status/{video_id}")
async def get_upload_status(video_id: int, db: Session = Depends(get_db)):
    """
    Get the status of an uploaded video.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Video status information
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    return {
        "video_id": video.id,
        "filename": video.filename,
        "status": video.status,
        "created_at": video.created_at.isoformat(),
        "overall_score": video.overall_score
    }


@router.delete("/video/{video_id}")
async def delete_video(video_id: int, db: Session = Depends(get_db)):
    """
    Delete a video and its analysis results.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Deletion status
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    # Delete from COS if configured
    if TencentCOSConfig.is_configured() and video.cos_url:
        try:
            await cos_service.delete_file(video.filename)
        except Exception:
            # Log error but continue with database deletion
            pass

    # Delete database record
    db.delete(video)
    db.commit()

    return {
        "status": "success",
        "message": "Video deleted successfully"
    }
