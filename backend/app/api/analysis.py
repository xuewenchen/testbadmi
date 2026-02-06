"""
Analysis API Routes

Handles video analysis requests and result retrieval.
"""
import os
import asyncio
from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.database.config import get_db, Video
from app.analysis.pose_detector import PoseDetector
from app.analysis.trajectory_analyzer import TrajectoryAnalyzer
from app.analysis.badminton_rules import BadmintonRulesEngine
from app.analysis.diagnosis import DiagnosisEngine
from app.analysis.suggestion_gen import SuggestionGenerator

router = APIRouter()


def analyze_video_task(video_id: int, db_session_factory):
    """
    Background task to analyze a video.

    Args:
        video_id: Video ID to analyze
        db_session_factory: Database session factory
    """
    db = db_session_factory()
    try:
        # Get video record
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            return

        # Update status to processing
        video.status = "processing"
        db.commit()

        # Determine file path
        if TencentCOSConfig.is_configured():
            # For production, download from COS
            from app.services.cos_service import COSService
            cos_service = COSService()
            temp_path = f"/tmp/{video.filename}"
            cos_service.download_file(video.filename, temp_path)
            video_path = temp_path
        else:
            # For development, use local file
            if video.cos_url.startswith("/uploads/"):
                video_path = f"uploads/{video.filename}"
            else:
                video_path = f"/tmp/{video.filename}"
                # Create a dummy file for testing
                os.makedirs(os.path.dirname(video_path), exist_ok=True)
                with open(video_path, 'wb') as f:
                    f.write(b'')  # Empty file for testing

        # Check if file exists
        if not os.path.exists(video_path):
            video.status = "failed"
            video.error_message = "Video file not found"
            db.commit()
            return

        # Extract video metadata
        import cv2
        cap = cv2.VideoCapture(video_path)
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        video.duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / video_fps if video_fps > 0 else 0
        video.fps = int(video_fps) if video_fps > 0 else 30
        video.frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.close()

        # Run pose detection
        pose_detector = PoseDetector(model_complexity=1)

        try:
            frame_keypoints, video_metadata = pose_detector.process_video(
                video_path,
                sample_fps=10,
                max_frames=150  # Limit to ~15 seconds of analysis
            )

            if not frame_keypoints:
                video.status = "failed"
                video.error_message = "No keypoints detected in video"
                db.commit()
                return

            # Save keypoints data
            video.keypoints_data = {
                "frame_count": len(frame_keypoints),
                "keypoints": [fk.to_dict() for fk in frame_keypoints[:50]],  # Save first 50 frames
                "metadata": video_metadata
            }

            # Run analysis
            rules_engine = BadmintonRulesEngine(fps=video.fps or 30)
            analysis_result = rules_engine.analyze_video(frame_keypoints, video_metadata)

            # Generate detailed diagnosis
            diagnosis_engine = DiagnosisEngine()
            diagnoses = diagnosis_engine.diagnose_issues(analysis_result.issues)
            diagnostic_report = diagnosis_engine.generate_diagnostic_report(
                diagnoses,
                analysis_result.overall_score
            )

            # Generate training plan
            suggestion_generator = SuggestionGenerator()
            training_plan = suggestion_generator.generate_training_plan(
                diagnoses,
                analysis_result.overall_score,
                weeks=4
            )
            immediate_feedback = suggestion_generator.generate_immediate_feedback(
                analysis_result.overall_score,
                len(analysis_result.issues)
            )

            # Save analysis results
            video.overall_score = analysis_result.overall_score
            video.analysis_data = {
                "result": analysis_result.to_dict(),
                "diagnoses": [d.to_dict() for d in diagnoses],
                "diagnostic_report": diagnostic_report,
                "training_plan": training_plan.to_dict(),
                "feedback": immediate_feedback
            }
            video.status = "completed"
            db.commit()

        except Exception as e:
            video.status = "failed"
            video.error_message = str(e)
            db.commit()
        finally:
            pose_detector.close()

            # Clean up temp file
            if os.path.exists(video_path) and "tmp" in video_path:
                os.remove(video_path)

    except Exception as e:
        # Catch any outer exceptions
        if 'video' in locals():
            video.status = "failed"
            video.error_message = f"Analysis error: {str(e)}"
            db.commit()
    finally:
        db.close()


from app.database.config import TencentCOSConfig


@router.post("/analyze/{video_id}", status_code=status.HTTP_202_ACCEPTED)
async def analyze_video(
    video_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Request analysis of an uploaded video.

    Args:
        video_id: Video ID to analyze
        background_tasks: FastAPI background tasks
        db: Database session

    Returns:
        Analysis request status
    """
    # Check if video exists
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    # Check if video is already being analyzed
    if video.status == "processing":
        return {
            "status": "already_processing",
            "video_id": video_id,
            "message": "Video is already being analyzed"
        }

    # Add background task
    from app.database.config import SessionLocal
    background_tasks.add_task(analyze_video_task, video_id, SessionLocal)

    return {
        "status": "started",
        "video_id": video_id,
        "message": "Analysis started in background"
    }


@router.get("/result/{video_id}")
async def get_analysis_result(video_id: int, db: Session = Depends(get_db)):
    """
    Get the analysis result for a video.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Complete analysis result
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
        "overall_score": video.overall_score,
        "analysis_data": video.analysis_data,
        "error_message": video.error_message
    }


@router.get("/result/{video_id}/summary")
async def get_analysis_summary(video_id: int, db: Session = Depends(get_db)):
    """
    Get a summary of the analysis result.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Analysis summary
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    if video.status != "completed" or not video.analysis_data:
        return {
            "video_id": video.id,
            "status": video.status,
            "message": "Analysis not completed yet"
        }

    analysis = video.analysis_data.get("result", {})
    feedback = video.analysis_data.get("feedback", {})

    return {
        "video_id": video.id,
        "filename": video.filename,
        "overall_score": video.overall_score,
        "level": feedback.get("level"),
        "message": feedback.get("message"),
        "color": feedback.get("color"),
        "issues_count": len(analysis.get("issues", [])),
        "summary": analysis.get("summary"),
        "recommendations": analysis.get("recommendations", [])
    }


@router.get("/result/{video_id}/diagnoses")
async def get_diagnoses(video_id: int, db: Session = Depends(get_db)):
    """
    Get detailed diagnoses for a video.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Detailed diagnoses
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    if video.status != "completed" or not video.analysis_data:
        return {
            "video_id": video.id,
            "status": video.status,
            "message": "Analysis not completed yet"
        }

    return video.analysis_data.get("diagnoses", [])


@router.get("/result/{video_id}/training")
async def get_training_plan(video_id: int, db: Session = Depends(get_db)):
    """
    Get the training plan for a video.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Training plan
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    if video.status != "completed" or not video.analysis_data:
        return {
            "video_id": video.id,
            "status": video.status,
            "message": "Analysis not completed yet"
        }

    return video.analysis_data.get("training_plan", {})


@router.get("/result/{video_id}/metrics")
async def get_metrics(video_id: int, db: Session = Depends(get_db)):
    """
    Get the metrics from analysis result.

    Args:
        video_id: Video ID
        db: Database session

    Returns:
        Analysis metrics
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    if video.status != "completed" or not video.analysis_data:
        return {
            "video_id": video.id,
            "status": video.status,
            "message": "Analysis not completed yet"
        }

    return video.analysis_data.get("result", {}).get("metrics", {})


@router.get("/user/{user_id}/videos")
async def get_user_videos(user_id: int, db: Session = Depends(get_db)):
    """
    Get all videos for a user.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        List of user's videos
    """
    videos = db.query(Video).filter(Video.user_id == user_id).order_by(Video.created_at.desc()).all()

    return {
        "user_id": user_id,
        "total_count": len(videos),
        "videos": [
            {
                "id": v.id,
                "filename": v.filename,
                "status": v.status,
                "overall_score": v.overall_score,
                "created_at": v.created_at.isoformat(),
                "duration": v.duration
            }
            for v in videos
        ]
    }
