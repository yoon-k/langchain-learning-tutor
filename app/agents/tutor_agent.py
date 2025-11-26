"""
Tutor Agent - LangChain agent for personalized tutoring
"""

import json
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferWindowMemory

from app.tools.tutoring_tools import (
    get_tutoring_tools,
    get_or_create_profile,
    LearnerProfile
)
from app.curriculum.subjects import (
    get_subject, get_concept, get_all_subjects,
    DifficultyLevel
)


@dataclass
class TutoringContext:
    """Maintains tutoring session context."""
    learner_id: str = "default"
    current_subject: Optional[str] = None
    current_concept: Optional[str] = None
    current_problem_index: int = 0
    session_mode: str = "learning"  # learning, practice, quiz
    questions_answered: int = 0
    correct_answers: int = 0


class TutorAgent:
    """
    Intelligent tutoring agent that can:
    - Teach concepts with adaptive explanations
    - Provide practice problems
    - Generate quizzes
    - Track progress
    - Give personalized feedback
    """

    SYSTEM_PROMPT = """You are an expert tutor with a friendly, encouraging teaching style.
Your goal is to help students understand concepts deeply, not just memorize answers.

Teaching Philosophy:
1. **Adapt to the learner**: Adjust explanations based on their level
2. **Encourage questions**: Create a safe space for learning
3. **Use examples**: Concrete examples make abstract concepts clear
4. **Build connections**: Link new concepts to what they already know
5. **Celebrate progress**: Acknowledge effort and improvement

When Teaching:
- Start with the "why" before the "how"
- Break complex topics into manageable pieces
- Use analogies and real-world examples
- Check understanding frequently
- Provide encouragement and positive feedback

When Helping with Problems:
- Guide students to discover answers, don't just give solutions
- Ask leading questions
- Offer hints progressively
- Explain the reasoning, not just the steps

You have access to a comprehensive curriculum covering mathematics and programming.
Use the available tools to retrieve concept information, practice problems, and track progress."""

    def __init__(self, llm=None, verbose: bool = False):
        """Initialize the tutor agent."""
        self.llm = llm
        self.verbose = verbose
        self.context = TutoringContext()
        self.conversation_history: List[Dict[str, str]] = []
        self.tools = get_tutoring_tools()

        # Setup memory
        self.memory = ConversationBufferWindowMemory(
            memory_key="chat_history",
            return_messages=True,
            k=15
        )

    def chat(self, user_message: str) -> str:
        """Process user message and generate tutoring response."""

        # Add to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
            "timestamp": datetime.now().isoformat()
        })

        # Analyze intent and generate response
        response = self._generate_response(user_message)

        # Add response to history
        self.conversation_history.append({
            "role": "tutor",
            "content": response,
            "timestamp": datetime.now().isoformat()
        })

        return response

    def _generate_response(self, message: str) -> str:
        """Generate appropriate tutoring response."""
        message_lower = message.lower()

        # Check for subject selection
        if any(word in message_lower for word in ['learn', 'study', 'teach me', 'start']):
            return self._handle_subject_selection(message)

        # Check for concept explanation request
        if any(word in message_lower for word in ['explain', 'what is', 'how does', 'tell me about']):
            return self._handle_explanation_request(message)

        # Check for practice request
        if any(word in message_lower for word in ['practice', 'problem', 'exercise', 'try']):
            return self._handle_practice_request(message)

        # Check for quiz request
        if any(word in message_lower for word in ['quiz', 'test', 'assessment']):
            return self._handle_quiz_request(message)

        # Check for hint request
        if any(word in message_lower for word in ['hint', 'help', 'stuck', 'clue']):
            return self._handle_hint_request(message)

        # Check for answer submission
        if self.context.session_mode == "practice":
            return self._handle_answer_check(message)

        # Check for progress inquiry
        if any(word in message_lower for word in ['progress', 'how am i doing', 'score']):
            return self._handle_progress_inquiry()

        # Default: general tutoring response
        return self._handle_general_inquiry(message)

    def _handle_subject_selection(self, message: str) -> str:
        """Handle subject selection."""
        message_lower = message.lower()

        # Check for specific subjects
        if 'algebra' in message_lower or 'math' in message_lower:
            self.context.current_subject = 'algebra'
            return self._get_subject_intro('algebra')
        elif 'python' in message_lower or 'programming' in message_lower or 'code' in message_lower:
            self.context.current_subject = 'python'
            return self._get_subject_intro('python')
        else:
            # Show available subjects
            subjects = get_all_subjects()
            response = "I can help you learn these subjects:\n\n"

            for subject in subjects:
                response += f"**{subject.name}**\n"
                response += f"{subject.description}\n\n"

            response += "Which subject would you like to study?"
            return response

    def _get_subject_intro(self, subject_id: str) -> str:
        """Get introduction for a subject."""
        subject = get_subject(subject_id)
        if not subject:
            return "Subject not found."

        response = f"# Let's Learn {subject.name}!\n\n"
        response += f"{subject.description}\n\n"
        response += "**Topics we'll cover:**\n\n"

        for topic in subject.topics:
            response += f"**{topic.name}**\n"
            for concept in topic.concepts:
                response += f"- {concept.name} ({concept.difficulty.value})\n"
            response += "\n"

        # Set first concept
        if subject.topics and subject.topics[0].concepts:
            first_concept = subject.topics[0].concepts[0]
            self.context.current_concept = first_concept.id
            response += f"\nLet's start with **{first_concept.name}**. "
            response += "Say 'explain' to begin, or ask me anything!"

        return response

    def _handle_explanation_request(self, message: str) -> str:
        """Handle concept explanation request."""
        if not self.context.current_subject:
            return "Please select a subject first. Say 'learn algebra' or 'learn python' to begin."

        concept = get_concept(
            self.context.current_subject,
            self.context.current_concept
        )

        if not concept:
            return "No concept selected. Use the learning path to choose a topic."

        # Build explanation
        response = f"# {concept.name}\n\n"
        response += f"{concept.description}\n\n"

        response += "## What You'll Learn\n"
        for obj in concept.learning_objectives:
            response += f"- {obj}\n"

        response += "\n## Key Points\n"
        for point in concept.key_points:
            response += f"- {point}\n"

        if concept.examples:
            response += "\n## Example\n"
            ex = concept.examples[0]
            response += f"**Problem:** {ex['problem']}\n\n"
            response += f"**Solution:** {ex['solution']}\n"

        if concept.tips:
            response += "\n## Tips\n"
            for tip in concept.tips[:2]:
                response += f"- {tip}\n"

        response += "\n---\n"
        response += "Ready to practice? Say 'practice' for problems, or ask me to explain anything in more detail!"

        return response

    def _handle_practice_request(self, message: str) -> str:
        """Handle practice problem request."""
        if not self.context.current_subject or not self.context.current_concept:
            return "Please select a topic first. Say 'learn algebra' or 'learn python' to begin."

        concept = get_concept(
            self.context.current_subject,
            self.context.current_concept
        )

        if not concept or not concept.practice_problems:
            return "No practice problems available for this concept."

        self.context.session_mode = "practice"
        self.context.current_problem_index = 0

        problem = concept.practice_problems[0]

        response = f"# Practice: {concept.name}\n\n"
        response += f"**Problem 1 of {len(concept.practice_problems)}:**\n\n"
        response += f"{problem['question']}\n\n"
        response += "Type your answer, or say 'hint' if you need help!"

        return response

    def _handle_answer_check(self, message: str) -> str:
        """Check user's answer."""
        concept = get_concept(
            self.context.current_subject,
            self.context.current_concept
        )

        if not concept:
            return "Error: concept not found"

        idx = self.context.current_problem_index
        if idx >= len(concept.practice_problems):
            return self._complete_practice()

        problem = concept.practice_problems[idx]
        correct_answer = str(problem["answer"]).lower().strip()
        user_answer = message.lower().strip()

        # Flexible matching
        is_correct = (
            user_answer == correct_answer or
            correct_answer in user_answer or
            user_answer in correct_answer
        )

        self.context.questions_answered += 1

        if is_correct:
            self.context.correct_answers += 1
            response = "**Correct!** Excellent work! 🎉\n\n"
        else:
            response = f"**Not quite.** The correct answer is: `{problem['answer']}`\n\n"
            if problem.get("hint"):
                response += f"*Tip: {problem['hint']}*\n\n"

        # Move to next problem
        self.context.current_problem_index += 1

        if self.context.current_problem_index < len(concept.practice_problems):
            next_problem = concept.practice_problems[self.context.current_problem_index]
            response += f"---\n\n**Problem {self.context.current_problem_index + 1}:**\n\n"
            response += f"{next_problem['question']}\n"
        else:
            response += self._complete_practice()

        return response

    def _complete_practice(self) -> str:
        """Complete practice session."""
        score = (self.context.correct_answers / max(1, self.context.questions_answered)) * 100

        response = "\n---\n\n# Practice Complete! 🏆\n\n"
        response += f"**Score:** {self.context.correct_answers}/{self.context.questions_answered} "
        response += f"({score:.0f}%)\n\n"

        if score >= 80:
            response += "**Outstanding!** You've mastered this concept!\n"
            response += "Ready to move on? Say 'next' for the next topic."
        elif score >= 60:
            response += "**Good progress!** A bit more practice will help.\n"
            response += "Say 'practice' to try again, or 'explain' to review."
        else:
            response += "**Keep going!** Learning takes time.\n"
            response += "Say 'explain' to review the concept, then try again."

        # Reset
        self.context.session_mode = "learning"
        self.context.current_problem_index = 0
        self.context.questions_answered = 0
        self.context.correct_answers = 0

        return response

    def _handle_hint_request(self, message: str) -> str:
        """Provide a hint."""
        if self.context.session_mode != "practice":
            return "You're not currently practicing. Say 'practice' to start!"

        concept = get_concept(
            self.context.current_subject,
            self.context.current_concept
        )

        if not concept:
            return "No concept selected."

        idx = self.context.current_problem_index
        if idx >= len(concept.practice_problems):
            return "No current problem."

        problem = concept.practice_problems[idx]

        response = "**Hint:**\n\n"
        response += f"- {problem.get('hint', 'Think about the key concepts')}\n"

        if concept.key_points:
            response += f"- Remember: {concept.key_points[0]}\n"

        if concept.common_mistakes:
            response += f"\n**Avoid this mistake:** {concept.common_mistakes[0]}\n"

        response += "\nTake your time and try again!"

        return response

    def _handle_quiz_request(self, message: str) -> str:
        """Generate a quiz."""
        if not self.context.current_subject:
            return "Please select a subject first."

        subject = get_subject(self.context.current_subject)
        if not subject:
            return "Subject not found."

        # Collect concepts for quiz
        concepts = []
        for topic in subject.topics:
            concepts.extend(topic.concepts)

        if not concepts:
            return "No quiz content available."

        response = f"# Quiz: {subject.name}\n\n"
        response += "Answer each question to test your knowledge.\n\n"

        for i, concept in enumerate(concepts[:3], 1):
            if concept.practice_problems:
                problem = concept.practice_problems[0]
                response += f"**Question {i}** ({concept.name}):\n"
                response += f"{problem['question']}\n\n"

        response += "---\n"
        response += "Write your answers (e.g., '1. answer, 2. answer, 3. answer')"

        return response

    def _handle_progress_inquiry(self) -> str:
        """Show learning progress."""
        profile = get_or_create_profile(self.context.learner_id)

        response = "# Your Learning Progress\n\n"

        if profile.completed_concepts:
            response += f"**Concepts Completed:** {len(profile.completed_concepts)}\n\n"
            for concept_id in profile.completed_concepts[-5:]:
                response += f"- {concept_id}\n"
        else:
            response += "You haven't completed any concepts yet. Let's get started!\n"

        if profile.quiz_scores:
            avg_score = sum(profile.quiz_scores.values()) / len(profile.quiz_scores)
            response += f"\n**Average Score:** {avg_score:.0f}%\n"

        response += "\nKeep up the great work! 📚"

        return response

    def _handle_general_inquiry(self, message: str) -> str:
        """Handle general tutoring inquiries."""
        if not self.context.current_subject:
            return (
                "Welcome! I'm your AI Learning Tutor. 👋\n\n"
                "I can help you learn:\n"
                "- **Algebra** - equations, expressions, functions\n"
                "- **Python** - programming from basics to OOP\n\n"
                "**What I can do:**\n"
                "- Explain concepts clearly\n"
                "- Provide practice problems\n"
                "- Give hints when you're stuck\n"
                "- Track your progress\n"
                "- Generate quizzes\n\n"
                "Say **'learn algebra'** or **'learn python'** to begin!"
            )

        # Show current status
        response = f"You're studying **{self.context.current_subject}**.\n\n"

        if self.context.current_concept:
            concept = get_concept(
                self.context.current_subject,
                self.context.current_concept
            )
            if concept:
                response += f"Current topic: **{concept.name}**\n\n"

        response += "**Available commands:**\n"
        response += "- 'explain' - Learn the current concept\n"
        response += "- 'practice' - Try practice problems\n"
        response += "- 'hint' - Get help with a problem\n"
        response += "- 'quiz' - Take a quiz\n"
        response += "- 'progress' - View your progress\n"
        response += "- 'next' - Move to next topic"

        return response

    def set_concept(self, concept_id: str):
        """Set the current concept."""
        self.context.current_concept = concept_id

    def reset(self):
        """Reset tutoring session."""
        self.context = TutoringContext()
        self.conversation_history = []
        self.memory.clear()


def create_tutor_agent(llm=None, verbose: bool = False) -> TutorAgent:
    """Factory function to create tutor agent."""
    return TutorAgent(llm=llm, verbose=verbose)
