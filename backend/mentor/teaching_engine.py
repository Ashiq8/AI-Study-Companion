import datetime
from typing import Optional, Dict, Any, List
from llm.llm_service import LLMService

from mentor.repository import MentorRepository
from mentor.context_builder import MentorContextBuilder
from mentor.prompt_builder import MentorPromptBuilder
from mentor.conversation_memory import ConversationMemory
from mentor.response_formatter import MentorResponseFormatter
from mentor.models import MentorResponse

class TeachingEngine:
    def __init__(
        self,
        repository: Optional[MentorRepository] = None,
        llm_service: Optional[LLMService] = None,
        context_builder: Optional[MentorContextBuilder] = None,
        prompt_builder: Optional[MentorPromptBuilder] = None,
        memory: Optional[ConversationMemory] = None,
        formatter: Optional[MentorResponseFormatter] = None
    ):
        self.repository = repository or MentorRepository()
        self.llm = llm_service or LLMService()
        self.context_builder = context_builder or MentorContextBuilder(self.repository.db_path)
        self.prompt_builder = prompt_builder or MentorPromptBuilder()
        self.memory = memory or ConversationMemory()
        self.formatter = formatter or MentorResponseFormatter()

    def process_chat_turn(self, student_id: str, message_text: str, topic_id: Optional[str] = None) -> MentorResponse:
        """
        Processes a student query: logs history, builds student context,
        constructs Socratic prompts, queries Llama3, and logs the mentor response.
        """
        now = datetime.datetime.utcnow().isoformat()
        
        # 1. Start or retrieve chat session
        session = self.repository.create_or_get_session(student_id, topic_id, now)
        session_id = session["id"]
        
        # 2. Log student's incoming message
        self.repository.save_message(session_id, "Student", message_text, now)
        
        # 3. Compile context
        context_dict = self.context_builder.build_context(student_id, topic_id)
        style = context_dict["preferred_style"]
        context_str = self.context_builder.format_context_for_prompt(context_dict)
        
        # 4. Build prompt
        system_prompt = self.prompt_builder.build_system_prompt(style)
        
        # 5. Fetch recent chat history
        history = self.memory.get_history_as_messages(self.repository, session_id, limit=8)
        
        # Assemble message packet for LLM
        messages = [
            {"role": "system", "content": system_prompt + "\n" + context_str}
        ]
        # Append history (which already has student's latest query logged at the end)
        messages.extend(history)
        
        # 6. Execute LLM Socratic generation
        raw_llm_output = self.llm.chat(messages)
        
        # 7. Format response
        formatted = self.formatter.format_response(raw_llm_output)
        
        # 8. Log mentor's response
        mentor_log_text = f"Explanation: {formatted.explanation}\nAnalogy: {formatted.analogy}\nExample: {formatted.example}"
        now_mentor = datetime.datetime.utcnow().isoformat()
        self.repository.save_message(session_id, "Mentor", mentor_log_text, now_mentor)
        
        return formatted
