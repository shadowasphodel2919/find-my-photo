"""
drive_stream_indexer.py

Stream files from a Google Drive folder, compute embeddings in-memory, and index into FAISS.

Requirements:
 - google.py (Create_Service) in same folder (your existing helper)
 - embedding_service.py (compute_embedding_from_bytes)
 - vector_index.py (FaissIndex)
 - google-api-python-client installed

Usage:
    python drive_stream_indexer.py --folder-id <FOLDER_ID> \
        --batch-size 1 --save-every 50 --credentials client_desktop.json

Notes:
 - This streams files into memory (BytesIO) and deletes them immediately after embedding.
 - It writes checkpoints to processed_ids.txt so you can resume.
 - Ensure your FAISS index path is volume-mounted when running in Docker.
"""

import io
import argparse
import time
import json
import os
from typing import Set, List
from google_service import create_service_account_service


from Google import Create_Service
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.errors import HttpError

from embedding_service import compute_embedding_from_bytes
from vector_index import FaissIndex

# MIME types considered as images
IMAGE_MIME_PREFIX = "image/"

# Default values
DEFAULT_PAGE_SIZE = 1000
DEFAULT_SAVE_EVERY = 50
DEFAULT_BATCH_SIZE = 1  # sequential by default to be safe with rate-limits

def load_processed_ids(path: str) -> Set[str]:
    if not os.path.exists(path):
        return set()
    with open(path, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())

def append_processed_id(path: str, file_id: str):
    with open(path, "a", encoding="utf-8") as f:
        f.write(file_id + "\n")

def list_files_in_folder(service, folder_id: str, page_token: str = None) -> dict:
    q = f"'{folder_id}' in parents and trashed=false"
    try:
        resp = service.files().list(
            q=q,
            fields="nextPageToken, files(id, name, mimeType, modifiedTime, thumbnailLink)",
            pageSize=DEFAULT_PAGE_SIZE,
            pageToken=page_token
        ).execute()
        return resp
    except HttpError as e:
        print("Drive list error:", e)
        raise

def download_file_to_bytes(service, file_id: str) -> bytes:
    request = service.files().get_media(fileId=file_id)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        try:
            status, done = downloader.next_chunk()
        except HttpError as e:
            # sometimes Drive returns a 503/500 transient error
            print(f"Download error for {file_id}: {e}. Retrying in 2s.")
            time.sleep(2)
            continue
        if status:
            # optional: print progress percentage
            print(f"  download progress: {int(status.progress() * 100)}%")
    fh.seek(0)
    return fh.read()

def process_drive_folder(folder_id: str, processed_file: str,
                         batch_size: int = DEFAULT_BATCH_SIZE, save_every: int = DEFAULT_SAVE_EVERY,
                         scopes=None):
    if scopes is None:
        scopes = ['https://www.googleapis.com/auth/drive.readonly']

    service = create_service_account_service(
        json_key_file="service_account.json",
        api_name="drive",
        api_version="v3",
        scopes=scopes
    )


    index = FaissIndex()  # loads existing index if present
    processed_ids = load_processed_ids(processed_file)
    print(f"Loaded {len(processed_ids)} processed file ids from checkpoint.")

    total_processed = 0
    saved_since = 0

    page_token = None
    while True:
        resp = list_files_in_folder(service, folder_id, page_token)
        files = resp.get("files", [])
        print(f"Got {len(files)} files from Drive page. (page_token={page_token})")

        for f in files:
            file_id = f["id"]
            name = f.get("name", "")
            mime = f.get("mimeType", "")
            thumbnailLink = f.get("thumbnailLink", "")

            # Skip non-images
            if not mime.startswith(IMAGE_MIME_PREFIX):
                print(f"Skipping non-image: {name} ({mime})")
                continue

            # Skip processed
            if file_id in processed_ids:
                print(f"Skipping already-processed file: {name} ({file_id})")
                continue

            try:
                # Download in-memory
                print(f"Downloading {name} ({file_id}) ...")
                img_bytes = download_file_to_bytes(service, file_id)

                # Compute embedding
                print("Computing embedding ...")
                emb = compute_embedding_from_bytes(img_bytes)

                # Build metadata
                metadata = {
                    "drive_id": file_id,
                    "name": name,
                    "mimeType": mime,
                    "indexed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "thumbnailLink": thumbnailLink
                }

                # Add to index
                index.add(emb, metadata)
                processed_ids.add(file_id)
                append_processed_id(processed_file, file_id)

                total_processed += 1
                saved_since += 1
                print(f"Indexed {name} ({file_id}). Total indexed (this run): {total_processed}")

                # Save index periodically
                if saved_since >= save_every:
                    print("Saving FAISS index and metadata...")
                    index.save()
                    saved_since = 0

                # Optional: small sleep to avoid hitting API quotas
                time.sleep(0.1)

            except Exception as e:
                print(f"Failed processing file {name} ({file_id}): {e}")
                # don't crash whole run; continue with next file
                continue

        page_token = resp.get("nextPageToken")
        if not page_token:
            break
        else:
            print("Fetching next page...")

    # Final save
    print("Finished scanning folder. Saving index and metadata final time.")
    index.save()
    print(f"Completed. Total new files indexed: {total_processed}")
    print(f"Index now contains: {index.count()} vectors.")


def main():
    parser = argparse.ArgumentParser(description="Stream index Google Drive folder")
    parser.add_argument("--folder-id", required=True, help="Google Drive folder id to scan")
    parser.add_argument("--processed-file", default="processed_ids.txt", help="Checkpoint file (one file id per line)")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="How many files to process in parallel (1 = sequential)")
    parser.add_argument("--save-every", type=int, default=DEFAULT_SAVE_EVERY, help="Save index every N files")
    args = parser.parse_args()

    # Validate
    if not os.path.exists(args.credentials):
        raise SystemExit(f"Credentials file not found: {args.credentials}")

    process_drive_folder(
                         folder_id=args.folder_id,
                         processed_file=args.processed_file,
                         batch_size=args.batch_size,
                         save_every=args.save_every)


if __name__ == "__main__":
    import argparse
    main()
