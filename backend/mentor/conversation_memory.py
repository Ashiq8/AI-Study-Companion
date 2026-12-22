from typing import List, Dict, Any
from mentor.repository import MentorRepository

class ConversationMemory:
    def __init__(self):
        pass

    def get_history_as_messages(self, repository: MentorRepository, session_id: str, limit: int = 10) -> List[Dict[str, str]]:
        """
        Loads the latest messages for the session from SQLite and formats them
        for LLM conversational context, keeping history length capped.
        """
        raw_msgs = repository.get_messages(session_id, limit=limit)
        
        # Format roles for Ollama/Llama3
        formatted = []
        for m in raw_msgs:
            role = "user" if m["sender"].lower() == "student" else "assistant"
            formatted.append({
                "role": role,
                "content": m["message_text"]
            })
            
        return formatted
