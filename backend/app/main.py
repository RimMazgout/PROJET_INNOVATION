"""
FastAPI application entry point.
"""
from __future__ import annotations

import logging
import pathlib
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.ml import model_state

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan: load model at startup, unload at shutdown
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────────
    bank_path      = settings.model_weights_path
    threshold_path = settings.model_threshold_path

    if bank_path:
        try:
            from app.ml.inference import inference_service
            # Resolve relative paths from the backend/ directory
            base = pathlib.Path(__file__).resolve().parent
            bp   = pathlib.Path(bank_path)  if pathlib.Path(bank_path).is_absolute()  else base / bank_path
            tp   = pathlib.Path(threshold_path) if threshold_path and pathlib.Path(threshold_path).is_absolute() else (base / threshold_path if threshold_path else "")
            logger.info("Loading memory bank from %s", bp)
            inference_service.load(bp, tp)
            logger.info(
                "Model ready. model_loaded=%s threshold_loaded=%s",
                model_state.is_model_loaded(),
                model_state.is_threshold_loaded(),
            )
        except Exception as exc:
            logger.error("Failed to load model at startup: %s", exc)
    else:
        logger.warning(
            "MODEL_WEIGHTS_PATH not set. "
            "POST /api/v1/inspect will return 503 until the model is loaded."
        )

    yield  # server runs here

    # ── Shutdown ──────────────────────────────────────────────────────────────
    if model_state.is_model_loaded():
        from app.ml.inference import inference_service
        inference_service.unload()


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title="AI Industrial Quality Control System",
    version="0.2.0",
    description=(
        "REST API for AI-powered visual defect detection. "
        "Accepts image uploads and returns inspection results. "
        "Trained on VisA pcb1 only — results on other products are undefined."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
from app.routers.inspection  import router as inspection_router   # noqa: E402
from app.routers.ingredients import router as ingredients_router  # noqa: E402
from app.routers.date_check  import router as date_router         # noqa: E402
from app.routers.nutrition   import router as nutrition_router    # noqa: E402
app.include_router(inspection_router,  prefix="/api/v1")
app.include_router(ingredients_router, prefix="/api/v1")
app.include_router(date_router,        prefix="/api/v1")
app.include_router(nutrition_router,   prefix="/api/v1")

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", tags=["System"])
def health_check():
    """
    Returns the operational status of the API and the model.

    model_loaded     — memory bank is in RAM; raw scores available.
    threshold_loaded — threshold matches the loaded bank; binary decisions available.
    """
    return {
        "status":           "ok",
        "environment":      settings.app_env,
        "model_loaded":     model_state.is_model_loaded(),
        "threshold_loaded": model_state.is_threshold_loaded(),
        # Legacy field kept for backward compatibility with Phase 1 tests
        "model_ready":      model_state.is_model_ready(),
    }


# ---------------------------------------------------------------------------
# Static frontend (minimal HTML UI, no npm required)
# ---------------------------------------------------------------------------
# parents[2] from backend/app/main.py  = innovation/  (project root)
_static_dir = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "static"
if _static_dir.exists():
    app.mount("/ui", StaticFiles(directory=str(_static_dir), html=True), name="ui")
else:
    logger.warning("Static dir not found at %s — /ui will not be served.", _static_dir)
