import ollama


class LLMService:

    def __init__(self, model="llama3"):
        self.model = model

    def generate(self, prompt):

        response = ollama.chat(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        return response["message"]["content"]

    def chat(self, messages):
        response = ollama.chat(
            model=self.model,
            messages=messages
        )
        return response["message"]["content"]