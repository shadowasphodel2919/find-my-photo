# FindMyPhoto 📸🔍

A facial recognition vector search engine for photos stored in **Google Drive** or local directories.

FindMyPhoto extracts human faces from photos using **MTCNN**, computes 512-dimensional facial feature embeddings using **InceptionResnetV1 (vggface2)**, indexes them with **FAISS**, and enables instant search by face image.

---

## ⚡ Quick Start

### 1. Run with Docker Compose
```bash
# Ensure service_account.json is in project root
docker-compose up --build
```
Access the web UI at `http://localhost:8000`.

### 2. Run Locally (Python 3.10)
```bash
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3. Index a Google Drive Folder
In the Web UI at `http://localhost:8000`, paste your Google Drive Folder ID and click **Index**, or run via CLI:
```bash
python drive_stream_indexer_service_account.py --folder-id <GOOGLE_DRIVE_FOLDER_ID>
```

### 4. Search by Uploading an Image
Upload a photo of a face via the Web UI or curl:
```bash
curl -F "file=@samples/me.jpg" http://localhost:8000/search
```

---

## 📖 Complete Documentation

For detailed architecture, component breakdown, API endpoints, and configuration parameters, see [DOCUMENTATION.md](DOCUMENTATION.md).