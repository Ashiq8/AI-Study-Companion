import sqlite3
import os
import sys
from curriculum.extractor import CurriculumExtractor
from curriculum.models import CurriculumModel

def run_test():
    sys.stdout.reconfigure(encoding='utf-8')
    print("=" * 80)
    print("STARTING E2E CURRICULUM EXTRACTION AND VERIFICATION TEST")
    print("=" * 80)

    pdf_path = "uploads/sample.pdf"
    if not os.path.exists(pdf_path):
        print(f"Error: {pdf_path} not found. Please ensure a sample PDF exists.")
        sys.exit(1)

    # 1. Trigger extraction
    print(f"\n[Step 1] Initializing Extractor and running on {pdf_path}...")
    extractor = CurriculumExtractor()
    curriculum = extractor.extract_curriculum(pdf_path)

    # 2. Verify Pydantic validation
    print("\n[Step 2] Validating Pydantic Model Output...")
    assert isinstance(curriculum, CurriculumModel), "Returned object is not a CurriculumModel!"
    print("✔ Pydantic validation successful!")
    
    print("\n" + "-" * 50)
    print("Book Metadata:")
    print(f"  Title: {curriculum.book.title}")
    print(f"  Author: {curriculum.book.author}")
    print(f"  Publisher: {curriculum.book.publisher}")
    print(f"  Target Audience: {curriculum.book.target_audience}")
    print(f"  Difficulty Level: {curriculum.book.difficulty_level}")
    print(f"  Estimated Study Hours: {curriculum.book.estimated_hours}")
    print(f"  Prerequisites: {curriculum.book.prerequisites}")
    print(f"  Total Chapters: {curriculum.book.total_chapters}")
    print(f"  Total Topics: {curriculum.book.total_topics}")
    
    print("\nCourse Manifest:")
    print(f"  Course Name: {curriculum.manifest.course_name}")
    print(f"  Recommended Learning Order: {curriculum.manifest.recommended_learning_order}")
    print(f"  Entry Assessment Topics: {curriculum.manifest.entry_assessment_topics}")
    print(f"  Duration Days: {curriculum.manifest.estimated_duration_days}")
    
    if curriculum.chapters:
        first_chap = curriculum.chapters[0]
        print(f"\nFirst Chapter: {first_chap.title} (Pages {first_chap.start_page}-{first_chap.end_page})")
        print(f"  Summary: {first_chap.summary}")
        print(f"  Learning Objectives: {first_chap.learning_objectives}")
        print(f"  Estimated Minutes: {first_chap.estimated_minutes}")
        print(f"  Difficulty: {first_chap.difficulty}")
        print(f"  Total Topics: {len(first_chap.topics)}")
        
        if first_chap.topics:
            first_lo = first_chap.topics[0]
            print(f"\n  First Learning Object: {first_lo.title} (Pages {first_lo.page_range})")
            print(f"    Concept: {first_lo.concept}")
            print(f"    Skill: {first_lo.skill}")
            print(f"    Outcome: {first_lo.outcome}")
            print(f"    Cognitive Load: {first_lo.cognitive_load}")
            print(f"    Estimated Study Time: {first_lo.estimated_minutes} minutes")
            print(f"    Keywords: {first_lo.keywords}")
            print(f"    Learning Objectives: {first_lo.learning_objectives}")
            print(f"    Skills Gained: {first_lo.what_skills_will_they_gain}")
            print(f"    Unlocks (DAG): {first_lo.unlocks}")
            print(f"    Prerequisites (DAG): {first_lo.prerequisites}")
            print(f"    Mastery Criteria: {first_lo.mastery_criteria}")
            print(f"    Blueprint: MCQs={first_lo.assessment_blueprint.mcqs}, Coding={first_lo.assessment_blueprint.coding_tasks}")
            print(f"    Real-world Analogy: {first_lo.teaching_notes.real_world_analogy}")
            print(f"    Common Mistakes: {first_lo.teaching_notes.common_mistakes}")
            print(f"    Real-world Applications: {first_lo.teaching_notes.applications}")
            print(f"    Interview Questions: {first_lo.teaching_notes.interview_questions}")
            print(f"    Examples Extracted: {len(first_lo.examples)}")
            print(f"    Formulae Extracted: {len(first_lo.formulae)}")
            print(f"    Figures Detected: {len(first_lo.figures)}")
    print("-" * 50)

    # 3. Verify SQLite Database Persistence
    print("\n[Step 3] Verifying SQLite Database Persistence...")
    db_path = "curriculum.db"
    assert os.path.exists(db_path), f"SQLite database {db_path} was not created!"
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Query database stats
    print("\nQuerying SQLite database tables:")
    tables = [
        "books", "prerequisites", "course_manifests", "manifest_learning_order", 
        "manifest_entry_topics", "chapters", "chapter_learning_objectives",
        "learning_objects", "lo_objectives", "lo_assessment_types", "lo_career_relevance",
        "lo_keywords", "lo_examples", "lo_formulae", "lo_figures", "lo_applications",
        "lo_common_mistakes", "lo_interview_questions", "lo_mastery_criteria", 
        "lo_learning_outcomes", "lo_prerequisites", "lo_unlocks", "lo_subtopics",
        "lo_skill_requires", "lo_skill_unlocks", "lo_blueprints"
    ]
    
    all_ok = True
    for tbl in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) as cnt FROM {tbl};")
            row = cursor.fetchone()
            count = row["cnt"]
            print(f"  Table '{tbl}': {count} rows")
        except sqlite3.OperationalError as oe:
            print(f"  ❌ Table '{tbl}' error: {oe}")
            all_ok = False
            
    # Verify foreign key constraint enforcement
    try:
        cursor.execute("PRAGMA foreign_keys;")
        fk_status = cursor.fetchone()[0]
        print(f"\n  Foreign Key Enforcement status: {'ENABLED' if fk_status == 1 else 'DISABLED'}")
    except Exception as e:
        print(f"  Failed checking foreign keys: {e}")
        
    conn.close()
    
    if all_ok:
        print("\n✔ SQLite database persistence verification successful!")
    else:
        print("\n❌ SQLite database persistence verification failed with errors!")
        sys.exit(1)

    print("\n" + "=" * 80)
    print("TEST COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_test()
