# Local Testing Guide (API + UI End-to-End)

This guide covers local setup and testing for the full Fraud Detection system, including a visual UI-based demo path.

## Prerequisites

- Python 3.10+ (project currently works with newer versions as well)
- `pip`
- macOS/Linux shell (`zsh`/`bash`) or equivalent terminal

## 1) Create and activate virtual environment

From project root:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
```

If `venv/` already exists, just activate it:

```bash
source venv/bin/activate
```

## 2) Install dependencies

```bash
pip install -r requirements.txt
```

## 3) Start backend API locally

```bash
python -m uvicorn inference:app --host 127.0.0.1 --port 8000
```

Expected endpoints:

- Health: `http://127.0.0.1:8000/health`
- Swagger docs: `http://127.0.0.1:8000/docs`

## 4) Start frontend UI (visual demo)

In a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Open:

- UI app: `http://localhost:3000`
- API docs: `http://127.0.0.1:8000/docs`

Recommended presentation view:

- Keep UI and Swagger side by side
- Submit a claim from UI, then verify endpoint response in Swagger

## 5) Run API smoke tests

Open a second terminal in project root and activate venv:

```bash
source venv/bin/activate
python test_api.py
```

Expected summary:

- `HEALTH: PASSED`
- `DOCS: PASSED`
- `PREDICT: PASSED`

## 6) Run integration tests

With backend still running:

```bash
source venv/bin/activate
python integration_test.py
```

This validates:

- Backend health response schema
- Single prediction contract
- Batch prediction contract

## 7) End-to-end presentation checklist

- Backend started and healthy (`/health`)
- Frontend running (`localhost:3000`)
- UI claim submitted successfully
- Fraud probability + risk tier displayed in UI
- `test_api.py` passed
- `integration_test.py` passed
- Swagger endpoints validated live during demo

## Optional: One-shot run (server + test + shutdown)

Use this when you want a single command for local verification:

```bash
source venv/bin/activate && nohup python -m uvicorn inference:app --host 127.0.0.1 --port 8000 > backend.log 2>&1 & sleep 8 && python test_api.py; pkill -f "uvicorn inference:app"
```

## Troubleshooting

- `Could not connect to API server`:
  - Ensure API process is running on port `8000`.
  - Recheck command: `python -m uvicorn inference:app --host 127.0.0.1 --port 8000`
- `403 Forbidden` or model startup errors:
  - Retry after full startup; first run may need model downloads.
  - If using model hub downloads frequently, set credentials/token env vars if needed.
- Slow first startup:
  - Initial model loading can take time; health endpoint will fail until startup completes.
- Port already in use:
  - Stop existing process on `8000` or start on another port and update test scripts accordingly.
- UI not loading:
  - Ensure `npm install` completed in `frontend/`.
  - Check dev server logs for port conflicts and run on another port if needed.

## Deactivate environment

```bash
deactivate
```
