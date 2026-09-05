# FindMyPhoto - Technical Documentation & User Guide

**FindMyPhoto** is a high-performance facial recognition and vector similarity search system designed for indexing and searching photos stored in **Google Drive** or local directories.

---

## 1. Executive Summary & Architecture

FindMyPhoto combines deep learning face detection/embedding models with vector search algorithms to let users upload a target face photo and instantaneously find matching photos across large photo collections.

```
┌─────────────────┐       ┌────────────────────────┐       ┌────────────────────────┐
│  Google Drive   │ ───>  │  Drive Stream Indexer  │ ───>  │ MTCNN Face Detection   │
│ (Remote Folder) │       │ (service_account / API)│       │ & Crop (160x160)       │
└─────────────────┘       └────────────────────────┘       └───────────┬────────────┘
                                                                       │
                                                                       ▼
┌─────────────────┐       ┌────────────────────────┐       ┌────────────────────────┐
│    FastAPI      │ <───  │    FAISS Vector Index  │ <───  │  InceptionResnetV1     │
│   Web Server    │       │ (faiss.index + metadata│       │ (512-d Face Embedding) │
└────────┬────────┘       └────────────────────────┘       └────────────────────────┘
         │
         ▼
┌─────────────────┐
│ Web Frontend UI │ (Search by uploaded image, view similarity score, download match)
└─────────────────┘
```

### Core Technologies

| Layer | Component / Library | Purpose |
| :--- | :--- | :--- |
| **Face Detection** | `facenet-pytorch` (`MTCNN`) | Detects human faces in images and crops/resizes them to 160x160 px. |
| **Face Embeddings**| `facenet-pytorch` (`InceptionResnetV1`) | Converts cropped faces into 512-dimensional feature vectors (`vggface2` weights). |
| **Vector Indexing**| `FAISS` (`IndexFlatL2`) | Performs fast exact nearest neighbor L2 vector distance search. |
| **Backend API**    | `FastAPI` + `Uvicorn` | REST endpoints for image search, folder indexing, download streaming, and health checks. |
| **Cloud Storage**  | `google-api-python-client` | Streams files from Google Drive using Service Accounts or OAuth2 credentials. |
| **Frontend UI**    | HTML5, JavaScript, Tailwind CSS | Single-Page Application (SPA) for indexing, image query preview, and results display. |
| **Containerization**| Docker & Docker Compose | Multi-stage Docker build pre-caching neural network weights. |

---

## 2. Directory & Component Breakdown

- **[config.py](config.py)**: Central configuration file managing environment variables (`FMP_DATA_DIR`, `FMP_INDEX_DIR`, `FMP_PORT`, batch sizes, model parameters).
- **[embedding_service.py](embedding_service.py)**: Loads MTCNN and InceptionResnetV1 PyTorch models. Processes raw image bytes, crops detected faces (or resizes as fallback), and outputs 512-dimensional `float32` vectors.
- **[vector_index.py](vector_index.py)**: Wrapper around FAISS (`IndexFlatL2`). Manages adding embeddings, querying top-k matches, and persisting index (`faiss.index`) and metadata (`meta.jsonl`).
- **[main.py](main.py)**: Primary FastAPI application entrypoint providing web routes and API endpoints.
- **[drive_stream_indexer_service_account.py](drive_stream_indexer_service_account.py)**: Indexer using Google Service Account credentials (`service_account.json`) to stream images directly into memory without writing temporary files to disk.
- **[drive_stream_indexer.py](drive_stream_indexer.py)**: Alternative Google Drive indexer utilizing OAuth2 User Credentials (`client_desktop.json`).
- **[index_folder.py](index_folder.py)**: CLI script for indexing local directory image files.
- **[Google.py](Google.py)** & **[google_service.py](google_service.py)**: Utility modules building Google Drive API service instances.
- **[templates/index.html](templates/index.html)**: Interactive web interface for uploading search photos and triggering Drive indexing.
- **[frontend.py](frontend.py)**: Flask wrapper script (alternative server entrypoint).
- **[Dockerfile](Dockerfile)** & **[docker-compose.yml](docker-compose.yml)**: Deployment configuration for running the application in a Docker container.
- **[automation_test.py](automation_test.py)**: Unit test suite for Google authentication helper methods.

---

## 3. How It Works (Detailed Data Flow)

### A. Indexing Workflow

1. **Fetch File Metadata**: The indexer queries Google Drive API for non-trashed files matching `mimeType: image/*` inside a target folder ID.
2. **Checkpoint Filter**: Checks `processed_ids.txt`. Skip files already indexed.
3. **In-Memory Streaming**: Downloads image files into a `io.BytesIO` memory buffer.
4. **Face Extraction**:
   - `MTCNN` scans the image for faces.
   - If a face is detected, it crops and normalizes the facial area.
   - If no face is detected, it falls back to resizing the whole image to 160x160 px.
5. **Embedding Vector Generation**: `InceptionResnetV1` generates a normalized 512-element vector.
6. **FAISS Storage**: Adds vector to FAISS L2 index and appends metadata (Drive ID, filename, mimeType, thumbnail link, timestamp) to `meta.jsonl`.
7. **Periodic Save**: Persists FAISS state to disk every N files (`SAVE_EVERY = 50`).

### B. Search & Download Workflow

1. **User Uploads Target Image**: User selects a query photo via the web UI or API endpoint `POST /search`.
2. **Vector Computation**: Server runs query image through MTCNN + InceptionResnetV1 pipeline to obtain target 512-d vector.
3. **Nearest-Neighbor Query**: `index.query(emb, top_k=5)` searches FAISS for closest L2 distance vectors.
4. **Score Normalization**: Converts L2 distance to similarity score:
   $$\text{similarity} = \frac{1}{1 + \text{score}}$$
5. **Response & Thumbnail Rendering**: Returns matched items with Drive metadata and thumbnail URLs.
6. **Direct Download**: Clicking "Download" calls `GET /download/{file_id}`, which streams the file from Google Drive via the Service Account directly to the user's browser.

---

## 4. How to Run

### Method 1: Running with Docker Compose (Recommended)

Docker Compose builds the environment, installs all PyTorch/OpenCV system dependencies, pre-caches model weights, and mounts persistent storage volumes.

#### 1. Place Credentials File
Ensure your Google Service Account key file is saved at the root directory as `service_account.json`:
```bash
cp path/to/your/key.json service_account.json
```

#### 2. Start Service
```bash
docker-compose up --build
```
The server will start at `http://localhost:8000`.

---

### Method 2: Running Locally (Python Virtual Environment)

#### 1. Environment Setup
Recommended Python version: **Python 3.10**.

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

#### 2. Configure Google Credentials
Place `service_account.json` in the root project folder.

#### 3. Run FastAPI Server
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Open your browser at `http://localhost:8000`.

---

### Method 3: Command-Line Indexing Tools

#### Indexing a Google Drive Folder via Service Account:
```bash
python drive_stream_indexer_service_account.py --folder-id <YOUR_GOOGLE_DRIVE_FOLDER_ID>
```

#### Indexing a Google Drive Folder via OAuth Desktop Client Credentials:
```bash
python drive_stream_indexer.py --folder-id <YOUR_GOOGLE_DRIVE_FOLDER_ID> --credentials client_desktop.json
```

#### Indexing Local Directory Photos:
```bash
python index_folder.py /path/to/local/photo/folder
```

---

## 5. API Reference

### `GET /`
- **Description**: Renders the web interface (`templates/index.html`).

### `GET /health`
- **Description**: Returns server status and total indexed vector count.
- **Response**:
```json
{
  "status": "ok",
  "total_vectors": 142
}
```

### `POST /search`
- **Description**: Upload a target photo file to find matching indexed faces.
- **Form Parameters**:
  - `file`: Image file (multipart/form-data)
  - `top_k` (query parameter, default = 5): Number of top matches to return.
- **Response Example**:
```json
{
  "matches": [
    {
      "score": 0.3542,
      "similarity": 0.7384,
      "metadata": {
        "drive_id": "1A2B3C4D5E6F7G8H9",
        "name": "vacation_2023.jpg",
        "mimeType": "image/jpeg",
        "thumbnailLink": "https://lh3.googleusercontent.com/..."
      }
    }
  ],
  "total_indexed": 142
}
```

### `POST /index_folder`
- **Description**: Trigger Google Drive folder indexing in background.
- **Request Body**:
```json
{
  "folderId": "1A2B3C4D5E6F7G8H9"
}
```
- **Response**:
```json
{
  "status": "started",
  "folderId": "1A2B3C4D5E6F7G8H9"
}
```

### `GET /download/{file_id}`
- **Description**: Downloads the specified file from Google Drive via the service account streaming proxy.

---

## 6. Running Tests

To run the automated authentication unit tests:

```bash
python automation_test.py
```

---

## 7. Troubleshooting & Key Notes

- **Empty Search Results**: Ensure images have been indexed first by supplying a Google Drive folder ID or running `index_folder.py`.
- **Google Drive Access Denied**: Make sure the target Google Drive folder is shared with the client email address inside `service_account.json`.
- **CUDA / CPU Execution**: By default, `embedding_service.py` automatically detects CUDA GPU availability (`torch.cuda.is_available()`). On CPU systems, standard CPU execution is used seamlessly.
