"""Short HTTP requests for long Whisper jobs; result IDs are private bearer secrets."""
import asyncio
import json
import logging
import os
from pathlib import Path
import shutil
import time
from uuid import UUID, uuid4

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from app.core import save_and_validate_upload, whisper_available
from app.transcribe.service import transcribe_whisper_path

router = APIRouter(prefix="/api/transcribe/jobs", tags=["transcribe"])
_tasks: dict[str, asyncio.Task] = {}
_TTL = 86400
log = logging.getLogger(__name__)


def root():
    return Path(os.getenv("TRANSCRIPTION_JOBS_PATH", "data/transcription-jobs"))


def write_state(folder, payload):
    temporary = folder / 'state.tmp'
    temporary.write_text(json.dumps(payload), encoding='utf-8')
    temporary.replace(folder / 'state.json')


async def run_job(job_id, folder, filename, path, ext, lang):
    try:
        result = await transcribe_whisper_path(filename, path, ext, lang=lang)
        write_state(folder, {'status': 'completed', 'result': result})
    except Exception:
        log.exception('Whisper background job failed: %s', job_id)
        write_state(folder, {'status': 'failed', 'error': 'Whisper transcription failed.'})
    finally:
        shutil.rmtree(folder / 'input', ignore_errors=True)
        _tasks.pop(job_id, None)


@router.post('', status_code=202)
async def create_job(audio_file: UploadFile = File(...), lang: str = Query(..., pattern='^(br|cy)$')):
    if len(_tasks) >= 2:
        raise HTTPException(429, 'Whisper is busy. Please wait before submitting another file.')
    if not whisper_available(lang):
        raise HTTPException(503, 'Whisper model unavailable.')
    base = root()
    base.mkdir(parents=True, exist_ok=True)
    for folder in base.iterdir():
        if folder.is_dir() and folder.name not in _tasks and time.time() - folder.stat().st_mtime > _TTL:
            shutil.rmtree(folder, ignore_errors=True)
    job_id = uuid4().hex
    folder = base / job_id
    inputs = folder / 'input'
    inputs.mkdir(parents=True)
    # Reserve a slot before awaiting upload IO, preventing concurrent queue overflow.
    _tasks[job_id] = asyncio.current_task()
    try:
        filename, path, ext = await save_and_validate_upload(audio_file, str(inputs))
        write_state(folder, {'status': 'processing'})
        _tasks[job_id] = asyncio.create_task(run_job(job_id, folder, filename, path, ext, lang))
    except BaseException:
        _tasks.pop(job_id, None)
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return {'job_id': job_id}


@router.get('/{job_id}')
def read_job(job_id: UUID):
    key = job_id.hex
    folder = root() / key
    state = folder / 'state.json'
    if not state.exists():
        raise HTTPException(404, 'Transcription not found or expired.')
    if key not in _tasks and time.time() - folder.stat().st_mtime > _TTL:
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(404, 'Transcription expired.')
    payload = json.loads(state.read_text(encoding='utf-8'))
    if payload['status'] == 'processing' and key not in _tasks:
        return {'status': 'failed', 'error': 'Server restarted during transcription. Please submit again.'}
    return payload
