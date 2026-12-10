import os
from pathlib import Path

# Keep HuggingFace model cache inside project backend directory so local runs
# and sandboxed verification share the exact same pre-downloaded weights.
MODEL_CACHE_DIR = Path(__file__).resolve().parent.parent.parent / ".model_cache"
MODEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(MODEL_CACHE_DIR))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
