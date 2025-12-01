# vector_index.py
import faiss
import numpy as np
import os
import json

INDEX_PATH = "faiss.index"
META_PATH = "meta.jsonl"
DIM = 512  # facenet-pytorch produces 512-dim embeddings

class FaissIndex:
    def __init__(self, dim=DIM, index_path=INDEX_PATH, meta_path=META_PATH):
        self.dim = dim
        self.index_path = index_path
        self.meta_path = meta_path

        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            self._load_meta()
        else:
            self.index = faiss.IndexFlatL2(self.dim)  # simple L2 index
            self.meta = []

    def _load_meta(self):
        self.meta = []
        if os.path.exists(self.meta_path):
            with open(self.meta_path, 'r', encoding='utf-8') as f:
                for line in f:
                    self.meta.append(json.loads(line))

    def save(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, 'w', encoding='utf-8') as f:
            for m in self.meta:
                f.write(json.dumps(m) + "\n")

    def add(self, embedding: np.ndarray, metadata: dict):
        """
        embedding: 1D numpy float32 vector of size self.dim
        metadata: dict to be stored in meta list (e.g., {"path": "...", "name": "..."})
        """
        vec = np.array([embedding]).astype('float32')
        self.index.add(vec)
        self.meta.append(metadata)

    def query(self, embedding: np.ndarray, top_k=5):
        vec = np.array([embedding]).astype('float32')
        D, I = self.index.search(vec, top_k)
        results = []
        for dist, idx in zip(D[0], I[0]):
            if idx == -1:
                continue
            meta = self.meta[idx] if idx < len(self.meta) else {}
            results.append({
                "score": float(dist),
                "metadata": meta
            })
        return results

    def count(self):
        return int(self.index.ntotal)
