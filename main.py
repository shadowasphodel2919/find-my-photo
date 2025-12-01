# main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from pydantic import BaseModel

from embedding_service import compute_embedding_from_bytes
from vector_index import FaissIndex
from drive_stream_indexer_service_account import process_drive_folder

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from googleapiclient.discovery import build
from google.oauth2 import service_account
from googleapiclient.http import MediaIoBaseDownload
import io
import mimetypes


app = FastAPI(title="FindMyPhoto")

index = FaissIndex()

# Serve frontend
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    return {"status": "ok", "total_vectors": index.count()}


@app.post("/search")
async def search(file: UploadFile = File(...), top_k: int = 5):
    contents = await file.read()
    try:
        emb = compute_embedding_from_bytes(contents)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Embedding failed: {e}")

    if index.count() == 0:
        return JSONResponse({"matches": [], "message": "Index is empty."})

    results = index.query(emb, top_k=top_k)
    for r in results:
        r["similarity"] = 1.0 / (1.0 + r["score"])
    return {"matches": results, "total_indexed": index.count()}

# Request body model
class FolderRequest(BaseModel):
    folderId: str

@app.post("/index_folder")
async def index_folder(req: FolderRequest):

    try:
        process_drive_folder(
            folder_id=req.folderId,
            processed_file="processed_ids.txt",
            batch_size=10,            # or DEFAULT_BATCH_SIZE
            save_every=25             # or DEFAULT_SAVE_EVERY
        )
        
        return {"status": "started", "folderId": req.folderId}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
SERVICE_ACCOUNT_FILE = "service_account.json"

def get_drive_service():
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    return build("drive", "v3", credentials=creds)


@app.get("/download/{file_id}")
def download_file(file_id: str):
    drive_service = get_drive_service()

    try:
        # Get file metadata (for file name + mime type)
        meta = drive_service.files().get(fileId=file_id, fields="id, name, mimeType, modifiedTime, thumbnailLink").execute()
        filename = meta["name"]
        mime_type = meta.get("mimeType") or mimetypes.guess_type(filename)[0] or "application/octet-stream"

        # Download file
        request = drive_service.files().get_media(fileId=file_id)
        file_stream = io.BytesIO()
        downloader = MediaIoBaseDownload(file_stream, request)

        done = False
        while not done:
            _, done = downloader.next_chunk()

        file_stream.seek(0)
        return StreamingResponse(file_stream,
            media_type=mime_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Error downloading file: {e}")
























































# # main.py
# from fastapi import FastAPI, UploadFile, File, HTTPException
# from fastapi.responses import JSONResponse
# from embedding_service import compute_embedding_from_bytes
# from vector_index import FaissIndex
# import uvicorn

# app = FastAPI(title="FindMyPhoto - Vector Search (local)")

# index = FaissIndex()

# @app.get("/health")
# async def health():
#     return {"status": "ok", "total_vectors": index.count()}

# @app.post("/search")
# async def search(file: UploadFile = File(...), top_k: int = 5):
#     contents = await file.read()
#     try:
#         emb = compute_embedding_from_bytes(contents)
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=f"Embedding failed: {e}")

#     if index.count() == 0:
#         return JSONResponse({"matches": [], "message": "Index is empty. Use index_folder.py to add images."})

#     results = index.query(emb, top_k=top_k)
#     # Convert L2 distance to a normalized similarity-ish score for basic UI (optional)
#     for r in results:
#         r["similarity"] = 1.0 / (1.0 + r["score"])
#     return {"matches": results, "total_indexed": index.count()}

# @app.post("/index_file")
# async def index_file(file: UploadFile = File(...), name: str | None = None):
#     contents = await file.read()
#     try:
#         emb = compute_embedding_from_bytes(contents)
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=f"Embedding failed: {e}")

#     metadata = {"path": None, "name": name or file.filename}
#     index.add(emb, metadata)
#     index.save()
#     return {"status": "ok", "total_vectors": index.count()}

# if __name__ == "__main__":
#     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
