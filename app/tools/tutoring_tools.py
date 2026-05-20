"""
Tutoring Tools - LangChain tools for educational assistance.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from app.curriculum.subjects import (
    Concept,
    DifficultyLevel,
    get_all_subjects,
    get_concept,
    get_subject,
)


@dataclass
class LearnerProfile:
    """Tracks learner progress and preferences."""
    learner_id: str
    current_subject: str | None = None
    current_concept: str | None = None
    completed_concepts: list[str] = field(default_factory=list)
    quiz_scores: dict[str, float] = field(default_factory=dict)
    preferred_style: str = "balanced"  # visual, verbal, practical, balanced
    difficulty_preference: str = "adaptive"


# In-process registry of learner profiles. Keyed by ``learner_id``.
learner_profiles: dict[str, LearnerProfile] = {}


def get_or_create_profile(learner_id: str) -> LearnerProfile:
    """Get or create a learner profile."""
    if learner_id not in learner_profiles:
        learner_profiles[learner_id] = LearnerProfile(learner_id=learner_id)
    return learner_profiles[learner_id]


class ListSubjectsInput(BaseModel):
    """Input for listing subjects."""


class ListSubjectsTool(BaseTool):
    """Tool for listing available subjects."""
    name: str = "list_subjects"
    description: str = "List all available subjects for learning"
    args_schema: type[BaseModel] = ListSubjectsInput

    def _run(self) -> str:
        subjects = get_all_subjects()
        result = []
        for subject in subjects:
            topics_count = len(subject.topics)
            concepts_count = sum(len(t.concepts) for t in subject.topics)
            result.append(
                {
                    "id": subject.id,
                    "name": subject.name,
                    "category": subject.category.value,
                    "description": subject.description,
                    "topics": topics_count,
                    "concepts": concepts_count,
                }
            )
        return json.dumps({"subjects": result}, indent=2)


class GetConceptInput(BaseModel):
    """Input for getting concept details."""
    subject_id: str = Field(description="Subject ID (e.g., 'algebra', 'python')")
    concept_id: str = Field(description="Concept ID to retrieve")


class GetConceptTool(BaseTool):
    """Tool for getting detailed concept information."""
    name: str = "get_concept"
    description: str = "Get detailed information about a learning concept"
    args_schema: type[BaseModel] = GetConceptInput

    def _run(self, subject_id: str, concept_id: str) -> str:
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return json.dumps({"error": "Concept not found"})

        return json.dumps(
            {
                "id": concept.id,
                "name": concept.name,
                "description": concept.description,
                "difficulty": concept.difficulty.value,
                "prerequisites": concept.prerequisites,
                "learning_objectives": concept.learning_objectives,
                "key_points": concept.key_points,
                "examples": concept.examples[:3],
                "tips": concept.tips,
                "common_mistakes": concept.common_mistakes,
            },
            indent=2,
        )


class ExplainConceptInput(BaseModel):
    """Input for concept explanation."""
    subject_id: str = Field(description="Subject ID")
    concept_id: str = Field(description="Concept to explain")
    detail_level: str = Field(
        default="medium",
        description="Level of detail: brief, medium, comprehensive",
    )


class ExplainConceptTool(BaseTool):
    """Tool for explaining a concept."""
    name: str = "explain_concept"
    description: str = "Get a detailed explanation of a learning concept"
    args_schema: type[BaseModel] = ExplainConceptInput

    def _run(
        self,
        subject_id: str,
        concept_id: str,
        detail_level: str = "medium",
    ) -> str:
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return json.dumps({"error": "Concept not found"})

        if detail_level == "brief":
            explanation: dict = {
                "title": concept.name,
                "summary": concept.description,
                "key_points": concept.key_points[:3],
            }
        elif detail_level == "comprehensive":
            explanation = {
                "title": concept.name,
                "description": concept.description,
                "learning_objectives": concept.learning_objectives,
                "key_points": concept.key_points,
                "detailed_examples": concept.examples,
                "common_mistakes_to_avoid": concept.common_mistakes,
                "study_tips": concept.tips,
                "prerequisites": concept.prerequisites,
            }
        else:  # medium
            explanation = {
                "title": concept.name,
                "description": concept.description,
                "key_points": concept.key_points,
                "example": concept.examples[0] if concept.examples else None,
                "tips": concept.tips[:2],
            }

        return json.dumps(explanation, indent=2)


class GetPracticeProblemsInput(BaseModel):
    """Input for practice problems."""
    subject_id: str = Field(description="Subject ID")
    concept_id: str = Field(description="Concept for practice")
    count: int = Field(default=3, description="Number of problems to get")


class GetPracticeProblemsTool(BaseTool):
    """Tool for getting practice problems."""
    name: str = "get_practice_problems"
    description: str = "Get practice problems for a specific concept"
    args_schema: type[BaseModel] = GetPracticeProblemsInput

    def _run(
        self,
        subject_id: str,
        concept_id: str,
        count: int = 3,
    ) -> str:
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return json.dumps({"error": "Concept not found"})

        problems = concept.practice_problems[:count]

        return json.dumps(
            {
                "concept": concept.name,
                "problems": [
                    {
                        "question": p["question"],
                        "hint": p.get("hint", "Think step by step"),
                    }
                    for p in problems
                ],
                "total_available": len(concept.practice_problems),
            },
            indent=2,
        )


class CheckAnswerInput(BaseModel):
    """Input for checking an answer."""
    subject_id: str = Field(description="Subject ID")
    concept_id: str = Field(description="Concept ID")
    problem_index: int = Field(description="Index of the problem (0-based)")
    user_answer: str = Field(description="User's answer to check")


class CheckAnswerTool(BaseTool):
    """Tool for checking practice problem answers."""
    name: str = "check_answer"
    description: str = "Check if a user's answer to a practice problem is correct"
    args_schema: type[BaseModel] = CheckAnswerInput

    def _run(
        self,
        subject_id: str,
        concept_id: str,
        problem_index: int,
        user_answer: str,
    ) -> str:
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return json.dumps({"error": "Concept not found"})

        if problem_index >= len(concept.practice_problems):
            return json.dumps({"error": "Problem index out of range"})

        problem = concept.practice_problems[problem_index]
        correct_answer = str(problem["answer"]).lower().strip()
        user_answer_clean = user_answer.lower().strip()

        # Flexible matching
        is_correct = (
            user_answer_clean == correct_answer
            or user_answer_clean in correct_answer
            or correct_answer in user_answer_clean
        )

        result: dict = {
            "is_correct": is_correct,
            "user_answer": user_answer,
            "correct_answer": problem["answer"],
        }

        if is_correct:
            result["feedback"] = "Correct! Well done!"
        else:
            result["feedback"] = f"Not quite. The correct answer is: {problem['answer']}"
            result["hint"] = problem.get("hint", "Review the key concepts and try again")

        return json.dumps(result, indent=2)


class GenerateQuizInput(BaseModel):
    """Input for quiz generation."""
    subject_id: str = Field(description="Subject ID")
    concept_ids: list[str] = Field(description="List of concept IDs to include")
    num_questions: int = Field(default=5, description="Number of questions")


class GenerateQuizTool(BaseTool):
    """Tool for generating a quiz."""
    name: str = "generate_quiz"
    description: str = "Generate a quiz covering specified concepts"
    args_schema: type[BaseModel] = GenerateQuizInput

    def _run(
        self,
        subject_id: str,
        concept_ids: list[str],
        num_questions: int = 5,
    ) -> str:
        questions = []

        for concept_id in concept_ids:
            concept = get_concept(subject_id, concept_id)
            if not concept:
                continue

            for problem in concept.practice_problems:
                if len(questions) >= num_questions:
                    break

                correct = str(problem["answer"])

                wrong_options = self._generate_wrong_options(correct, concept)
                options = [correct, *wrong_options[:3]]
                random.shuffle(options)

                questions.append(
                    {
                        "question": problem["question"],
                        "options": options,
                        "concept": concept.name,
                        "hint": problem.get("hint"),
                    }
                )

        return json.dumps(
            {
                "quiz_id": f"quiz_{random.randint(1000, 9999)}",
                "subject": subject_id,
                "questions": questions[:num_questions],
                "total_questions": len(questions[:num_questions]),
            },
            indent=2,
        )

    def _generate_wrong_options(self, correct: str, concept: Concept) -> list[str]:
        """Generate plausible wrong options."""
        wrong: list[str]

        try:
            num = float(correct)
            wrong = [
                str(num + random.randint(1, 5)),
                str(num - random.randint(1, 5)),
                str(num * 2),
            ]
        except ValueError:
            wrong = [
                f"{correct}_wrong1",
                "None of the above",
                "Cannot be determined",
            ]

        return wrong


class GetHintInput(BaseModel):
    """Input for getting a hint."""
    subject_id: str = Field(description="Subject ID")
    concept_id: str = Field(description="Concept ID")
    problem_index: int = Field(description="Problem index")


class GetHintTool(BaseTool):
    """Tool for getting hints on problems."""
    name: str = "get_hint"
    description: str = "Get a hint for a practice problem"
    args_schema: type[BaseModel] = GetHintInput

    def _run(
        self,
        subject_id: str,
        concept_id: str,
        problem_index: int,
    ) -> str:
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return json.dumps({"error": "Concept not found"})

        if problem_index >= len(concept.practice_problems):
            return json.dumps({"error": "Problem not found"})

        problem = concept.practice_problems[problem_index]

        hints = [
            problem.get("hint", "Think about the key concepts"),
            (
                f"Review the key point: {concept.key_points[0]}"
                if concept.key_points
                else "Review the basics"
            ),
            (
                f"Common mistake to avoid: {concept.common_mistakes[0]}"
                if concept.common_mistakes
                else "Take your time"
            ),
        ]

        return json.dumps(
            {
                "hints": hints,
                "concept_tip": (
                    concept.tips[0]
                    if concept.tips
                    else "Break the problem into smaller steps"
                ),
            },
            indent=2,
        )


class GetLearningPathInput(BaseModel):
    """Input for learning path."""
    subject_id: str = Field(description="Subject ID")
    current_level: str = Field(default="beginner", description="Current skill level")


class GetLearningPathTool(BaseTool):
    """Tool for generating a personalized learning path."""
    name: str = "get_learning_path"
    description: str = "Get a recommended learning path for a subject"
    args_schema: type[BaseModel] = GetLearningPathInput

    def _run(self, subject_id: str, current_level: str = "beginner") -> str:
        subject = get_subject(subject_id)
        if not subject:
            return json.dumps({"error": "Subject not found"})

        # Map level to difficulty cap (string ordering against the enum values).
        difficulty_order = {
            "beginner": 0,
            "intermediate": 1,
            "advanced": 2,
            "expert": 3,
        }
        target_rank = difficulty_order.get(current_level, 0)

        path = []
        for topic in subject.topics:
            topic_concepts = []
            for concept in topic.concepts:
                concept_rank = difficulty_order.get(concept.difficulty.value, 0)
                if concept_rank <= target_rank:
                    topic_concepts.append(
                        {
                            "id": concept.id,
                            "name": concept.name,
                            "difficulty": concept.difficulty.value,
                            "prerequisites": concept.prerequisites,
                            "estimated_time": "30-45 min",
                        }
                    )

            if topic_concepts:
                path.append(
                    {
                        "topic": topic.name,
                        "description": topic.description,
                        "concepts": topic_concepts,
                        "estimated_hours": topic.estimated_hours,
                    }
                )

        return json.dumps(
            {
                "subject": subject.name,
                "recommended_path": path,
                "total_concepts": sum(len(p["concepts"]) for p in path),
            },
            indent=2,
        )


class UpdateProgressInput(BaseModel):
    """Input for updating progress."""
    learner_id: str = Field(description="Learner identifier")
    concept_id: str = Field(description="Concept completed")
    score: float | None = Field(default=None, description="Quiz score if applicable")


class UpdateProgressTool(BaseTool):
    """Tool for updating learner progress."""
    name: str = "update_progress"
    description: str = "Update learner's progress after completing a concept or quiz"
    args_schema: type[BaseModel] = UpdateProgressInput

    def _run(
        self,
        learner_id: str,
        concept_id: str,
        score: float | None = None,
    ) -> str:
        profile = get_or_create_profile(learner_id)

        if concept_id not in profile.completed_concepts:
            profile.completed_concepts.append(concept_id)

        if score is not None:
            profile.quiz_scores[concept_id] = score

        avg = (
            sum(profile.quiz_scores.values()) / len(profile.quiz_scores)
            if profile.quiz_scores
            else None
        )

        return json.dumps(
            {
                "learner_id": learner_id,
                "concept_completed": concept_id,
                "total_completed": len(profile.completed_concepts),
                "average_score": avg,
            },
            indent=2,
        )


# Map difficulty level enum values for the difficulty enum (referenced externally).
_ = DifficultyLevel  # keep import alive for type-hinting users


def get_tutoring_tools() -> list[BaseTool]:
    """Get all tutoring tools."""
    return [
        ListSubjectsTool(),
        GetConceptTool(),
        ExplainConceptTool(),
        GetPracticeProblemsTool(),
        CheckAnswerTool(),
        GenerateQuizTool(),
        GetHintTool(),
        GetLearningPathTool(),
        UpdateProgressTool(),
    ]
