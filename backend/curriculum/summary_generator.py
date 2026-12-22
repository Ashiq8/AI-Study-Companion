import logging
from typing import List, Optional
from llm.llm_service import LLMService
from curriculum.utils import extract_json_from_text

logger = logging.getLogger(__name__)

class SummaryGenerator:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def generate_topic_summary(self, topic_title: str, raw_text: str) -> str:
        """Generates a concise educational summary of a topic using its raw text."""
        # Truncate text to avoid context blowup
        max_chars = 12000
        truncated = raw_text[:max_chars] if len(raw_text) > max_chars else raw_text
        
        prompt = f"""
You are an expert AI Educator. Explain the topic "{topic_title}" in a clear, concise summary of 3-5 sentences.
Focus on explaining what it is and what its core mechanism or concept is, suitable for a learner's study notes.

Topic Text:
{truncated}

Summary:
"""
        summary = self.llm.generate(prompt)
        return summary.strip()

    def generate_chapter_summary(self, chapter_title: str, topic_summaries: List[str]) -> str:
        """Generates a high-level summary of a chapter based on the summaries of its topics."""
        aggregated_topics = "\n".join([f"- Topic: {summary}" for summary in topic_summaries])
        
        prompt = f"""
You are an AI Curriculum Architect. Synthesize the following topic summaries into a single comprehensive chapter summary of 4-6 sentences for "Chapter: {chapter_title}".
Explain the high-level roadmap of the chapter and the main themes covered.

Topic Summaries in Chapter:
{aggregated_topics}

Chapter Summary:
"""
        summary = self.llm.generate(prompt)
        return summary.strip()

    def generate_chapter_objectives(self, chapter_title: str, lo_objectives: List[str]) -> List[str]:
        """Synthesizes the various topic-level objectives into 3-5 high-level chapter-level learning objectives."""
        aggregated_objs = "\n".join([f"- {obj}" for obj in lo_objectives])
        
        prompt = f"""
You are an expert Educational Designer. Look at the list of detailed learning objectives for topics in "Chapter: {chapter_title}".
Synthesize them into 3-5 high-level chapter learning objectives.
Return ONLY a valid JSON list of strings representing the objectives. No surrounding text, only the list.

Topic Objectives:
{aggregated_objs}

Expected JSON:
[
  "Understand concept A",
  "Build model B",
  "Evaluate results C"
]
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        if parsed and isinstance(parsed, list):
            return parsed
            
        # Fallback to taking a subset of topic objectives
        return lo_objectives[:4]
