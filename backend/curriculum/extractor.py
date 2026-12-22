import fitz
import logging
from typing import List, Dict, Any, Optional
from curriculum.models import CurriculumModel, ChapterModel, LearningObjectModel, BookMetadata, CourseManifest
from curriculum.parser import CurriculumParser
from curriculum.metadata_extractor import MetadataExtractor
from curriculum.topic_analyzer import TopicAnalyzer
from curriculum.summary_generator import SummaryGenerator
from curriculum.repository import CurriculumRepository
from curriculum.utils import generate_stable_id

logger = logging.getLogger(__name__)

class CurriculumExtractor:
    def __init__(
        self,
        parser: Optional[CurriculumParser] = None,
        metadata_extractor: Optional[MetadataExtractor] = None,
        topic_analyzer: Optional[TopicAnalyzer] = None,
        summary_generator: Optional[SummaryGenerator] = None,
        repository: Optional[CurriculumRepository] = None
    ):
        self.parser = parser or CurriculumParser()
        self.metadata_extractor = metadata_extractor or MetadataExtractor()
        self.topic_analyzer = topic_analyzer or TopicAnalyzer()
        self.summary_generator = summary_generator or SummaryGenerator()
        self.repository = repository or CurriculumRepository()

    def extract_curriculum(self, pdf_path: str) -> CurriculumModel:
        """
        Orchestrates the end-to-end Course Knowledge Model extraction.
        1. Parses document outline structure (chapters, topics, subtopics, page ranges).
        2. Performs deep topic analysis to construct Learning Objects with raw texts.
        3. Generates summaries and objectives for chapters.
        4. Extracts book metadata and dynamically builds the Course Manifest.
        5. Saves everything into the SQLite database.
        6. Returns the validated Pydantic model.
        """
        logger.info(f"Starting curriculum extraction for: {pdf_path}")
        
        # Step 1: Parse the structure
        structure = self.parser.parse_structure(pdf_path)
        book_title = structure["book_title"]
        chapters_raw = structure["chapters"]
        
        doc = fitz.open(pdf_path)
        
        # Keep track of all topic titles for manifest mapping
        all_topic_titles = []
        for ch in chapters_raw:
            for t in ch.get("topics", []):
                all_topic_titles.append(t["title"])
                
        # Step 2: Loop through chapters and extract learning objects
        chapters_list = []
        
        for ch_idx, ch_raw in enumerate(chapters_raw):
            ch_title = ch_raw["title"]
            logger.info(f"Analyzing Chapter: {ch_title}")
            
            topics_list = []
            topic_summaries = []
            chapter_objectives_pool = []
            
            for t_raw in ch_raw.get("topics", []):
                t_title = t_raw["title"]
                t_start = t_raw["start_page"]
                t_end = t_raw["end_page"]
                t_subtopics = t_raw.get("subtopics", [])
                
                # Extract raw text for this topic's page range
                logger.info(f"Extracting text for Topic '{t_title}' (Pages {t_start}-{t_end})")
                topic_text = ""
                # fitz page indexing is 0-based
                for page_idx in range(t_start - 1, t_end):
                    if 0 <= page_idx < len(doc):
                        topic_text += doc[page_idx].get_text()
                
                # Generate summary
                logger.info(f"Generating summary for Topic: {t_title}")
                summary = self.summary_generator.generate_topic_summary(t_title, topic_text)
                topic_summaries.append(summary)
                
                # Deep Topic Analysis -> LearningObjectModel
                logger.info(f"Running educational analysis for Learning Object: {t_title}")
                learning_object = self.topic_analyzer.analyze_topic(
                    book_title=book_title,
                    chapter_title=ch_title,
                    topic_title=t_title,
                    raw_text=topic_text,
                    start_page=t_start,
                    end_page=t_end,
                    subtopics=t_subtopics,
                    known_topic_titles=all_topic_titles
                )
                
                # Inject generated summary
                learning_object.summary = summary
                learning_object.teaching_notes.summary = summary
                
                topics_list.append(learning_object)
                chapter_objectives_pool.extend(learning_object.learning_objectives)
                
            # Create chapter summaries and objectives
            logger.info(f"Synthesizing chapter data for: {ch_title}")
            ch_summary = ""
            if topic_summaries:
                ch_summary = self.summary_generator.generate_chapter_summary(ch_title, topic_summaries)
            else:
                ch_summary = f"Overview of {ch_title}."
                
            ch_objectives = []
            if chapter_objectives_pool:
                ch_objectives = self.summary_generator.generate_chapter_objectives(ch_title, chapter_objectives_pool)
                
            # Heuristics for chapter study minutes & difficulty
            ch_minutes = sum(t.estimated_minutes for t in topics_list)
            
            # Difficulty heuristic (dominant)
            diffs = [t.difficulty for t in topics_list]
            ch_diff = "Beginner"
            if diffs:
                if diffs.count("Advanced") > len(diffs) / 3:
                    ch_diff = "Advanced"
                elif diffs.count("Intermediate") + diffs.count("Advanced") > len(diffs) / 2:
                    ch_diff = "Intermediate"
                    
            ch_id = generate_stable_id("chapter", book_title, ch_title)
            
            chapter_model = ChapterModel(
                chapter_id=ch_id,
                title=ch_title,
                summary=ch_summary,
                learning_objectives=ch_objectives,
                difficulty=ch_diff,
                estimated_minutes=ch_minutes,
                start_page=ch_raw["start_page"],
                end_page=ch_raw["end_page"],
                topics=topics_list
            )
            
            chapters_list.append(chapter_model)
            
        # Step 3: Extract book metadata & dynamic course manifest
        logger.info("Extracting book metadata & Course Manifest...")
        book_metadata, course_manifest = self.metadata_extractor.extract_metadata(
            doc=doc,
            topic_titles=all_topic_titles,
            total_chapters=len(chapters_list)
        )
        
        doc.close()
        
        # Assemble curriculum model
        curriculum = CurriculumModel(
            book=book_metadata,
            manifest=course_manifest,
            chapters=chapters_list
        )
        
        # Step 4: Persist in SQLite
        book_id = generate_stable_id("book", book_metadata.title)
        logger.info(f"Saving course knowledge model to SQLite (Book ID: {book_id})...")
        self.repository.save_curriculum(book_id, curriculum)
        
        logger.info("Curriculum extraction complete!")
        return curriculum
