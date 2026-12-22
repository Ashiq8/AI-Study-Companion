import sys

sys.stdout.reconfigure(encoding="utf-8")

from rag.pdf_loader import PDFLoader
from rag.text_cleaner import TextCleaner
from rag.chunker import TextChunker
from rag.embeddings import EmbeddingGenerator
from rag.vector_store import VectorStore


# ===========================
# Step 1: Load PDF
# ===========================
loader = PDFLoader("uploads/sample.pdf")
text = loader.extract_text()


# ===========================
# Step 2: Clean Text
# ===========================
cleaner = TextCleaner()
clean_text = cleaner.clean(text)


# ===========================
# Step 3: Split into Chunks
# ===========================
chunker = TextChunker()
chunks = chunker.split(clean_text)

print("=" * 60)
print(f"Total Chunks : {len(chunks)}")
print("=" * 60)

for i, chunk in enumerate(chunks):
    print(f"\nChunk {i + 1}")
    print("-" * 50)
    print(chunk[:300])
    print("-" * 50)


# ===========================
# Step 4: Generate Embeddings
# ===========================
print("\nGenerating Embeddings...\n")

embedding_generator = EmbeddingGenerator()
embeddings = embedding_generator.generate_embeddings(chunks)


# ===========================
# Step 5: Display Embedding Info
# ===========================
print("\n" + "=" * 60)
print("Embedding Information")
print("=" * 60)

print(f"Total Embeddings : {len(embeddings)}")
print(f"Embedding Dimension : {len(embeddings[0])}")

print("\nFirst 10 values of the first embedding:\n")
print(embeddings[0][:10])

print("\n" + "=" * 60)
print("Embedding Generation Successful!")
print("=" * 60)


# ===========================
# Step 6: Create FAISS Vector Store
# ===========================
print("\nCreating FAISS Vector Store...\n")

vector_store = VectorStore()

vector_store.create_index(embeddings, chunks)

print(f"Total Vectors Stored : {vector_store.index.ntotal}")

# Save to disk
vector_store.save()

print("\n" + "=" * 60)
print("FAISS Index Saved Successfully!")
print("=" * 60)
print("Location : vector_db/")
print(f"Stored Chunks : {len(vector_store.chunks)}")
print(f"Stored Vectors : {vector_store.index.ntotal}")
