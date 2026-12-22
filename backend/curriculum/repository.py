import sqlite3
import os
from typing import Optional
from curriculum.models import CurriculumModel, BookMetadata, CourseManifest, ChapterModel, LearningObjectModel

class CurriculumRepository:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path
        self._initialize_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize_db(self):
        """Creates the tables if they do not exist."""
        statements = [
            """
            CREATE TABLE IF NOT EXISTS books (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT,
                edition TEXT,
                publisher TEXT,
                target_audience TEXT,
                estimated_hours INTEGER,
                estimated_completion_days INTEGER,
                difficulty_level TEXT,
                total_chapters INTEGER,
                total_topics INTEGER
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS prerequisites (
                book_id TEXT,
                prerequisite_name TEXT,
                FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS course_manifests (
                book_id TEXT PRIMARY KEY,
                course_name TEXT,
                estimated_duration_days INTEGER,
                FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS manifest_learning_order (
                book_id TEXT,
                topic_title TEXT,
                sequence_order INTEGER,
                FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS manifest_entry_topics (
                book_id TEXT,
                topic_name TEXT,
                FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS chapters (
                id TEXT PRIMARY KEY,
                book_id TEXT,
                title TEXT NOT NULL,
                summary TEXT,
                difficulty TEXT,
                estimated_minutes INTEGER,
                start_page INTEGER,
                end_page INTEGER,
                FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS chapter_learning_objectives (
                chapter_id TEXT,
                objective TEXT,
                FOREIGN KEY(chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS learning_objects (
                id TEXT PRIMARY KEY,
                chapter_id TEXT,
                title TEXT NOT NULL,
                raw_text TEXT,
                summary TEXT,
                what_is_this TEXT,
                why_learn_it TEXT,
                what_should_student_know TEXT,
                what_should_they_build TEXT,
                how_should_it_be_assessed TEXT,
                recommended_project TEXT,
                concept TEXT,
                skill TEXT,
                outcome TEXT,
                teaching_summary TEXT,
                teaching_analogy TEXT,
                skill_name TEXT,
                difficulty TEXT,
                cognitive_load TEXT,
                estimated_minutes INTEGER,
                start_page INTEGER,
                end_page INTEGER,
                FOREIGN KEY(chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_objectives (
                lo_id TEXT,
                objective TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_assessment_types (
                lo_id TEXT,
                assessment_type TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_career_relevance (
                lo_id TEXT,
                career_role TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_keywords (
                lo_id TEXT,
                keyword TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_examples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lo_id TEXT,
                text TEXT,
                page_number INTEGER,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_formulae (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lo_id TEXT,
                text TEXT,
                page_number INTEGER,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_figures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lo_id TEXT,
                figure_number TEXT,
                caption TEXT,
                page_number INTEGER,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_applications (
                lo_id TEXT,
                application TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_common_mistakes (
                lo_id TEXT,
                mistake TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_interview_questions (
                lo_id TEXT,
                question TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_mastery_criteria (
                lo_id TEXT,
                criteria TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_learning_outcomes (
                lo_id TEXT,
                outcome TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_prerequisites (
                lo_id TEXT,
                prerequisite_topic_title TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_unlocks (
                lo_id TEXT,
                unlocked_topic_title TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_subtopics (
                lo_id TEXT,
                subtopic_title TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_skill_requires (
                lo_id TEXT,
                skill_name TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_skill_unlocks (
                lo_id TEXT,
                skill_name TEXT,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS lo_blueprints (
                lo_id TEXT PRIMARY KEY,
                mcqs INTEGER,
                short_answers INTEGER,
                coding_tasks INTEGER,
                projects INTEGER,
                FOREIGN KEY(lo_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """
        ]
        
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            for stmt in statements:
                cursor.execute(stmt)
            conn.commit()
        finally:
            conn.close()

    def save_curriculum(self, book_id: str, curriculum: CurriculumModel):
        """Saves a CurriculumModel to SQLite database in a single transaction."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # Use transaction block
            cursor.execute("BEGIN TRANSACTION;")
            
            # Check if book exists, delete if it does to overwrite cleanly
            cursor.execute("DELETE FROM books WHERE id = ?;", (book_id,))
            
            # Insert book
            book = curriculum.book
            cursor.execute(
                """
                INSERT INTO books (
                    id, title, author, edition, publisher, target_audience, 
                    estimated_hours, estimated_completion_days, difficulty_level, 
                    total_chapters, total_topics
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    book_id, book.title, book.author, book.edition, book.publisher, 
                    book.target_audience, book.estimated_hours, book.estimated_completion_days, 
                    book.difficulty_level, book.total_chapters, book.total_topics
                )
            )
            
            # Insert book prerequisites
            for prereq in book.prerequisites:
                cursor.execute(
                    "INSERT INTO prerequisites (book_id, prerequisite_name) VALUES (?, ?);",
                    (book_id, prereq)
                )
                
            # Insert course manifest
            manifest = curriculum.manifest
            cursor.execute(
                """
                INSERT INTO course_manifests (book_id, course_name, estimated_duration_days)
                VALUES (?, ?, ?);
                """,
                (book_id, manifest.course_name, manifest.estimated_duration_days)
            )
            
            # Insert manifest recommended learning order
            for i, topic in enumerate(manifest.recommended_learning_order):
                cursor.execute(
                    """
                    INSERT INTO manifest_learning_order (book_id, topic_title, sequence_order)
                    VALUES (?, ?, ?);
                    """,
                    (book_id, topic, i)
                )
                
            # Insert manifest entry topics
            for entry_topic in manifest.entry_assessment_topics:
                cursor.execute(
                    "INSERT INTO manifest_entry_topics (book_id, topic_name) VALUES (?, ?);",
                    (book_id, entry_topic)
                )
                
            # Insert chapters & learning objects
            for chapter in curriculum.chapters:
                cursor.execute(
                    """
                    INSERT INTO chapters (
                        id, book_id, title, summary, difficulty, estimated_minutes, start_page, end_page
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        chapter.chapter_id, book_id, chapter.title, chapter.summary, 
                        chapter.difficulty, chapter.estimated_minutes, chapter.start_page, chapter.end_page
                    )
                )
                
                # Chapter learning objectives
                for obj in chapter.learning_objectives:
                    cursor.execute(
                        "INSERT INTO chapter_learning_objectives (chapter_id, objective) VALUES (?, ?);",
                        (chapter.chapter_id, obj)
                    )
                    
                # Learning objects
                for lo in chapter.topics:
                    cursor.execute(
                        """
                        INSERT INTO learning_objects (
                            id, chapter_id, title, raw_text, summary, what_is_this, why_learn_it,
                            what_should_student_know, what_should_they_build, how_should_it_be_assessed,
                            recommended_project, concept, skill, outcome, teaching_summary, teaching_analogy,
                            skill_name, difficulty, cognitive_load, estimated_minutes, start_page, end_page
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            lo.topic_id, chapter.chapter_id, lo.title, lo.raw_text, lo.summary,
                            lo.what_is_this, lo.why_learn_it, lo.what_should_student_know, 
                            lo.what_should_they_build, lo.how_should_it_be_assessed, lo.recommended_project, 
                            lo.concept, lo.skill, lo.outcome, lo.teaching_notes.summary, 
                            lo.teaching_notes.real_world_analogy, lo.skill_name, lo.difficulty, 
                            lo.cognitive_load, lo.estimated_minutes, lo.page_range[0], lo.page_range[1]
                        )
                    )
                    
                    # Learning Objectives
                    for obj in lo.learning_objectives:
                        cursor.execute(
                            "INSERT INTO lo_objectives (lo_id, objective) VALUES (?, ?);",
                            (lo.topic_id, obj)
                        )
                        
                    # Assessment types
                    for at in lo.assessment_types:
                        cursor.execute(
                            "INSERT INTO lo_assessment_types (lo_id, assessment_type) VALUES (?, ?);",
                            (lo.topic_id, at)
                        )
                        
                    # Career relevance
                    for role in lo.career_relevance:
                        cursor.execute(
                            "INSERT INTO lo_career_relevance (lo_id, career_role) VALUES (?, ?);",
                            (lo.topic_id, role)
                        )
                        
                    # Keywords
                    for kw in lo.keywords:
                        cursor.execute(
                            "INSERT INTO lo_keywords (lo_id, keyword) VALUES (?, ?);",
                            (lo.topic_id, kw)
                        )
                        
                    # Examples
                    for ex in lo.examples:
                        cursor.execute(
                            "INSERT INTO lo_examples (lo_id, text, page_number) VALUES (?, ?, ?);",
                            (lo.topic_id, ex.text, ex.page_number)
                        )
                        
                    # Formulae
                    for form in lo.formulae:
                        cursor.execute(
                            "INSERT INTO lo_formulae (lo_id, text, page_number) VALUES (?, ?, ?);",
                            (lo.topic_id, form.text, form.page_number)
                        )
                        
                    # Figures
                    for fig in lo.figures:
                        cursor.execute(
                            "INSERT INTO lo_figures (lo_id, figure_number, caption, page_number) VALUES (?, ?, ?, ?);",
                            (lo.topic_id, fig.figure_number, fig.caption, fig.page_number)
                        )
                        
                    # Applications
                    for app in lo.teaching_notes.applications:
                        cursor.execute(
                            "INSERT INTO lo_applications (lo_id, application) VALUES (?, ?);",
                            (lo.topic_id, app)
                        )
                        
                    # Common mistakes
                    for mistake in lo.teaching_notes.common_mistakes:
                        cursor.execute(
                            "INSERT INTO lo_common_mistakes (lo_id, mistake) VALUES (?, ?);",
                            (lo.topic_id, mistake)
                        )
                        
                    # Interview questions
                    for question in lo.teaching_notes.interview_questions:
                        cursor.execute(
                            "INSERT INTO lo_interview_questions (lo_id, question) VALUES (?, ?);",
                            (lo.topic_id, question)
                        )
                        
                    # Mastery criteria
                    for criteria in lo.mastery_criteria:
                        cursor.execute(
                            "INSERT INTO lo_mastery_criteria (lo_id, criteria) VALUES (?, ?);",
                            (lo.topic_id, criteria)
                        )
                        
                    # Learning outcomes
                    for outcome in lo.learning_outcomes:
                        cursor.execute(
                            "INSERT INTO lo_learning_outcomes (lo_id, outcome) VALUES (?, ?);",
                            (lo.topic_id, outcome)
                        )
                        
                    # Prerequisites
                    for prereq_lo in lo.prerequisites:
                        cursor.execute(
                            "INSERT INTO lo_prerequisites (lo_id, prerequisite_topic_title) VALUES (?, ?);",
                            (lo.topic_id, prereq_lo)
                        )
                        
                    # Unlocks
                    for unlock_lo in lo.unlocks:
                        cursor.execute(
                            "INSERT INTO lo_unlocks (lo_id, unlocked_topic_title) VALUES (?, ?);",
                            (lo.topic_id, unlock_lo)
                        )
                        
                    # Subtopics
                    for sub in lo.subtopics:
                        cursor.execute(
                            "INSERT INTO lo_subtopics (lo_id, subtopic_title) VALUES (?, ?);",
                            (lo.topic_id, sub)
                        )
                        
                    # Skill requires
                    for req_skill in lo.skill_requires:
                        cursor.execute(
                            "INSERT INTO lo_skill_requires (lo_id, skill_name) VALUES (?, ?);",
                            (lo.topic_id, req_skill)
                        )
                        
                    # Skill unlocks
                    for unl_skill in lo.skill_unlocks:
                        cursor.execute(
                            "INSERT INTO lo_skill_unlocks (lo_id, skill_name) VALUES (?, ?);",
                            (lo.topic_id, unl_skill)
                        )
                        
                    # Blueprint
                    bp = lo.assessment_blueprint
                    cursor.execute(
                        """
                        INSERT INTO lo_blueprints (lo_id, mcqs, short_answers, coding_tasks, projects)
                        VALUES (?, ?, ?, ?, ?);
                        """,
                        (lo.topic_id, bp.mcqs, bp.short_answers, bp.coding_tasks, bp.projects)
                    )
            
            conn.commit()
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_book_ids(self) -> list:
        """Retrieves list of saved book IDs."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM books;")
            return [row["id"] for row in cursor.fetchall()]
        finally:
            conn.close()
