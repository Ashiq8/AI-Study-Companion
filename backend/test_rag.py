from rag.retriever import Retriever
from llm.prompt_builder import PromptBuilder
from llm.llm_service import LLMService


# ==========================
# Initialize Components
# ==========================

retriever = Retriever()
llm = LLMService()


# ==========================
# Ask a Question
# ==========================

question = input("Ask your question: ")


# ==========================
# Retrieve Relevant Chunks
# ==========================

retrieved_chunks = retriever.retrieve(question)

if not retrieved_chunks:
    answer = PromptBuilder.build_prompt(question=question, context="")
else:
    context = "\n\n".join(retrieved_chunks)
    prompt = PromptBuilder.build_prompt(question=question, context=context)
    answer = llm.generate(prompt)


print("\n")
print("=" * 70)
print("ANSWER")
print("=" * 70)

print(answer)
