from rag.embeddings import EmbeddingGenerator
from rag.vector_store import VectorStore


class Retriever:

    def __init__(self):

        self.embedding_generator = EmbeddingGenerator()

        self.vector_store = VectorStore()
        try:
            self.vector_store.load()
        except FileNotFoundError:
            # An unindexed knowledge base is a valid empty state.
            pass

    def retrieve(self, question, top_k=3):

        if not isinstance(question, str) or not question.strip() or top_k <= 0:
            return []

        # Convert question to embedding
        embeddings = self.embedding_generator.generate_embeddings([question])
        if embeddings is None or len(embeddings) == 0:
            return []
        query_embedding = embeddings[0]

        # Search FAISS
        results = self.vector_store.search(query_embedding, top_k)

        return results
