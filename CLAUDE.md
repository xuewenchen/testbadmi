# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Badminton Video Analysis System - An AI-powered badminton technique analysis platform with:
- Backend: Python FastAPI with MediaPipe Pose for posture detection
- Frontend: WeChat Mini Program (native framework)
- Storage: Tencent Cloud COS (production) / local (development)
- Database: SQLite (dev) / MySQL (production planned)

The system analyzes badminton videos to detect technique issues and generate personalized training plans.

## Development Commands

### Backend (Python with uv)

```bash
cd backend

# Install dependencies (uv creates venv automatically with Python 3.11)
uv sync

# Run development server
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Run with main.py
uv run python main.py

# Add a new dependency
uv add package-name

# Run tests (when available)
uv run pytest
```

**Important**: Project uses Python 3.11 because MediaPipe doesn't support Python 3.13. uv will automatically install the correct version.

### Frontend (WeChat Mini Program)

Open WeChat Developer Tools, import the `miniprogram/` directory, and configure `app.js` baseUrl to point to your backend.

## Architecture

### Backend Directory Structure

```
backend/
├── app/
│   ├── api/              # FastAPI routes
│   ├── analysis/         # Video analysis engine
│   ├── database/         # SQLAlchemy models & config
│   ├── models/           # Pydantic models (if used)
│   └── services/         # External services (COS, WeChat)
└── main.py              # Application entry point
```

### Analysis Pipeline Flow

The video analysis process follows this sequence:

1. **Video Upload** (`app/api/upload.py`)
   - File stored locally or in Tencent COS
   - Video record created in database with status "pending"

2. **Background Analysis Task** (`app/api/analysis.py` -> `analyze_video_task()`)
   - Video status changes to "processing"
   - File is processed through the analysis pipeline

3. **Pose Detection** (`app/analysis/pose_detector.py`)
   - MediaPipe Pose extracts 33 body landmarks per frame
   - Key landmarks: shoulders (11,12), elbows (13,14), wrists (15,16), hips (23,24), knees (25,26), ankles (27,28)
   - Samples frames at 10 fps, limits to ~150 frames

4. **Trajectory Analysis** (`app/analysis/trajectory_analyzer.py`)
   - Kalman filtering smooths trajectories
   - Calculates velocity, acceleration, speed
   - Detects peaks for timing analysis
   - Joint angle calculations over time

5. **Rules-Based Analysis** (`app/analysis/badminton_rules.py`)
   - Evaluates grip, swing mechanics, body posture, timing
   - Applies expert-defined thresholds for each aspect
   - Generates `Issue` objects with severity and score impact
   - Calculates overall score (0-100)

6. **Diagnosis Engine** (`app/analysis/diagnosis.py`)
   - Maps issues to detailed explanations, causes, consequences
   - Categorizes by type (grip, swing, posture, timing)
   - Estimates fix difficulty and improvement time

7. **Suggestion Generation** (`app/analysis/suggestion_gen.py`)
   - Creates personalized training plans
   - Generates immediate feedback messages
   - Provides specific exercises for each issue type

### Analysis Thresholds

Key thresholds defined in `BadmintonRulesEngine.__init__()`:
- Grip angle: 15° (good), 30° (needs improvement)
- Swing arc: 120° (standard), 90° (minimum)
- Knee angle: 130-150° (optimal)
- Body rotation: 30-60° (good range)
- Balance variance: <0.05 (good), <0.10 (fair), >0.15 (poor)

### Database Models

Located in `app/database/config.py`:
- `User`: openid, nickname, avatar_url
- `Video`: filename, cos_url, status, keypoints_data, analysis_data, overall_score
- `Feedback`: user feedback on analysis accuracy
- `TrainingPlan`: personalized training plans

### API Endpoints

**Upload** (`/api/upload/`):
- `POST /video` - Upload video file
- `GET /status/{video_id}` - Check upload status
- `DELETE /video/{video_id}` - Delete video

**Analysis** (`/api/analysis/`):
- `POST /analyze/{video_id}` - Start analysis (background task)
- `GET /result/{video_id}` - Get complete result
- `GET /result/{video_id}/summary` - Get summary only
- `GET /result/{video_id}/diagnoses` - Get detailed diagnoses
- `GET /result/{video_id}/training` - Get training plan
- `GET /result/{video_id}/metrics` - Get metrics
- `GET /user/{user_id}/videos` - List user's videos

**User** (`/api/user/`):
- `POST /login` - WeChat login
- `GET /profile` - Get user profile
- `PUT /profile` - Update profile
- `POST /feedback` - Submit feedback
- `GET /stats/{user_id}` - Get user statistics

## Configuration

Environment variables (see `.env.example` for template):
- `DATABASE_URL` - SQLite or MySQL connection string
- `TENCENT_COS_SECRET_ID`, `TENCENT_COS_SECRET_KEY`, `TENCENT_COS_BUCKET`, `TENCENT_COS_REGION` - Object storage
- `WECHAT_APP_ID`, `WECHAT_APP_SECRET` - WeChat authentication
- `REDIS_URL` - For caching/queue (planned)

If COS/WeChat not configured, system falls back to local files and test user mode.

## Code Style

- Line length: 100 characters (Black/Ruff configured in `pyproject.toml`)
- Type hints used in `pose_detector.py` and analysis modules
- Dataclasses for structured data (Keypoint, FrameKeypoints, Issue, Diagnosis, etc.)

## Important Notes

1. **MediaPipe Limitations**: Requires Python 3.11. Do not upgrade to 3.13 without verifying MediaPipe support.

2. **Background Tasks**: Analysis runs via FastAPI `BackgroundTasks`. For production, consider Celery with Redis.

3. **Video Sampling**: Analysis samples at 10 fps and limits to ~150 frames (~15 seconds) for performance.

4. **Development Mode**: Without COS credentials, videos are saved to `backend/uploads/` directory.

5. **WeChat Integration**: Login endpoint returns test user when WeChat credentials not configured.

6. **Language**: Analysis content (diagnoses, suggestions) is in Chinese for the target audience.
