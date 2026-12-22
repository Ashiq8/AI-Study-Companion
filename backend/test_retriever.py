import sys

sys.stdout.reconfigure(encoding="utf-8")

from rag.retriever import Retriever

retriever = Retriever()

question = "How can customers make online payments?"

results = retriever.retrieve(question)

print("=" * 70)
print("Question:")
print(question)

print("\nRetrieved Chunks")
print("=" * 70)

for i, chunk in enumerate(results):

    print(f"\nResult {i+1}")
    print("-" * 50)

    print(chunk)

    print("-" * 50)
