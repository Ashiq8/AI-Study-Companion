from llm.llm_service import LLMService

llm = LLMService()

response = llm.generate(
    "Explain Machine Learning in one paragraph."
)

print(response)