# Getting Started

## Environment Summary (verified at scaffold time)

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.11.0 | `C:\Users\...\Python311\python.exe` |
| pip | 26.2.1 | bundled with Python 3.11 |
| Node.js | v22.23.4 | installed via Kiro CLI — **npm not on PATH** (see below) |
| Git | 2.49.0 | available system-wide |

### ⚠️ npm not on PATH
Node v22 is present but was installed by the Kiro CLI for its own use and does not expose `npm` to the system shell.
Before working on the frontend you must install Node.js independently:

**Option A — Official installer (recommended)**
1. Download from https://nodejs.org (LTS, v20 or v22)
2. Run the installer — ensure "Add to PATH" is checked
3. Open a new PowerShell window and verify: `node -v && npm -v`

**Option B — nvm-windows**
1. Download from https://github.com/coreybutler/nvm-windows/releases
2. `nvm install 20` → `nvm use 20`

---

## Backend Setup

```powershell
# From the project root
cd backend

# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it (PowerShell)
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
Copy-Item .env.example .env
# Edit .env with your values (leave MODEL_WEIGHTS_PATH empty until Phase 2)

# 5. Run the development server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at:
- http://127.0.0.1:8000/health  — health check
- http://127.0.0.1:8000/docs   — Swagger UI (auto-generated)
- http://127.0.0.1:8000/redoc  — ReDoc

### Run backend tests

```powershell
# Inside the backend directory with .venv active
pytest
```

---

## Frontend Setup

> ⚠️ **The frontend is not yet runnable — it will be built in Phase 4.**
>
> Phase 1 only created the configuration files (`package.json`, `tsconfig.json`,
> `vite.config.ts`, `tailwind.config.js`). The React entry point (`index.html`,
> `src/main.tsx`, `src/App.tsx`) and all UI components are absent and will be
> added in Phase 4. Running `npm install` or `npm run dev` at this stage serves
> no purpose.
>
> Additionally, `npm` is not currently on the system PATH (see the note above).
> Both issues must be resolved before the frontend can be started.

The commands below are provided for reference and **will apply once Phase 4 is complete**:

```powershell
# From the project root — DO NOT run before Phase 4
cd frontend
npm install         # install dependencies
npm run dev         # start Vite dev server at http://localhost:5173
npm run type-check  # TypeScript check (no emit)
npm run lint        # ESLint — see note below
```

> **ESLint:** the configuration file `frontend/.eslintrc.cjs` exists and covers
> TypeScript, React hooks, and react-refresh rules. The `npm run lint` command
> has not been executed yet because npm is unavailable. It will be verified once
> npm is on the PATH and `npm install` has been run (Phase 4).

The dev server will proxy `/api` requests to the FastAPI backend at
http://127.0.0.1:8000 automatically (configured in `vite.config.ts`).

---

## Project Structure

```
innovation/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app factory
│   │   ├── config.py        # Settings (pydantic-settings)
│   │   ├── database.py      # Async SQLAlchemy engine + session
│   │   ├── routers/         # HTTP route handlers (Phase 3)
│   │   ├── models/          # ORM models + Pydantic schemas (Phase 3)
│   │   ├── services/        # Business logic (Phase 3)
│   │   └── ml/              # PyTorch model, training, evaluation (Phase 2)
│   ├── tests/
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/      # React components (Phase 4)
│   │   ├── pages/           # Route pages (Phase 4)
│   │   ├── services/        # Axios API client (Phase 5)
│   │   └── types/           # TypeScript interfaces (Phase 4)
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── postcss.config.js
│
├── data/
│   ├── raw/                 # Original dataset images (not committed)
│   └── processed/           # Preprocessed images / splits (not committed)
│
├── notebooks/               # Jupyter exploration notebooks (Phase 2)
├── docs/
├── .env.example
└── .gitignore
```

---

## Development Phases

| Phase | Scope |
|-------|-------|
| ✅ 1 | Scaffold + environment configuration |
| ⏳ 2 | ML pipeline: dataset analysis, model selection, training, evaluation |
| ⏳ 3 | FastAPI backend: inspection API, DB models, file upload |
| ⏳ 4 | React/TypeScript frontend: dashboard, inspection UI |
| ⏳ 5 | Frontend ↔ backend API integration |
| ⏳ 6 | Testing, debugging, documentation |

---

## Notes for Phase 2

- Model architecture will be chosen **after** dataset analysis, not before.
- The system handles **image classification** initially.
  Defect localisation (bounding boxes / anomaly maps) will be scoped separately
  if the dataset provides spatial annotations.
- `MODEL_WEIGHTS_PATH` in `.env` is intentionally empty until a model is trained.
  The API's `/health` endpoint reports `model_ready: false` in that state.
- Metrics will be defined to account for the cost of false negatives
  (missed defects), which is typically higher than false positives in
  quality-control contexts.
