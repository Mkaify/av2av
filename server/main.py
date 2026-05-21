import os
import uuid
import shutil
import asyncio
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, Optional, Literal

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

# Import project pipeline modules
# These live at the repo root alongside this server/ directory
import sys
REPO_ROOT = Path(__file__).resolve().parents[1]
# Ensure project root and bundled fairseq take precedence over site-packages
if str(REPO_ROOT) not in sys.path:
	sys.path.insert(0, str(REPO_ROOT))
FAIRSEQ_SRC = REPO_ROOT / "fairseq"
if FAIRSEQ_SRC.exists() and str(FAIRSEQ_SRC) not in sys.path:
	# This mirrors `PYTHONPATH=fairseq` used in CLI runs, ensuring our vendored fairseq is used
	sys.path.insert(0, str(FAIRSEQ_SRC))

# IMPORTANT: Avoid importing heavy pipeline modules at app import time.
# We import them lazily within the job runner to prevent startup crashes.


class CreateJobResponse(BaseModel):
	job_id: str
	status: str


class JobStatus(BaseModel):
	job_id: str
	status: Literal["queued", "running", "completed", "failed", "canceled"]
	progress: int
	message: Optional[str] = None
	result_url: Optional[str] = None


class JobRecord:
	def __init__(self, job_id: str):
		self.job_id = job_id
		self.status: str = "queued"
		self.progress: int = 0
		self.message: str = ""
		self.result_path: Optional[Path] = None
		self.error: Optional[str] = None
		self.cancelled: bool = False


app = FastAPI(title="av2av Web Backend", version="1.0")

app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

jobs: Dict[str, JobRecord] = {}
executor = ThreadPoolExecutor(max_workers=max(os.cpu_count() or 2, 2))


def _ffmpeg_bin() -> str:
	# Prefer bundled ffmpeg.exe/ffmpeg (repo root), else from PATH
	candidates = [
		REPO_ROOT / "ffmpeg.exe",
		REPO_ROOT / "ffmpeg",
	]
	for c in candidates:
		if c.exists():
			return str(c)
	found = shutil.which("ffmpeg")
	if found:
		return found
	raise RuntimeError("ffmpeg not found. Place ffmpeg.exe in repo root or add to PATH.")


def _run_ffmpeg_resize(src: Path, dst: Path, height: int) -> None:
	dst.parent.mkdir(parents=True, exist_ok=True)
	cmd = [
		_ffmpeg_bin(),
		"-y",
		"-i",
		str(src),
		"-vf",
		f"scale=-2:{height}",
		"-c:a",
		"copy",
		str(dst),
	]
	proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
	if proc.returncode != 0:
		raise RuntimeError(f"ffmpeg failed: {proc.stdout[-2000:]}")


def _run_pipeline(job: JobRecord, upload_path: Path, src_lang: str, tgt_lang: str, quality: int) -> None:
	try:
		job.status = "running"
		job.progress = 5
		job.message = "Preparing inputs"

		# Lazily import pipeline modules now that sys.path is set up
		from importlib import import_module
		preprocess_mod = import_module("preprocess")
		inference_mod = import_module("inference")

		# Create isolated job folder
		job_dir = REPO_ROOT / "jobs" / job.job_id
		job_dir.mkdir(parents=True, exist_ok=True)
		input_path = job_dir / "input.mp4"
		with upload_path.open("rb") as rf, input_path.open("wb") as wf:
			shutil.copyfileobj(rf, wf)

		if job.cancelled:
			job.status = "canceled"
			return

		# Resize using ffmpeg to requested quality (e.g., 240/360/480)
		job.message = f"Resizing video to {quality}p"
		resized_path = job_dir / f"resized_{quality}p.mp4"
		_run_ffmpeg_resize(input_path, resized_path, quality)
		job.progress = 20

		if job.cancelled:
			job.status = "canceled"
			return

		# Preprocess (lip generation, bbox)
		job.message = "Preprocessing (lip and face bbox)"
		preprocess_mod.process_video(str(resized_path))
		job.progress = 45

		if job.cancelled:
			job.status = "canceled"
			return

		# Inference (translation + lip sync)
		job.message = "Running inference"
		out_path = job_dir / "outvideo.mp4"
		args = type(
			"_Args",
			(),
			{
				"in_vid_path": str(resized_path),
				"out_vid_path": str(out_path),
				"src_lang": src_lang,
				"tgt_lang": tgt_lang,
				"modalities": "audio,video",
				"av2unit_path": str(REPO_ROOT / "models" / "mavhubert_large_noise.pt"),
				"utut_path": str(REPO_ROOT / "models" / "utut_sts_ft.pt"),
				"unit2av_path": str(REPO_ROOT / "models" / "unit_av_renderer.pt"),
				"cpu": True,
			},
		)()
		inference_mod.main(args)
		job.progress = 95

		# Done
		job.result_path = out_path
		job.message = "Completed"
		job.progress = 100
		job.status = "completed"
	except Exception as e:
		# Capture error message for API consumers
		job.error = str(e)
		job.status = "failed"
		job.message = f"Failed: {e}"
		job.progress = 100
		# Persist traceback for debugging
		try:
			import traceback
			job_dir = REPO_ROOT / "jobs" / job.job_id
			job_dir.mkdir(parents=True, exist_ok=True)
			(job_dir / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
		except Exception:
			pass


@app.get("/api/languages")
def get_languages():
	return {
		"languages": [
			{"code": "en", "name": "English"},
			{"code": "es", "name": "Spanish"},
			{"code": "fr", "name": "French"},
			{"code": "it", "name": "Italian"},
			{"code": "pt", "name": "Portuguese"},
		]
	}


@app.post("/api/jobs", response_model=CreateJobResponse)
async def create_job(
	file: UploadFile = File(...),
	src_lang: str = Form(...),
	tgt_lang: str = Form(...),
	quality: int = Form(240),
):
	if src_lang not in {"en", "es", "fr", "it", "pt"}:
		raise HTTPException(status_code=400, detail="Invalid src_lang")
	if tgt_lang not in {"en", "es", "fr", "it", "pt"}:
		raise HTTPException(status_code=400, detail="Invalid tgt_lang")
	if quality not in {240, 360, 480}:
		raise HTTPException(status_code=400, detail="Invalid quality; choose 240, 360, or 480")

	job_id = uuid.uuid4().hex[:12]
	job = JobRecord(job_id)
	jobs[job_id] = job

	uploads_dir = REPO_ROOT / "uploads"
	uploads_dir.mkdir(parents=True, exist_ok=True)
	upload_path = uploads_dir / f"{job_id}.mp4"
	# Persist uploaded file
	with upload_path.open("wb") as out_f:
		while True:
			chunk = await file.read(1024 * 1024)
			if not chunk:
				break
			out_f.write(chunk)

	loop = asyncio.get_event_loop()
	loop.run_in_executor(executor, _run_pipeline, job, upload_path, src_lang, tgt_lang, quality)

	return CreateJobResponse(job_id=job_id, status=job.status)


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
def get_job(job_id: str):
	job = jobs.get(job_id)
	if not job:
		raise HTTPException(status_code=404, detail="Job not found")
	result_url = None
	if job.result_path and job.result_path.exists():
		result_url = f"/api/jobs/{job_id}/result"
	status = "canceled" if job.cancelled and job.status not in {"completed", "failed"} else job.status
	return JobStatus(
		job_id=job.job_id,
		status=status,  # type: ignore
		progress=job.progress,
		message=job.message,
		result_url=result_url,
	)


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
	job = jobs.get(job_id)
	if not job:
		raise HTTPException(status_code=404, detail="Job not found")
	job.cancelled = True
	return JSONResponse({"ok": True})


@app.get("/api/jobs/{job_id}/result")
def get_result(job_id: str):
	job = jobs.get(job_id)
	if not job:
		raise HTTPException(status_code=404, detail="Job not found")
	if job.status != "completed" or not job.result_path or not job.result_path.exists():
		raise HTTPException(status_code=400, detail="Result not available")
	return FileResponse(
		path=str(job.result_path),
		filename=f"av2av_{job_id}.mp4",
		media_type="video/mp4",
	)


@app.get("/api/health")
def health():
	try:
		import importlib.util
		spec = importlib.util.find_spec("fairseq")
		origin = spec.origin if spec else None
	except Exception:
		origin = None
	return {"ok": True, "fairseq": origin, "repo_root": str(REPO_ROOT)}


