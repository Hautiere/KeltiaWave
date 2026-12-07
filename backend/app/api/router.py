from fastapi import APIRouter

from app.api.routes.transcription_models import router as models_router
from app.record.routes import router as record_router
from app.live.routes import router as live_router
from app.subtitles.routes import router as subtitles_router
from app.transcribe.routes import router as transcribe_router
from app.transcribe.rhythm_routes import router as rhythm_router

api_router = APIRouter()
api_router.include_router(models_router)
api_router.include_router(transcribe_router)
api_router.include_router(rhythm_router)
api_router.include_router(record_router)
api_router.include_router(live_router)
api_router.include_router(subtitles_router)

from app.api.routes.upload_limits import router as upload_limits_router
api_router.include_router(upload_limits_router)

from app.transcribe.jobs import router as transcription_jobs_router
api_router.include_router(transcription_jobs_router)
