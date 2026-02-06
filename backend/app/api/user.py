"""
User API Routes

Handles user authentication, registration, and profile management.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database.config import get_db, User, WechatConfig

router = APIRouter()
security = HTTPBearer(auto_error=False)  # Disable auto_error for testing


# Pydantic models for request/response
class UserLoginRequest(BaseModel):
    code: str  # WeChat login code


class UserResponse(BaseModel):
    id: int
    openid: str
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None


class FeedbackRequest(BaseModel):
    video_id: int
    rating: int  # 1-5 stars
    is_accurate: bool = True
    issues_correct: Optional[list] = None
    issues_missed: Optional[list] = None
    issues_wrong: Optional[list] = None
    comments: Optional[str] = None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Get current user from authorization header.

    For production, this would verify JWT token.
    For development, returns user with id=1 or from header.
    """
    if not credentials:
        # For testing, return default user
        return db.query(User).filter(User.id == 1).first()

    # TODO: Implement proper JWT verification
    # For now, return user from token
    try:
        user_id = int(credentials.credentials)
        return db.query(User).filter(User.id == user_id).first()
    except (ValueError, AttributeError):
        return None


@router.post("/login", response_model=UserResponse)
async def wechat_login(
    request: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """
    WeChat mini-program login.

    Args:
        request: Login request with WeChat code
        db: Database session

    Returns:
        User information
    """
    if not WechatConfig.is_configured():
        # For development, create or return test user
        test_user = db.query(User).filter(User.openid == "test_openid").first()
        if not test_user:
            test_user = User(
                openid="test_openid",
                nickname="Test User",
                avatar_url="https://via.placeholder.com/100"
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
        return test_user

    # TODO: Implement WeChat login
    # 1. Call WeChat API to get openid and session_key
    # 2. Create or get user from database
    # 3. Return user with JWT token

    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="WeChat login not configured"
    )


@router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """
    Get current user profile.

    Args:
        current_user: Current authenticated user

    Returns:
        User profile
    """
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )

    return current_user


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    nickname: Optional[str] = None,
    avatar_url: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update user profile.

    Args:
        nickname: New nickname
        avatar_url: New avatar URL
        current_user: Current authenticated user
        db: Database session

    Returns:
        Updated user profile
    """
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )

    if nickname:
        current_user.nickname = nickname
    if avatar_url:
        current_user.avatar_url = avatar_url

    db.commit()
    db.refresh(current_user)

    return current_user


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    request: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submit feedback on analysis results.

    Args:
        request: Feedback request
        current_user: Current authenticated user
        db: Database session

    Returns:
        Feedback submission status
    """
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )

    # Validate rating
    if not 1 <= request.rating <= 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rating must be between 1 and 5"
        )

    # Create feedback record
    from app.database.config import Feedback
    feedback = Feedback(
        user_id=current_user.id,
        video_id=request.video_id,
        rating=request.rating,
        is_accurate=request.is_accurate,
        issues_correct=request.issues_correct,
        issues_missed=request.issues_missed,
        issues_wrong=request.issues_wrong,
        comments=request.comments
    )

    db.add(feedback)
    db.commit()
    db.refresh(feedback)

    return {
        "status": "success",
        "feedback_id": feedback.id,
        "message": "Feedback submitted successfully"
    }


@router.get("/stats/{user_id}")
async def get_user_stats(user_id: int, db: Session = Depends(get_db)):
    """
    Get user statistics.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        User statistics
    """
    from app.database.config import Video

    # Get user's videos
    videos = db.query(Video).filter(Video.user_id == user_id).all()

    # Calculate statistics
    total_videos = len(videos)
    completed_videos = [v for v in videos if v.status == "completed"]
    completed_count = len(completed_videos)

    if completed_count > 0:
        avg_score = sum(v.overall_score for v in completed_videos if v.overall_score) / completed_count
        max_score = max((v.overall_score for v in completed_videos if v.overall_score), default=0)
        min_score = min((v.overall_score for v in completed_videos if v.overall_score), default=0)
    else:
        avg_score = max_score = min_score = 0

    return {
        "user_id": user_id,
        "total_videos": total_videos,
        "completed_videos": completed_count,
        "average_score": round(avg_score, 1) if avg_score else None,
        "max_score": max_score,
        "min_score": min_score
    }
