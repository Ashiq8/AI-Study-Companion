class PromptBuilder:

    @staticmethod
    def build_prompt(question, context):

        if not isinstance(context, str) or not context.strip():
            return "I couldn't find this information in the uploaded document."

        return f"""
You are an AI Study Companion.

Rules:
1. Answer ONLY using the provided context.
2. If the context contains a list, include all relevant items.
3. Give a detailed and complete answer.
4. Do NOT use your own knowledge.
5. If the answer is missing, say:
"I couldn't find this information in the uploaded document."

=========================
Context
=========================

{context}

=========================
Question
=========================

{question}

=========================
Answer
"""
