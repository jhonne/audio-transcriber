"""FastAPI application for Audio Transcriber Web."""
import os
import sys
import uuid
import logging
from pathlib import Path
from typing import Optional, List

from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Response, Body
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
import asyncio
import json

from database import init_db, get_db, SessionLocal
from models import Job, JobStatus
from export import export_srt, export_vtt, export_json, export_txt, export_csv, export_md
from analyzer import Analyzer, create_analyzer


# ── Wire up project-root src/ package ──
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CLI_ROOT = PROJECT_ROOT / "cli"
sys.path.insert(0, str(CLI_ROOT))

logger = logging.getLogger("transcriber_backend")

# Mantém referência forte às tasks de background. Sem isso, o event loop só
# guarda uma referência fraca e o GC pode coletar a task antes de concluir.
_background_tasks: set[asyncio.Task] = set()


def _spawn_background(coro) -> asyncio.Task:
    task = asyncio.create_task(coro)
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return task


# ── Diarization config ──
HF_TOKEN = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN")

# ── Real transcription worker ──
TRANSCRIBER_AVAILABLE = False
DIARIZER_AVAILABLE = False
try:
    from src.transcriber import Transcriber
    from src.config import Config
    from src.diarizer import Diarizer
    TRANSCRIBER_AVAILABLE = True
    DIARIZER_AVAILABLE = True
    logger.info("WhisperX + Diarizer loaded successfully")
except Exception as exc:
    logger.warning(f"WhisperX/Diarizer unavailable: {exc}")

# Global transcriber instance (lazy-loaded) and lock for thread-safety
_transcriber: Optional[Transcriber] = None
_transcriber_lock = asyncio.Lock()


def _get_transcriber() -> Optional[Transcriber]:
    """Get or create the global Transcriber instance."""
    global _transcriber
    if _transcriber is None and TRANSCRIBER_AVAILABLE:
        config = Config()
        _transcriber = Transcriber(config)
    return _transcriber


def _update_job_db(job_id: int, status=None, progress=None, transcript=None, error_message=None, analysis=None):
    """Atomic helper to update a job row in the DB."""
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return
        if status is not None:
            job.status = status
        if progress is not None:
            job.progress = progress
        if transcript is not None:
            job.transcript = transcript
        if error_message is not None:
            job.error_message = error_message
        if analysis is not None:
            job.analysis = analysis
        db.commit()
    finally:
        db.close()


def _transcribe_sync(audio_path: str, use_diarize: bool = True) -> list[dict]:
    """Synchronous transcription + diarization wrapper (runs inside thread)."""
    transcriber = _get_transcriber()
    if transcriber is None:
        raise RuntimeError("Transcriber not available")
    result = transcriber.transcribe(audio_path)

    # Diarization if enabled and available
    if use_diarize and DIARIZER_AVAILABLE and HF_TOKEN:
        try:
            diarizer = Diarizer(hf_token=HF_TOKEN)
            result = diarizer.diarize(audio_path, result)
            logger.info("Diarization applied successfully")
        except Exception as exc:
            logger.warning(f"Diarization failed: {exc}. Using transcript without speakers.")

    segments = []
    for seg in result.get("segments", []):
        segments.append({
            "start": round(seg.get("start", 0.0), 2),
            "end": round(seg.get("end", 0.0), 2),
            "speaker": seg.get("speaker", "Unknown"),
            "text": seg.get("text", "").strip(),
        })
    return segments


async def process_job_real(job_id: int):
    """Real transcription worker using WhisperX (runs in background thread)."""
    try:
        # Mark as processing
        _update_job_db(job_id, status=JobStatus.PROCESSING, progress=10)

        # Retrieve audio file path and diarization setting
        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            audio_path = job.filename if job else None
            use_diarize = job.use_diarize if job else True
        finally:
            db.close()

        if not audio_path or not Path(audio_path).exists():
            raise FileNotFoundError(f"Audio file not found for job {job_id}")

        if not TRANSCRIBER_AVAILABLE:
            raise RuntimeError("WhisperX transcriber is not installed or failed to load")

        # Run heavy CPU/GPU work in a thread so the event loop stays free
        segments = await asyncio.to_thread(_transcribe_sync, audio_path, use_diarize)

        # Save result
        transcript_json = json.dumps(segments)
        _update_job_db(
            job_id,
            status=JobStatus.COMPLETED,
            progress=100,
            transcript=transcript_json,
        )
        logger.info(f"Job {job_id} completed – {len(segments)} segments")

    except Exception as exc:
        logger.exception(f"Transcription failed for job {job_id}")
        _update_job_db(
            job_id,
            status=JobStatus.ERROR,
            progress=0,
            error_message=str(exc),
        )


# ── Mock fallback (kept for reference / quick testing) ──
MOCK_TRANSCRIPT_SEGMENTS = [
    {"start": 0.0, "end": 4.2, "speaker": "Speaker 1", "text": "Olá, bem-vindos ao episódio doze do nosso podcast."},
    {"start": 4.2, "end": 8.5, "speaker": "Speaker 2", "text": "Obrigado por me convidarem. É um prazer estar aqui."},
    {"start": 8.5, "end": 14.1, "speaker": "Speaker 1", "text": "Hoje vamos falar sobre as últimas tendências em inteligência artificial."},
    {"start": 14.1, "end": 19.3, "speaker": "Speaker 2", "text": "Vamos explorar como os modelos de linguagem estão transformando várias indústrias."},
    {"start": 19.3, "end": 25.7, "speaker": "Speaker 1", "text": "A transcrição automática está tornando-se essencial para documentar reuniões e entrevistas."},
    {"start": 25.7, "end": 30.0, "speaker": "Speaker 2", "text": "Concordo plenamente. É uma revolução no modo como trabalhamos com conteúdo de áudio."},
]


async def process_job_mock(job_id: int):
    """Simulate transcription processing in background."""
    def update_job(status=None, progress=None, transcript=None):
        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if not job:
                return
            if status is not None:
                job.status = status
            if progress is not None:
                job.progress = progress
            if transcript is not None:
                job.transcript = transcript
            db.commit()
        finally:
            db.close()

    # Step 1: queued -> processing
    await asyncio.sleep(4)
    update_job(status=JobStatus.PROCESSING, progress=10)

    # Step 2: progress 40%
    await asyncio.sleep(5)
    update_job(progress=40)

    # Step 3: progress 70%
    await asyncio.sleep(5)
    update_job(progress=70)

    # Step 4: progress 90%
    await asyncio.sleep(4)
    update_job(progress=90)

    # Step 5: complete
    await asyncio.sleep(3)
    transcript_json = json.dumps(MOCK_TRANSCRIPT_SEGMENTS)
    update_job(status=JobStatus.COMPLETED, progress=100, transcript=transcript_json)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler - initializes database on startup."""
    init_db()
    yield


app = FastAPI(
    title="Audio Transcriber API",
    description="Backend API for audio/video transcription job management",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/ollama/models")
async def list_ollama_models():
    """List available models from local Ollama server."""
    try:
        import ollama
        response = ollama.list()
        models = []
        for m in response.models:
            name = getattr(m, 'model', None) or getattr(m, 'name', 'unknown')
            size = getattr(m, 'size', 0) or 0
            # Cloud/placeholder models have size < 1MB
            is_cloud = size < 1_000_000
            models.append({"name": name, "type": "cloud" if is_cloud else "local"})
        return {"models": models}
    except Exception as exc:
        return {"models": [], "error": str(exc)}


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "audio-transcriber-api"}


@app.get("/health")
async def health():
    """Detailed health check."""
    return {
        "status": "healthy",
        "database": "connected",
        "version": "1.0.0",
    }


# Upload configuration
UPLOAD_DIR = Path("./uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".mp4", ".mkv", ".flac", ".m4a"}
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB


def validate_file_extension(filename: str) -> bool:
    """Check if file extension is allowed."""
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
    use_diarize: bool = True,
    db: Session = Depends(get_db)
):
    """
    Upload an audio/video file for transcription.

    Returns job_id for tracking the transcription job.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    if not validate_file_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    file_ext = Path(file.filename).suffix.lower()
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = UPLOAD_DIR / unique_filename

    file_size = 0
    with file_path.open("wb") as buffer:
        while chunk := file.file.read(1024 * 1024):
            buffer.write(chunk)
            file_size += len(chunk)
            if file_size > MAX_FILE_SIZE:
                buffer.close()
                file_path.unlink()
                raise HTTPException(status_code=413, detail="File too large. Maximum size is 2GB")

    job = Job(
        filename=str(file_path),
        original_filename=file.filename,
        file_size=file_size,
        status=JobStatus.QUEUED,
        progress=0,
        use_diarize=use_diarize,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Start real transcription in background
    _spawn_background(process_job_real(job.id))

    return {
        "job_id": job.id,
        "filename": file.filename,
        "status": job.status.value,
        "created_at": job.created_at.isoformat(),
    }


# SSE event generator for job progress
async def event_generator(job_id: int, db: Session):
    """
    Generate SSE events for job progress.

    Polls database for job status changes and emits SSE events.
    """
    last_status = None
    last_progress = -1

    while True:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            yield {"event": "error", "data": "Job not found"}
            break

        # Emit event if status or progress changed
        if job.status != last_status or job.progress != last_progress:
            last_status = job.status
            last_progress = job.progress

            yield {
                "event": "status",
                "data": json.dumps({
                    "job_id": job.id,
                    "status": job.status.value,
                    "progress": job.progress,
                    "error_message": job.error_message,
                })
            }

        # Check if job completed or errored
        if job.status in (JobStatus.COMPLETED, JobStatus.ERROR):
            yield {
                "event": "done",
                "data": json.dumps({
                    "job_id": job.id,
                    "status": job.status.value,
                    "transcript": job.transcript if job.status == JobStatus.COMPLETED else None,
                })
            }
            break

        # Wait before next poll
        await asyncio.sleep(0.5)


@app.get("/api/jobs/{job_id}/stream")
async def stream_job_progress(job_id: int, db: Session = Depends(get_db)):
    """
    SSE endpoint for real-time job progress updates.

    Streams events: status, done, error
    """
    # Verify job exists
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return EventSourceResponse(event_generator(job_id, db))


@app.get("/api/jobs")
async def list_jobs(db: Session = Depends(get_db)):
    """List all jobs."""
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    return [job.to_dict() for job in jobs]


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: int, db: Session = Depends(get_db)):
    """Get job details by ID."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job.to_dict()


@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: int, db: Session = Depends(get_db)):
    """
    Delete a job and its associated file.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Delete file from disk if it exists
    try:
        file_path = Path(job.filename)
        if file_path.exists():
            file_path.unlink()
    except OSError:
        pass  # Ignore file deletion errors

    db.delete(job)
    db.commit()

    return {"message": "Job deleted successfully"}


@app.patch("/api/jobs/{job_id}/transcript", response_model=dict)
async def update_transcript(job_id: int, segments: list = Body(...), db: Session = Depends(get_db)):
    """
    Update job transcript segments (save edited transcript).

    Accepts an array of segment objects: {start, end, text, speaker?, words?}
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed. Current status: {job.status.value}"
        )

    job.transcript = json.dumps(segments)
    db.commit()

    return {"status": "ok", "segments_updated": len(segments)}


# ── Analysis worker ──────────────────────────────────────────────

class UploadRequest(BaseModel):
    use_diarize: bool = True


class AnalyzeRequest(BaseModel):
    model: str | None = None


async def process_analyze_job(job_id: int, model: str | None = None):
    """Run analysis on job transcript in background thread."""
    try:
        _update_job_db(job_id, status=JobStatus.PROCESSING, progress=5)

        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if not job or not job.transcript:
                raise ValueError("No transcript found")
            segments = json.loads(job.transcript)
            text = " ".join(seg.get("text", "") for seg in segments)
        finally:
            db.close()

        _update_job_db(job_id, progress=20)

        from analyzer import create_analyzer
        analyzer = create_analyzer(model=model)
        analysis = analyzer.analyze_to_string(text)

        _update_job_db(
            job_id,
            status=JobStatus.COMPLETED,
            progress=100,
            analysis=analysis,
        )
        logger.info(f"Analysis completed for job {job_id}")
    except Exception as exc:
        logger.exception(f"Analysis failed for job {job_id}: {exc}")
        _update_job_db(
            job_id,
            status=JobStatus.ERROR,
            progress=0,
            error_message=str(exc),
        )


@app.delete("/api/jobs/{job_id}/analysis")
async def delete_analysis(job_id: int, db: Session = Depends(get_db)):
    """Delete job analysis so it can be re-generated."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job.analysis = None
    db.commit()
    return {"job_id": job.id, "status": "ok", "message": "Analysis cleared — ready to re-analyze"}


@app.post("/api/jobs/{job_id}/analyze")
async def analyze_transcript(
    job_id: int,
    request: AnalyzeRequest | None = None,
    db: Session = Depends(get_db),
):
    """Trigger analysis on a job's transcript via local Ollama."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.transcript:
        raise HTTPException(status_code=400, detail="No transcript to analyze")
    # Allow analysis retry on errored jobs if transcript exists (transcription may have succeeded)
    if job.status == JobStatus.ERROR:
        logger.warning(f"Job {job_id} has error status but has transcript — allowing analysis retry")
    elif job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed. Current status: {job.status.value}"
        )

    model = request.model if request else None
    _spawn_background(process_analyze_job(job.id, model))
    return {"job_id": job.id, "status": "queued", "message": "Analysis started"}


# Export formats
VALID_FORMATS = {"srt", "vtt", "json", "txt", "csv", "md"}


@app.get("/api/export/{job_id}/{format}")
async def export_transcript(
    job_id: int,
    format: str,
    db: Session = Depends(get_db)
):
    """
    Export transcript in the specified format.

    Formats: srt, vtt, json, txt, csv
    """
    # Validate format
    format_lower = format.lower()
    if format_lower not in VALID_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format. Valid: {', '.join(VALID_FORMATS)}"
        )

    # Get job
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed. Current status: {job.status.value}"
        )

    if not job.transcript:
        raise HTTPException(status_code=400, detail="No transcript available")

    # Export based on format
    export_funcs = {
        "srt": export_srt,
        "vtt": export_vtt,
        "json": export_json,
        "txt": export_txt,
        "csv": export_csv,
        "md": export_md,
    }

    content = export_funcs[format_lower](job.analysis or job.transcript, job_id)

    # Set content type
    content_types = {
        "srt": "application/x-subrip",
        "vtt": "text/vtt",
        "json": "application/json",
        "txt": "text/plain",
        "csv": "text/csv",
        "md": "text/markdown",
    }

    return Response(
        content=content,
        media_type=content_types[format_lower],
        headers={
            "Content-Disposition": f'attachment; filename="transcript_{job_id}.{format_lower}"'
        }
    )