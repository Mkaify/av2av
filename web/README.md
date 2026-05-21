# av2av-web

Dev quickstart

- Backend (Python, FastAPI):
  - Ensure project env is active (your existing `av2av_env`).
  - Install web backend deps:
    ```bash
    pip install -r server/requirements.txt
    ```
  - Run the server (from repo root):
    ```bash
    uvicorn server.main:app --host 0.0.0.0 --port 8000
    ```

- Frontend (Next.js):
  - Open a new terminal, `cd web`
  - Install deps:
    ```bash
    npm install
    ```
  - Set API base (optional; defaults to http://localhost:8000):
    ```bash
    # create web/.env.local (optional)
    # NEXT_PUBLIC_API_BASE=http://localhost:8000
    ```
  - Start dev:
    ```bash
    npm run dev
    ```

Usage

- Open http://localhost:3000
- Upload a video or record from webcam
- Choose source and target languages, and quality (240p safest)
- Track progress; download result when finished

Notes

- ffmpeg must be available. The server prefers `./ffmpeg.exe` at repo root, otherwise uses PATH.
- Jobs run in isolated folders under `./jobs/<id>`; uploads go to `./uploads`.
- CPU mode is used by default in the backend for compatibility with your environment.
*** End Patch***}      }}">

