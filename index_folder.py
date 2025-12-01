# index_folder.py
import os
import argparse
from embedding_service import compute_embedding_from_bytes
from vector_index import FaissIndex
from tqdm import tqdm

VALID_EXT = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}

def is_image_file(fname):
    return os.path.splitext(fname.lower())[1] in VALID_EXT

def index_folder(folder_path):
    index = FaissIndex()
    files = []
    for root, _, filenames in os.walk(folder_path):
        for fn in filenames:
            if is_image_file(fn):
                files.append(os.path.join(root, fn))

    print(f"Found {len(files)} image(s) to index.")

    for path in tqdm(files):
        try:
            with open(path, 'rb') as f:
                b = f.read()
            emb = compute_embedding_from_bytes(b)
            metadata = {"path": path, "name": os.path.basename(path)}
            index.add(emb, metadata)
        except Exception as e:
            print(f"Failed to index {path}: {e}")

    index.save()
    print(f"Index saved. Total vectors: {index.count()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bulk index images in a folder")
    parser.add_argument("folder", help="Folder containing images to index")
    args = parser.parse_args()
    index_folder(args.folder)
