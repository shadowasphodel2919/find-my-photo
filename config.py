# config.py
import os
from pathlib import Path

ROOT = Path(__file__).parent.resolve()

# Data folders (can be overridden with env vars)
DATA_DIR = Path(os.environ.get("FMP_DATA_DIR", ROOT / "data"))
INDEX_DIR = Path(os.environ.get("FMP_INDEX_DIR", DATA_DIR / "index"))
LOG_DIR = Path(os.environ.get("FMP_LOG_DIR", DATA_DIR / "logs"))

# Index & metadata filenames (inside INDEX_DIR)
FAISS_INDEX_PATH = Path(os.environ.get("FMP_FAISS_INDEX", INDEX_DIR / "faiss.index"))
META_PATH = Path(os.environ.get("FMP_META", INDEX_DIR / "meta.jsonl"))
EMBEDDINGS_NPY = Path(os.environ.get("FMP_EMB_NPY", INDEX_DIR / "embeddings.npy"))

# Processed checkpoint file for Drive scanning
PROCESSED_IDS_PATH = Path(os.environ.get("FMP_PROCESSED", DATA_DIR / "processed_ids.txt"))

# Logging & stats files
LOG_JSONL = Path(os.environ.get("FMP_LOG_JSONL", LOG_DIR / "logs.jsonl"))
STATS_JSON = Path(os.environ.get("FMP_STATS_JSON", LOG_DIR / "stats.json"))

# Drive Service account JSON (expected location)
SERVICE_ACCOUNT_PATH = Path(os.environ.get("FMP_SA_JSON", ROOT / "service_account.json"))

# Drive API scopes used by indexer (read-only)
DRIVE_SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
]

# Embedding model settings (tunable)
EMBEDDING_DIM = int(os.environ.get("FMP_EMBED_DIM", 512))
MTCNN_IMAGE_SIZE = int(os.environ.get("FMP_MTCNN_SIZE", 160))

# Runtime settings
BATCH_SIZE = int(os.environ.get("FMP_BATCH_SIZE", 1))         # how many images to fetch at once (1 = sequential)
SAVE_EVERY = int(os.environ.get("FMP_SAVE_EVERY", 50))        # save index after N new vectors
MAX_DOWNLOAD_RETRIES = int(os.environ.get("FMP_MAX_DOWNLOAD_RETRIES", 3))

# FastAPI / server settings (if used)
API_HOST = os.environ.get("FMP_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("FMP_PORT", 8000))
DEBUG = os.environ.get("FMP_DEBUG", "false").lower() in ("1", "true", "yes")

# Helper: ensure dirs are Path objects
def ensure_paths():
    for p in (DATA_DIR, INDEX_DIR, LOG_DIR):
        p.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    ensure_paths()
    print("Project root:", ROOT)
    print("Data dir:", DATA_DIR)
    print("Index dir:", INDEX_DIR)
    print("Log dir:", LOG_DIR)
    print("Service account path:", SERVICE_ACCOUNT_PATH)
