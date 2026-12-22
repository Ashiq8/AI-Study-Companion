import logging
from typing import Dict, Any, List, Optional
from llm.llm_service import LLMService
from curriculum.models import LearningObjectModel, FigureModel, ExampleModel, FormulaModel, AssessmentBlueprint, TeachingNotesModel
from curriculum.utils import extract_json_from_text, generate_stable_id

logger = logging.getLogger(__name__)

class TopicAnalyzer:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def analyze_topic(
        self,
        book_title: str,
        chapter_title: str,
        topic_title: str,
        raw_text: str,
        start_page: int,
        end_page: int,
        subtopics: List[str],
        known_topic_titles: Optional[List[str]] = None
    ) -> LearningObjectModel:
        """
        Runs deep LLM analysis on the topic's text to build the full Learning Object Model.
        """
        # If raw text is too long, truncate it to fit the Ollama/Llama3 context (e.g. max ~15000 chars)
        max_chars = 15000
        truncated_text = raw_text
        if len(raw_text) > max_chars:
            truncated_text = raw_text[:max_chars//2] + "\n\n[... TRUNCATED FOR CONTEXT WINDOW ...]\n\n" + raw_text[-max_chars//2:]

        prompt = f"""
You are an expert Educational Analyst and Curriculum Architect. Analyze the following raw textbook chapter/section content for the topic "{topic_title}".
Your job is to convert this topic content into a highly structured "Learning Object" JSON block containing full educational metadata.

Topic: {topic_title}
Chapter: {chapter_title}
Book: {book_title}
Page Range: {start_page} to {end_page}
Subtopics identified: {subtopics}
Allowed course topic titles for prerequisite/unlock relationships: {known_topic_titles or [topic_title]}

Raw Text Content:
{truncated_text}

Instructions:
1. Populate all fields of the JSON Schema below.
2. Under "examples", scan the text for any worked/practical examples and extract them.
3. Under "formulae", extract mathematical formulas or key algorithms/pseudocodes in text format.
4. Under "figures", if the text references figures/diagrams (e.g. "Figure 2.1 shows...", "see Fig. 1.2"), extract the figure number, page number (keep it within {start_page} to {end_page}), and caption. Do NOT store image bytes, only metadata.
5. Estimate Study Time ("estimated_minutes", between 15 to 120 minutes) and Cognitive Load ("Low", "Medium", "High").
6. Set Difficulty to one of "Beginner", "Intermediate", or "Advanced".
7. Extract 4-8 keywords.
8. Define 3-5 learning objectives and learning outcomes.
9. Create teaching notes (analogy, mistakes, interview questions, applications).
10. Define the prerequisites (what topics/skills are required before this) and unlocks (what topics/skills are unlocked after this).
   For the prerequisites and unlocks lists, use only exact titles from the allowed course topic list above. Include a relationship only when the provided source text supports it. Use an empty list when no in-course relationship is supported; do not invent course topics.
11. Define the skill node name, required skills, and unlocked skills.
12. Establish Mastery Criteria (specific checklist items to finish).
13. Return ONLY a valid JSON object matching the JSON schema. Do not write any explanations or conversational preambles.

JSON Schema:
{{
  "what_is_this": "Simple description of this topic.",
  "why_learn_it": "Motivation for learning this topic.",
  "what_should_student_know": "Prerequisite knowledge required.",
  "what_skills_will_they_gain": ["Skill A", "Skill B"],
  "what_should_they_build": "Practical assignment description.",
  "how_should_it_be_assessed": "Assessment recommendation.",
  "recommended_project": "Project title.",
  "learning_objectives": ["Objective 1", "Objective 2"],
  "assessment_types": ["MCQ", "Coding", "Theory"],
  "concept": "Core educational concept.",
  "skill": "Practical skill target.",
  "outcome": "Expected outcome statement.",
  "career_relevance": ["Job Role 1", "Job Role 2"],
  "prerequisites": ["Prerequisite Topic 1"],
  "unlocks": ["Unlocked Topic 1"],
  "skill_name": "Standardized skill name.",
  "skill_requires": ["Prerequisite Skill 1"],
  "skill_unlocks": ["Unlocked Skill 1"],
  "teaching_notes": {{
    "real_world_analogy": "A real-world analogy explaining this topic.",
    "common_mistakes": ["Mistake A", "Mistake B"],
    "applications": ["Application A", "Application B"],
    "interview_questions": ["Question A", "Question B"]
  }},
  "mastery_criteria": ["Criteria A", "Criteria B"],
  "assessment_blueprint": {{
    "mcqs": 5,
    "short_answers": 2,
    "coding_tasks": 1,
    "projects": 1
  }},
  "difficulty": "Beginner",
  "cognitive_load": "Medium",
  "estimated_minutes": 45,
  "learning_outcomes": ["Outcome A", "Outcome B"],
  "keywords": ["Keyword A", "Keyword B"],
  "examples": [
    {{
      "text": "Worked example details.",
      "page_number": {start_page}
    }}
  ],
  "formulae": [
    {{
      "text": "Formula details.",
      "page_number": {start_page}
    }}
  ],
  "figures": [
    {{
      "figure_number": "Figure 1.1",
      "caption": "Figure caption.",
      "page_number": {start_page}
    }}
  ]
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        if not parsed or not isinstance(parsed, dict):
            logger.warning(f"Topic analysis JSON parsing failed for '{topic_title}'. Using fallbacks.")
            parsed = {}

        # Safe extraction and validation
        lo_id = generate_stable_id("topic", book_title, chapter_title, topic_title)

        known_titles = known_topic_titles or [topic_title]
        known_by_normalized_title = {
            " ".join(title.casefold().split()): title
            for title in known_titles
            if isinstance(title, str) and title.strip()
        }

        def resolve_course_relations(values):
            if not isinstance(values, list):
                return []
            resolved = []
            for value in values:
                if not isinstance(value, str):
                    continue
                canonical = known_by_normalized_title.get(" ".join(value.casefold().split()))
                if canonical and canonical.casefold() != topic_title.casefold() and canonical not in resolved:
                    resolved.append(canonical)
            return resolved

        prerequisites = resolve_course_relations(parsed.get("prerequisites"))
        unlocks = resolve_course_relations(parsed.get("unlocks"))
        
        # Build examples
        examples_list = []
        for ex in parsed.get("examples", []):
            if isinstance(ex, dict) and "text" in ex:
                examples_list.append(ExampleModel(
                    text=ex["text"],
                    page_number=ex.get("page_number") or start_page
                ))
                
        # Build formulae
        formulae_list = []
        for f in parsed.get("formulae", []):
            if isinstance(f, dict) and "text" in f:
                formulae_list.append(FormulaModel(
                    text=f["text"],
                    page_number=f.get("page_number") or start_page
                ))
                
        # Build figures
        figures_list = []
        for fig in parsed.get("figures", []):
            if isinstance(fig, dict) and "figure_number" in fig:
                figures_list.append(FigureModel(
                    figure_number=fig["figure_number"],
                    caption=fig.get("caption") or "Illustration",
                    page_number=fig.get("page_number") or start_page
                ))

        # Build teaching notes
        t_notes_raw = parsed.get("teaching_notes") or {}
        teaching_notes = TeachingNotesModel(
            summary=parsed.get("what_is_this") or f"Overview of {topic_title}.",
            real_world_analogy=t_notes_raw.get("real_world_analogy") or f"Think of {topic_title} as a workflow.",
            common_mistakes=t_notes_raw.get("common_mistakes") or ["Not testing with various inputs."],
            applications=t_notes_raw.get("applications") or ["Software Engineering"],
            interview_questions=t_notes_raw.get("interview_questions") or [f"Explain how {topic_title} works."]
        )
        
        # Build assessment blueprints
        bp_raw = parsed.get("assessment_blueprint") or {}
        blueprint = AssessmentBlueprint(
            mcqs=bp_raw.get("mcqs") or 5,
            short_answers=bp_raw.get("short_answers") or 2,
            coding_tasks=bp_raw.get("coding_tasks") or 0,
            projects=bp_raw.get("projects") or 0
        )
        
        # Build and return LearningObjectModel
        return LearningObjectModel(
            topic_id=lo_id,
            title=topic_title,
            raw_text=raw_text,
            what_is_this=parsed.get("what_is_this") or f"This topic covers {topic_title}.",
            why_learn_it=parsed.get("why_learn_it") or f"To understand foundational concepts of {topic_title}.",
            what_should_student_know=parsed.get("what_should_student_know") or "Basic computer literacy and mathematics.",
            what_skills_will_they_gain=parsed.get("what_skills_will_they_gain") or [f"Ability to explain {topic_title}."],
            what_should_they_build=parsed.get("what_should_they_build") or "A small validation exercise.",
            how_should_it_be_assessed=parsed.get("how_should_it_be_assessed") or "Self-assessment checklist and MCQs.",
            recommended_project=parsed.get("recommended_project") or f"{topic_title} Application",
            learning_objectives=parsed.get("learning_objectives") or [f"Understand {topic_title} fundamentals."],
            assessment_types=parsed.get("assessment_types") or ["MCQ", "Theory"],
            concept=parsed.get("concept") or topic_title,
            skill=parsed.get("skill") or f"Working with {topic_title}",
            outcome=parsed.get("outcome") or f"Mastery of {topic_title}",
            career_relevance=parsed.get("career_relevance") or ["Software Developer"],
            prerequisites=prerequisites,
            unlocks=unlocks,
            skill_name=parsed.get("skill_name") or topic_title,
            skill_requires=parsed.get("skill_requires") or [],
            skill_unlocks=parsed.get("skill_unlocks") or [],
            teaching_notes=teaching_notes,
            mastery_criteria=parsed.get("mastery_criteria") or [f"Explain {topic_title} clearly.", f"Apply {topic_title} in simple exercises."],
            assessment_blueprint=blueprint,
            difficulty=parsed.get("difficulty") or "Beginner",
            cognitive_load=parsed.get("cognitive_load") or "Medium",
            estimated_minutes=parsed.get("estimated_minutes") or 45,
            page_range=[start_page, end_page],
            learning_outcomes=parsed.get("learning_outcomes") or [f"Apply {topic_title} to solve practical problems."],
            keywords=parsed.get("keywords") or [topic_title.lower()],
            examples=examples_list,
            formulae=formulae_list,
            figures=figures_list,
            subtopics=subtopics
        )
