import faiss
import numpy as np
import pickle
import os


class VectorStore:

    def __init__(self):

        self.index = None
        self.chunks = []

    def create_index(self, embeddings, chunks):

        dimension = embeddings.shape[1]

        # Create FAISS index
        self.index = faiss.IndexFlatL2(dimension)

        # Add embeddings
        self.index.add(np.array(embeddings).astype("float32"))

        # Save chunks in memory
        self.chunks = chunks

    def save(self, folder="vector_db"):

        os.makedirs(folder, exist_ok=True)

        faiss.write_index(
            self.index,
            os.path.join(folder, "faiss.index")
        )

        with open(os.path.join(folder, "chunks.pkl"), "wb") as f:
            pickle.dump(self.chunks, f)

    def load(self, folder="vector_db"):

        index_path = os.path.join(folder, "faiss.index")
        chunks_path = os.path.join(folder, "chunks.pkl")
        if not os.path.isfile(index_path) or not os.path.isfile(chunks_path):
            raise FileNotFoundError("Vector store index or chunk metadata is missing.")

        self.index = faiss.read_index(
            index_path
        )

        with open(chunks_path, "rb") as f:
            self.chunks = pickle.load(f)

    def search(self, query_embedding, top_k=3):

        if self.index is None or not self.chunks or self.index.ntotal <= 0 or top_k <= 0:
            return []

        result_count = min(int(top_k), self.index.ntotal)
        if result_count <= 0:
            return []

        distances, indices = self.index.search(
            np.array([query_embedding]).astype("float32"),
            result_count
        )

        results = []

        for idx in indices[0]:
            if 0 <= idx < len(self.chunks):
                chunk = self.chunks[idx]
                if isinstance(chunk, str) and chunk.strip():
                    results.append(chunk)

        return results
