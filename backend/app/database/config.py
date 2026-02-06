"""
Database configuration and connection setup
"""
import os
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Text, JSON, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

# Get environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./badminton.db")

# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()


def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== DATABASE MODELS ====================

class User(Base):
    """User model for storing user information"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String(100), unique=True, index=True, nullable=False)
    nickname = Column(String(50))
    avatar_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    videos = relationship("Video", back_populates="user", cascade="all, delete-orphan")
    feedbacks = relationship("Feedback", back_populates="user", cascade="all, delete-orphan")


class Video(Base):
    """Video model for storing video metadata and analysis results"""
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    cos_url = Column(String(500))
    video_url = Column(String(500))  # Temporary URL for playback
    duration = Column(Float)  # Video duration in seconds
    fps = Column(Integer)  # Frames per second
    frame_count = Column(Integer)
    file_size = Column(Integer)  # File size in bytes
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Analysis results
    overall_score = Column(Float)
    analysis_data = Column(JSON)  # Full analysis results
    keypoints_data = Column(JSON)  # Extracted keypoints

    # Relationships
    user = relationship("User", back_populates="videos")
    feedback = relationship("Feedback", back_populates="video", uselist=False, cascade="all, delete-orphan")


class Feedback(Base):
    """Feedback model for user feedback on analysis results"""
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False)
    rating = Column(Integer)  # 1-5 stars
    is_accurate = Column(Boolean, default=True)
    issues_correct = Column(JSON)  # Which issues were correctly identified
    issues_missed = Column(JSON)  # Which issues were missed
    issues_wrong = Column(JSON)  # Which issues were incorrectly identified
    comments = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="feedbacks")
    video = relationship("Video", back_populates="feedback")


class TrainingPlan(Base):
    """Training plan model for storing personalized training plans"""
    __tablename__ = "training_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False)
    plan_data = Column(JSON)  # Training plan content
    phase = Column(String(50), default="phase_1")
    start_date = Column(DateTime, default=datetime.utcnow)
    estimated_weeks = Column(Integer, default=4)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User")
    video = relationship("Video")


# ==================== TENCENT COS CONFIGURATION ====================

class TencentCOSConfig:
    """Tencent Cloud COS configuration"""
    SECRET_ID = os.getenv("TENCENT_COS_SECRET_ID", "")
    SECRET_KEY = os.getenv("TENCENT_COS_SECRET_KEY", "")
    REGION = os.getenv("TENCENT_COS_REGION", "ap-guangzhou")
    BUCKET = os.getenv("TENCENT_COS_BUCKET", "")
    CDN_DOMAIN = os.getenv("TENCENT_COS_CDN_DOMAIN", "")

    @classmethod
    def is_configured(cls) -> bool:
        """Check if COS is properly configured"""
        return bool(cls.SECRET_ID and cls.SECRET_KEY and cls.BUCKET)


# ==================== WECHAT CONFIGURATION ====================

class WechatConfig:
    """WeChat Mini Program configuration"""
    APP_ID = os.getenv("WECHAT_APP_ID", "")
    APP_SECRET = os.getenv("WECHAT_APP_SECRET", "")
    TOKEN = os.getenv("WECHAT_TOKEN", "")
    ENCODING_AES_KEY = os.getenv("WECHAT_ENCODING_AES_KEY", "")

    @classmethod
    def is_configured(cls) -> bool:
        """Check if WeChat is properly configured"""
        return bool(cls.APP_ID and cls.APP_SECRET)


# ==================== REDIS CONFIGURATION ====================

class RedisConfig:
    """Redis configuration for caching and task queue"""
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
    REDIS_DB = int(os.getenv("REDIS_DB", 0))
    REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
