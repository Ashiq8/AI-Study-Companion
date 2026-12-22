from typing import Optional
from llm.llm_service import LLMService
from mentor.repository import MentorRepository
from mentor.context_builder import MentorContextBuilder
from mentor.prompt_builder import MentorPromptBuilder
from mentor.response_formatter import MentorResponseFormatter
from mentor.models import MentorResponse

class ExplanationEngine:
    def __init__(
        self,
        repository: Optional[MentorRepository] = None,
        llm_service: Optional[LLMService] = None,
        context_builder: Optional[MentorContextBuilder] = None,
        prompt_builder: Optional[MentorPromptBuilder] = None,
        formatter: Optional[MentorResponseFormatter] = None
    ):
        self.repository = repository or MentorRepository()
        self.llm = llm_service or LLMService()
        self.context_builder = context_builder or MentorContextBuilder(self.repository.db_path)
        self.prompt_builder = prompt_builder or MentorPromptBuilder()
        self.formatter = formatter or MentorResponseFormatter()

    def generate_topic_explanation(self, student_id: str, topic_id: str) -> MentorResponse:
        """
        Generates a structured topic explanation customized to the student's learning style.
        Uses Socratic prompting, real-world analogies, and exercises.
        """
        # Compile student context for the specific topic
        context_dict = self.context_builder.build_context(student_id, topic_id)
        style = context_dict["preferred_style"]
        context_str = self.context_builder.format_context_for_prompt(context_dict)
        
        system_prompt = self.prompt_builder.build_system_prompt(style)
        
        prompt = f"""
{system_prompt}

{context_str}

Please generate the structured explanation response for the current study target: "{context_dict['current_topic'].get('title', 'Target Topic')}".
"""
        raw_llm_output = self.llm.generate(prompt)
        return self.formatter.format_response(raw_llm_output)
