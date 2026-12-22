import fitz
import logging
from typing import List, Tuple, Optional
from llm.llm_service import LLMService
from curriculum.models import BookMetadata, CourseManifest
from curriculum.utils import extract_json_from_text

logger = logging.getLogger(__name__)

class MetadataExtractor:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def extract_metadata(self, doc: fitz.Document, topic_titles: List[str], total_chapters: int) -> Tuple[BookMetadata, CourseManifest]:
        """
        Extracts BookMetadata and CourseManifest from the early pages of the document,
        dynamic layout characteristics, and list of topic titles.
        """
        # Read the first 5 pages for book info
        early_text = ""
        limit = min(5, len(doc))
        for i in range(limit):
            early_text += f"\n--- Page {i+1} ---\n" + doc[i].get_text()
            
        # Standard metadata
        meta = doc.metadata or {}
        
        prompt = f"""
You are an expert AI Curriculum Architect. Your job is to extract book publication details and educational metadata, and construct a Course Manifest from the textbook's early pages.

PDF File Metadata:
Title: {meta.get('title', 'Unknown')}
Author: {meta.get('author', 'Unknown')}
Creator: {meta.get('creator', 'Unknown')}

Textbook Snippet (First {limit} pages):
{early_text}

Extracted Topics in the Course:
{topic_titles}

Instructions:
1. Extract Title, Author, Edition, and Publisher from the text.
2. Determine Target Audience and Difficulty Level (must be one of: Beginner, Intermediate, Advanced).
3. Estimate Total Study Hours required for a student to master this entire book (typically between 20 to 120 hours).
4. Estimate Completion Days (typically between 15 to 90 days).
5. Identify educational Prerequisites (e.g., "Python", "Linear Algebra", "Basic Statistics").
6. Define a Course Manifest:
   - "course_name": A professional course name (e.g. "Linear Regression & Feature Engineering Masterclass").
   - "entry_assessment_topics": 2-4 prerequisite topics that should be assessed before a student starts this course (e.g., Python basics, Math equations, Matrix operations).
   - "recommended_order": Order the list of topic titles provided above into a recommended learning sequence for a beginner student. Some topics might be reordered if they build on top of each other. Return all or most of the provided topics in the recommended order.
7. Return ONLY a valid JSON object matching the following schema. Do not wrap in anything else except a json block.

JSON Schema:
{{
  "title": "Book Title",
  "author": "Author Name or null",
  "edition": "Edition or null",
  "publisher": "Publisher Name or null",
  "target_audience": "Beginner/Intermediate/Advanced",
  "difficulty_level": "Beginner/Intermediate/Advanced",
  "estimated_hours": 40,
  "estimated_completion_days": 30,
  "prerequisites": ["Prereq 1", "Prereq 2"],
  "manifest": {{
    "course_name": "Course Course Name",
    "recommended_learning_order": ["Topic Title A", "Topic Title B"],
    "entry_assessment_topics": ["Entry Topic A", "Entry Topic B"],
    "estimated_duration_days": 30
  }}
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        # Build defaults if parsing fails
        if not parsed or not isinstance(parsed, dict):
            logger.warning("Metadata extraction JSON parsing failed. Using heuristics.")
            parsed = {}
            
        book_title = parsed.get("title") or meta.get("title") or "Unknown Textbook"
        # strip default/placeholder strings
        if len(book_title) < 3 or book_title == "Unknown":
            book_title = "Unknown Textbook"
            
        book_metadata = BookMetadata(
            title=book_title,
            author=parsed.get("author") or meta.get("author") or "Unknown Author",
            edition=parsed.get("edition") or "1st Edition",
            publisher=parsed.get("publisher") or "Self-Published",
            target_audience=parsed.get("target_audience") or "Beginner",
            estimated_hours=parsed.get("estimated_hours") or max(20, total_chapters * 6),
            estimated_completion_days=parsed.get("estimated_completion_days") or max(14, total_chapters * 4),
            prerequisites=parsed.get("prerequisites") or ["Basic Reading Comprehension"],
            difficulty_level=parsed.get("difficulty_level") or "Beginner",
            total_chapters=total_chapters,
            total_topics=len(topic_titles)
        )
        
        manifest_data = parsed.get("manifest") or {}
        raw_learning_order = manifest_data.get("recommended_learning_order") or []
        known_topics = {
            " ".join(title.casefold().split()): title
            for title in topic_titles
            if isinstance(title, str) and title.strip()
        }
        learning_order = []
        if isinstance(raw_learning_order, list):
            for value in raw_learning_order:
                if not isinstance(value, str):
                    continue
                canonical = known_topics.get(" ".join(value.casefold().split()))
                if canonical and canonical not in learning_order:
                    learning_order.append(canonical)
        learning_order.extend(title for title in topic_titles if title not in learning_order)

        course_manifest = CourseManifest(
            course_name=manifest_data.get("course_name") or f"{book_title} Specialization",
            recommended_learning_order=learning_order,
            entry_assessment_topics=manifest_data.get("entry_assessment_topics") or book_metadata.prerequisites[:3],
            estimated_duration_days=manifest_data.get("estimated_duration_days") or book_metadata.estimated_completion_days
        )
        
        return book_metadata, course_manifest
