"""
Singleton tracking two independent service-readiness flags.

_model_loaded     : memory bank is in RAM, FeatureExtractor is ready.
                    The service can produce a raw anomaly score.
_threshold_loaded : a threshold file has been loaded AND its artefact hash
                    matches the loaded bank. The service can produce a
                    binary normal/anomaly decision.

Both flags start False at process startup and are set only by InferenceService.
The health endpoint exposes them separately; no inference logic lives here.

Multi-worker note: each Uvicorn worker has its own process memory and therefore
its own copy of these flags. /health reflects the state of the worker that
handles that particular request, not the whole process pool.
"""

_model_loaded:     bool = False
_threshold_loaded: bool = False


# ── model_loaded ─────────────────────────────────────────────────────────────

def is_model_loaded() -> bool:
    """True only when the memory bank is in RAM and the NN index is built."""
    return _model_loaded


def set_model_loaded(value: bool) -> None:
    global _model_loaded
    _model_loaded = value


# ── threshold_loaded ──────────────────────────────────────────────────────────

def is_threshold_loaded() -> bool:
    """True only when a valid threshold with a matching artefact hash is loaded."""
    return _threshold_loaded


def set_threshold_loaded(value: bool) -> None:
    global _threshold_loaded
    _threshold_loaded = value


# ── Legacy alias used by existing tests ──────────────────────────────────────

def is_model_ready() -> bool:
    """
    Legacy alias.  Returns True only when BOTH model and threshold are loaded
    (i.e., the service can produce a binary decision).
    """
    return _model_loaded and _threshold_loaded


def set_model_ready(value: bool) -> None:
    """Legacy alias — sets both flags together."""
    set_model_loaded(value)
    set_threshold_loaded(value)
