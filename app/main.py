"""FastAPI application for PDF to PPTX conversion."""

import asyncio
import json
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.converter import convert_pdf_to_pptx, get_device

app = FastAPI(title="PDF to PPTX", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Job storage: job_id -> {"status", "progress", "message", "result_path", "error"}
jobs: dict[str, dict] = {}
JOBS_DIR = Path(__file__).parent.parent / "temp_jobs"
JOBS_DIR.mkdir(exist_ok=True)


def run_conversion(job_id: str, pdf_path: Path) -> None:
    """Run conversion in sync (blocking) and update job state."""
    try:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["message"] = "Conversion started"

        def progress_cb(step: str, message: str, pct: int) -> None:
            jobs[job_id]["progress"] = pct
            jobs[job_id]["message"] = message

        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()

        pptx_bytes = convert_pdf_to_pptx(pdf_bytes, progress_callback=progress_cb)

        out_path = JOBS_DIR / f"{job_id}.pptx"
        with open(out_path, "wb") as f:
            f.write(pptx_bytes)

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["message"] = "Conversion complete"
        jobs[job_id]["result_path"] = str(out_path)
    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)
        jobs[job_id]["message"] = f"Error: {e}"
    finally:
        pdf_path.unlink(missing_ok=True)


@app.post("/convert")
async def create_convert_job(file: UploadFile = File(...)) -> dict:
    """Upload PDF and start conversion. Returns job_id for SSE stream and result download."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "PDF file required")

    job_id = str(uuid.uuid4())
    pdf_path = JOBS_DIR / f"{job_id}.pdf"

    content = await file.read()
    with open(pdf_path, "wb") as f:
        f.write(content)

    original_filename = (file.filename or "document").rsplit(".", 1)[0] + ".pptx"
    jobs[job_id] = {
        "status": "pending",
        "progress": 0,
        "message": "Job created",
        "result_path": None,
        "error": None,
        "original_filename": original_filename,
    }

    asyncio.get_event_loop().run_in_executor(
        None, run_conversion, job_id, pdf_path
    )

    return {"job_id": job_id, "status": "pending"}


@app.get("/convert/{job_id}/events")
async def stream_convert_events(job_id: str):
    """SSE stream of conversion progress."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")

    async def event_generator():
        last_progress = -1
        while True:
            job = jobs.get(job_id)
            if not job:
                break
            status = job["status"]
            progress = job.get("progress", 0)
            message = job.get("message", "")

            if progress != last_progress or status in ("completed", "failed"):
                data = json.dumps({
                    "status": status,
                    "progress": progress,
                    "message": message,
                    "error": job.get("error"),
                })
                yield f"data: {data}\n\n"
                last_progress = progress

            if status == "completed":
                yield f"data: {json.dumps({'status': 'done', 'download_url': f'/convert/{job_id}/result'})}\n\n"
                break
            if status == "failed":
                break

            await asyncio.sleep(0.3)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/convert/{job_id}/result")
async def get_convert_result(job_id: str):
    """Download the converted PPTX file."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    job = jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(202, f"Conversion not ready: {job['status']}")
    path = job.get("result_path")
    if not path or not Path(path).exists():
        raise HTTPException(404, "Result file not found")
    filename = job.get("original_filename", "converted.pptx")
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename=filename,
    )


@app.post("/convert/sync")
async def convert_sync(file: UploadFile = File(...)):
    """Convert PDF to PPTX synchronously and return the file directly (no SSE)."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "PDF file required")

    content = await file.read()
    pptx_bytes = convert_pdf_to_pptx(content)
    filename = (file.filename or "document").rsplit(".", 1)[0] + ".pptx"

    return StreamingResponse(
        iter([pptx_bytes]),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/health")
async def health():
    """Health check with device info."""
    return {"status": "ok", "device": get_device()}


# Static files: dist/ for demo page
DIST_DIR = Path(__file__).parent.parent / "dist"
if DIST_DIR.exists():
    app.mount("/dist", StaticFiles(directory=str(DIST_DIR)), name="dist")


@app.get("/")
async def root():
    """Redirect to demo page."""
    return RedirectResponse("/dist/index.html")
