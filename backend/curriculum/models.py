from pydantic import BaseModel, Field
from typing import List, Optional

class FigureModel(BaseModel):
    figure_number: str = Field(..., description="Figure identifier, e.g. 'Figure 1.1'")
    caption: str = Field(default="", description="Figure caption")
    page_number: int = Field(..., description="1-based page number")

class ExampleModel(BaseModel):
    text: str = Field(..., description="Raw text of the example")
    page_number: Optional[int] = Field(None, description="1-based page number")

class FormulaModel(BaseModel):
    text: str = Field(..., description="Equation or mathematical formula")
    page_number: Optional[int] = Field(None, description="1-based page number")

class AssessmentBlueprint(BaseModel):
    mcqs: int = Field(default=0, description="Recommended number of MCQs")
    short_answers: int = Field(default=0, description="Recommended number of short-answers")
    coding_tasks: int = Field(default=0, description="Recommended number of coding tasks")
    projects: int = Field(default=0, description="Recommended number of projects")

class TeachingNotesModel(BaseModel):
    summary: str = Field(..., description="Concise explanation")
    real_world_analogy: str = Field(..., description="Real-world analogy explaining the topic")
    common_mistakes: List[str] = Field(default_factory=list, description="Common mistakes students make")
    applications: List[str] = Field(default_factory=list, description="Real-world applications of the topic")
    interview_questions: List[str] = Field(default_factory=list, description="Potential interview questions")

class LearningObjectModel(BaseModel):
    topic_id: str = Field(..., description="Unique stable identifier for the topic")
    title: str = Field(..., description="Topic title")
    raw_text: str = Field(..., description="Raw extracted text of the topic")
    summary: str = Field(default="", description="LLM-generated summary of the topic")
    
    # Core LO definitions (Improvement 1)
    what_is_this: str = Field(..., description="Simple overview of what the topic is")
    why_learn_it: str = Field(..., description="Motivation for learning this topic")
    what_should_student_know: str = Field(..., description="Prerequisite knowledge required")
    what_skills_will_they_gain: List[str] = Field(..., description="Skills student will gain")
    what_should_they_build: str = Field(..., description="Practical project/exercise description")
    how_should_it_be_assessed: str = Field(..., description="Assessment strategy description")
    recommended_project: str = Field(..., description="Name of the recommended project")
    learning_objectives: List[str] = Field(..., description="Core learning objectives")
    assessment_types: List[str] = Field(..., description="Assessment formats (MCQ, Coding, Theory, etc.)")
    
    # Core Educational Mapping (Improvement 2)
    concept: str = Field(..., description="Core conceptual domain")
    skill: str = Field(..., description="Core practical skill target")
    outcome: str = Field(..., description="Expected learning outcome statement")
    career_relevance: List[str] = Field(..., description="Career roles where this topic is highly relevant")
    
    # Graph Dependency Nodes (Improvement 3 & 10)
    prerequisites: List[str] = Field(default_factory=list, description="Topic titles required before this one")
    unlocks: List[str] = Field(default_factory=list, description="Topic titles unlocked after this one")
    skill_name: str = Field(..., description="Standardized name of the skill node")
    skill_requires: List[str] = Field(default_factory=list, description="Specific skills required")
    skill_unlocks: List[str] = Field(default_factory=list, description="Specific skills unlocked")
    
    # Teaching Notes (Improvement 4)
    teaching_notes: TeachingNotesModel = Field(..., description="Summary, analogies, mistakes, and interview Qs")
    
    # Mastery Criteria (Improvement 5)
    mastery_criteria: List[str] = Field(..., description="Concrete criteria indicating target mastery is achieved")
    
    # Assessment Blueprint (Improvement 7)
    assessment_blueprint: AssessmentBlueprint = Field(..., description="MCQ, coding, short answer, and project quotas")
    
    # Load and timing (Improvement 8)
    difficulty: str = Field(..., description="Difficulty level (Beginner/Intermediate/Advanced)")
    cognitive_load: str = Field(..., description="Estimated cognitive load (Low/Medium/High)")
    estimated_minutes: int = Field(..., description="Estimated study time in minutes")
    page_range: List[int] = Field(..., description="Start and end page numbers [start, end]")
    
    # Outcomes list (Improvement 9)
    learning_outcomes: List[str] = Field(..., description="Actionable capability outcomes")
    
    # Resources
    keywords: List[str] = Field(default_factory=list, description="Topic keywords")
    examples: List[ExampleModel] = Field(default_factory=list, description="Worked examples")
    formulae: List[FormulaModel] = Field(default_factory=list, description="Mathematical formulas")
    figures: List[FigureModel] = Field(default_factory=list, description="Figures detected")
    subtopics: List[str] = Field(default_factory=list, description="Subtopics list")

class ChapterModel(BaseModel):
    chapter_id: str = Field(..., description="Unique stable identifier for the chapter")
    title: str = Field(..., description="Chapter title")
    summary: str = Field(..., description="LLM-generated summary of the chapter")
    learning_objectives: List[str] = Field(default_factory=list, description="Chapter-level learning objectives")
    difficulty: str = Field(..., description="Chapter difficulty")
    estimated_minutes: int = Field(..., description="Estimated study time in minutes")
    start_page: int = Field(..., description="1-based start page of the chapter")
    end_page: int = Field(..., description="1-based end page of the chapter")
    topics: List[LearningObjectModel] = Field(..., description="Learning objects under this chapter")

class BookMetadata(BaseModel):
    title: str = Field(..., description="Book title")
    author: Optional[str] = Field(None, description="Author name")
    edition: Optional[str] = Field(None, description="Book edition")
    publisher: Optional[str] = Field(None, description="Publisher name")
    target_audience: str = Field(..., description="Target audience level")
    estimated_hours: int = Field(..., description="Estimated total hours to complete")
    estimated_completion_days: int = Field(..., description="Estimated days to complete")
    prerequisites: List[str] = Field(default_factory=list, description="Prerequisite subjects")
    difficulty_level: str = Field(..., description="Overall difficulty level")
    total_chapters: int = Field(..., description="Total count of chapters")
    total_topics: int = Field(..., description="Total count of topics")

class CourseManifest(BaseModel):
    course_name: str = Field(..., description="Manifest course name")
    recommended_learning_order: List[str] = Field(..., description="Optimized learning order of topics (Improvement 6)")
    entry_assessment_topics: List[str] = Field(..., description="Topics recommended for entry level assessment")
    estimated_duration_days: int = Field(..., description="Estimated duration in days")

class CurriculumModel(BaseModel):
    book: BookMetadata = Field(..., description="Book metadata")
    manifest: CourseManifest = Field(..., description="Course Manifest")
    chapters: List[ChapterModel] = Field(..., description="List of chapters")
