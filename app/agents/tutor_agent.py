"""
Tutor Agent - LangChain agent for adaptive, personalized tutoring.

Supports two execution modes:
1. LLM-backed mode (preferred): uses an Anthropic or OpenAI chat model with
   tool-calling via LangChain's LCEL ``create_tool_calling_agent`` +
   ``AgentExecutor``. Selected automatically when an API key is present.
2. Keyword router fallback: zero-dependency rule-based responder, used when no
   LLM credentials are available. Keeps the demo functional without API keys.
"""

from __future__ import annotations

import logging
import os
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.curriculum.subjects import (
    get_all_subjects,
    get_concept,
    get_subject,
)
from app.tools.tutoring_tools import get_or_create_profile, get_tutoring_tools

if TYPE_CHECKING:
    from langchain_core.language_models import BaseChatModel
    from langchain_core.tools import BaseTool

logger = logging.getLogger(__name__)

DEFAULT_ANTHROPIC_MODEL = "claude-haiku-4-5-20251001"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


@dataclass
class TutorContext:
    """Maintains tutoring session context."""
    user_id: str = "default"
    current_subject: str | None = None
    current_concept: str | None = None
    skill_level: str = "beginner"
    session_mode: str = "learning"  # learning, practice, quiz
    current_problem_index: int = 0
    questions_answered: int = 0
    correct_answers: int = 0
    completed_concepts: list[str] = field(default_factory=list)
    quiz_scores: dict[str, float] = field(default_factory=dict)


def _resolve_llm() -> BaseChatModel | None:
    """Return a chat model based on env config, or ``None`` if unavailable.

    Selection logic:
    - ``LLM_PROVIDER`` env var, one of ``anthropic`` / ``openai`` / ``none``.
    - Otherwise auto-detect from ``ANTHROPIC_API_KEY`` / ``OPENAI_API_KEY``.
    - Returns ``None`` if no provider is usable; caller falls back to the
      keyword router.
    """
    provider = (os.environ.get("LLM_PROVIDER") or "").strip().lower()

    has_anthropic = bool(os.environ.get("ANTHROPIC_API_KEY"))
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))

    if provider == "none":
        return None

    if not provider:
        if has_anthropic:
            provider = "anthropic"
        elif has_openai:
            provider = "openai"
        else:
            return None

    try:
        if provider == "anthropic":
            if not has_anthropic:
                logger.warning("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is missing.")
                return None
            from langchain_anthropic import ChatAnthropic

            model = os.environ.get("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL)
            return ChatAnthropic(model=model, temperature=0.3)

        if provider == "openai":
            if not has_openai:
                logger.warning("LLM_PROVIDER=openai but OPENAI_API_KEY is missing.")
                return None
            from langchain_openai import ChatOpenAI

            model = os.environ.get("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
            return ChatOpenAI(model=model, temperature=0.3)
    except Exception as exc:
        logger.warning("Failed to construct LLM for provider %s: %s", provider, exc)
        return None

    logger.warning("Unknown LLM_PROVIDER=%s; falling back to keyword router.", provider)
    return None


class TutorAgent:
    """Adaptive tutoring agent with optional LLM-backed tool calling."""

    SYSTEM_PROMPT = """You are an expert, adaptive tutor with a friendly and encouraging teaching style.

Your goal is to help students understand concepts deeply, not just memorize answers.

Teaching Philosophy:
1. **Adapt to the learner**: Adjust explanations based on their stated skill level.
2. **Encourage questions**: Create a safe, supportive space for learning.
3. **Use concrete examples**: Ground every abstract idea in a worked example.
4. **Build connections**: Link new ideas to what the learner already knows.
5. **Celebrate progress**: Acknowledge effort and improvement specifically.

When Teaching:
- Start with the "why" before the "how".
- Break complex topics into manageable pieces.
- Use analogies and real-world examples.
- Check understanding frequently with quick questions.
- Provide encouragement and positive feedback.

When Helping with Problems:
- Guide students toward the answer, don't just hand it over.
- Ask leading questions; offer hints progressively.
- Explain the reasoning, not just the steps.

You have access to a curriculum covering mathematics (algebra) and programming (Python),
plus tools for listing subjects, fetching concept details, generating practice problems,
checking answers, hinting, building learning paths, and tracking progress. Prefer using
the tools to ground responses in the curriculum."""

    def __init__(
        self,
        llm: BaseChatModel | None = None,
        verbose: bool = False,
        history_window: int = 10,
    ) -> None:
        """Initialize the tutor agent.

        Args:
            llm: Optional pre-built chat model. If ``None``, one is auto-resolved
                from env (or the keyword router fallback is used).
            verbose: Enable agent executor verbose logging.
            history_window: Number of recent conversation turns to retain.
        """
        self.verbose = verbose
        self.context = TutorContext()
        self.conversation_history: list[dict[str, str]] = []
        # Rolling window of recent (role, content) pairs.
        self._recent_turns: deque[tuple[str, str]] = deque(maxlen=history_window * 2)

        self.tools: list[BaseTool] = get_tutoring_tools()
        self.llm: BaseChatModel | None = llm if llm is not None else _resolve_llm()

        self._agent_executor: Any | None = None
        if self.llm is not None:
            self._agent_executor = self._build_agent_executor()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def llm_enabled(self) -> bool:
        """``True`` if requests are answered by an LLM-backed agent."""
        return self._agent_executor is not None

    def chat(self, user_message: str) -> str:
        """Process a user message and generate a tutoring response."""
        timestamp = datetime.now(UTC).isoformat()
        self.conversation_history.append(
            {"role": "user", "content": user_message, "timestamp": timestamp}
        )
        self._recent_turns.append(("user", user_message))

        try:
            response = self._generate_response(user_message)
        except Exception as exc:
            logger.exception("Agent failed; falling back to keyword router: %s", exc)
            response = self._keyword_response(user_message)

        self.conversation_history.append(
            {
                "role": "assistant",
                "content": response,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        )
        self._recent_turns.append(("assistant", response))
        return response

    def reset(self) -> None:
        """Reset the tutoring session state."""
        self.context = TutorContext()
        self.conversation_history = []
        self._recent_turns.clear()

    def set_concept(self, concept_id: str) -> None:
        """Set the current concept."""
        self.context.current_concept = concept_id

    # ------------------------------------------------------------------
    # LLM-backed agent
    # ------------------------------------------------------------------
    def _build_agent_executor(self) -> Any:
        """Construct a LangChain tool-calling agent executor."""
        # Imported lazily so we only require these when an LLM is configured.
        from langchain.agents import AgentExecutor, create_tool_calling_agent

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.SYSTEM_PROMPT),
                MessagesPlaceholder("chat_history", optional=True),
                ("human", "{input}"),
                MessagesPlaceholder("agent_scratchpad"),
            ]
        )
        agent = create_tool_calling_agent(self.llm, self.tools, prompt)
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=self.verbose,
            max_iterations=6,
            handle_parsing_errors=True,
        )

    def _build_chat_history_messages(self) -> list[tuple[str, str]]:
        """Return prior turns formatted for LangChain message placeholders."""
        history = list(self._recent_turns)[:-1]
        return [
            ("human" if role == "user" else "ai", content) for role, content in history
        ]

    def _generate_response(self, message: str) -> str:
        """Dispatch to LLM-backed agent or keyword router."""
        if self._agent_executor is None:
            return self._keyword_response(message)

        result = self._agent_executor.invoke(
            {
                "input": message,
                "chat_history": self._build_chat_history_messages(),
            }
        )
        output = result.get("output")
        if isinstance(output, list):
            parts: list[str] = []
            for block in output:
                if isinstance(block, dict) and "text" in block:
                    parts.append(str(block["text"]))
                else:
                    parts.append(str(block))
            return "\n".join(parts).strip() or self._keyword_response(message)
        if isinstance(output, str) and output.strip():
            return output
        return self._keyword_response(message)

    # ------------------------------------------------------------------
    # Keyword-router fallback (used when no LLM is available)
    # ------------------------------------------------------------------
    def _keyword_response(self, message: str) -> str:
        """Generate a response using simple keyword routing."""
        message_lower = message.lower()

        if any(
            word in message_lower
            for word in ["learn", "study", "teach me", "start"]
        ):
            return self._handle_subject_selection(message)

        if any(
            word in message_lower
            for word in ["explain", "what is", "how does", "tell me about"]
        ):
            return self._handle_explanation_request(message)

        if any(
            word in message_lower
            for word in ["practice", "problem", "exercise", "try"]
        ):
            return self._handle_practice_request(message)

        if any(
            word in message_lower
            for word in ["quiz", "test", "assessment"]
        ):
            return self._handle_quiz_request(message)

        if any(
            word in message_lower
            for word in ["hint", "help", "stuck", "clue"]
        ):
            return self._handle_hint_request(message)

        if self.context.session_mode == "practice":
            return self._handle_answer_check(message)

        if any(
            word in message_lower
            for word in ["progress", "how am i doing", "score"]
        ):
            return self._handle_progress_inquiry()

        return self._handle_general_inquiry(message)

    def _handle_subject_selection(self, message: str) -> str:
        """Handle subject selection."""
        message_lower = message.lower()

        if "algebra" in message_lower or "math" in message_lower:
            self.context.current_subject = "algebra"
            return self._get_subject_intro("algebra")
        if (
            "python" in message_lower
            or "programming" in message_lower
            or "code" in message_lower
        ):
            self.context.current_subject = "python"
            return self._get_subject_intro("python")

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

        if subject.topics and subject.topics[0].concepts:
            first_concept = subject.topics[0].concepts[0]
            self.context.current_concept = first_concept.id
            response += f"\nLet's start with **{first_concept.name}**. "
            response += "Say 'explain' to begin, or ask me anything!"

        return response

    def _handle_explanation_request(self, message: str) -> str:
        """Handle concept explanation request."""
        if not self.context.current_subject:
            return (
                "Please select a subject first. "
                "Say 'learn algebra' or 'learn python' to begin."
            )

        concept = (
            get_concept(self.context.current_subject, self.context.current_concept)
            if self.context.current_concept
            else None
        )

        if not concept:
            return "No concept selected. Use the learning path to choose a topic."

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
        response += (
            "Ready to practice? Say 'practice' for problems, "
            "or ask me to explain anything in more detail!"
        )

        return response

    def _handle_practice_request(self, message: str) -> str:
        """Handle practice problem request."""
        if not self.context.current_subject or not self.context.current_concept:
            return (
                "Please select a topic first. "
                "Say 'learn algebra' or 'learn python' to begin."
            )

        concept = get_concept(
            self.context.current_subject, self.context.current_concept
        )

        if not concept or not concept.practice_problems:
            return "No practice problems available for this concept."

        self.context.session_mode = "practice"
        self.context.current_problem_index = 0
        self.context.questions_answered = 0
        self.context.correct_answers = 0

        problem = concept.practice_problems[0]

        response = f"# Practice: {concept.name}\n\n"
        response += f"**Problem 1 of {len(concept.practice_problems)}:**\n\n"
        response += f"{problem['question']}\n\n"
        response += "Type your answer, or say 'hint' if you need help!"

        return response

    def _handle_answer_check(self, message: str) -> str:
        """Check the user's answer to the current practice problem."""
        if not self.context.current_subject or not self.context.current_concept:
            return "No active practice session."

        concept = get_concept(
            self.context.current_subject, self.context.current_concept
        )

        if not concept:
            return "Error: concept not found"

        idx = self.context.current_problem_index
        if idx >= len(concept.practice_problems):
            return self._complete_practice()

        problem = concept.practice_problems[idx]
        correct_answer = str(problem["answer"]).lower().strip()
        user_answer = message.lower().strip()

        is_correct = (
            user_answer == correct_answer
            or correct_answer in user_answer
            or user_answer in correct_answer
        )

        self.context.questions_answered += 1

        if is_correct:
            self.context.correct_answers += 1
            response = "**Correct!** Excellent work!\n\n"
        else:
            response = f"**Not quite.** The correct answer is: `{problem['answer']}`\n\n"
            if problem.get("hint"):
                response += f"*Tip: {problem['hint']}*\n\n"

        self.context.current_problem_index += 1

        if self.context.current_problem_index < len(concept.practice_problems):
            next_problem = concept.practice_problems[self.context.current_problem_index]
            response += (
                f"---\n\n**Problem {self.context.current_problem_index + 1}:**\n\n"
            )
            response += f"{next_problem['question']}\n"
        else:
            response += self._complete_practice()

        return response

    def _complete_practice(self) -> str:
        """Finish a practice session, persist progress, and reset state."""
        score = (
            (self.context.correct_answers / max(1, self.context.questions_answered)) * 100
        )

        response = "\n---\n\n# Practice Complete!\n\n"
        response += (
            f"**Score:** {self.context.correct_answers}/"
            f"{self.context.questions_answered} ({score:.0f}%)\n\n"
        )

        if score >= 80:
            response += "**Outstanding!** You've mastered this concept!\n"
            response += "Ready to move on? Say 'next' for the next topic."
        elif score >= 60:
            response += "**Good progress!** A bit more practice will help.\n"
            response += "Say 'practice' to try again, or 'explain' to review."
        else:
            response += "**Keep going!** Learning takes time.\n"
            response += "Say 'explain' to review the concept, then try again."

        # Persist to the learner profile.
        if self.context.current_concept:
            profile = get_or_create_profile(self.context.user_id)
            if self.context.current_concept not in profile.completed_concepts:
                profile.completed_concepts.append(self.context.current_concept)
            profile.quiz_scores[self.context.current_concept] = score
            self.context.completed_concepts = list(profile.completed_concepts)
            self.context.quiz_scores = dict(profile.quiz_scores)

        # Reset practice state.
        self.context.session_mode = "learning"
        self.context.current_problem_index = 0
        self.context.questions_answered = 0
        self.context.correct_answers = 0

        return response

    def _handle_hint_request(self, message: str) -> str:
        """Provide a hint for the current practice problem."""
        if self.context.session_mode != "practice":
            return "You're not currently practicing. Say 'practice' to start!"

        if not self.context.current_subject or not self.context.current_concept:
            return "No concept selected."

        concept = get_concept(
            self.context.current_subject, self.context.current_concept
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
        """Generate a small quiz from the current subject."""
        if not self.context.current_subject:
            return "Please select a subject first."

        subject = get_subject(self.context.current_subject)
        if not subject:
            return "Subject not found."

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
        profile = get_or_create_profile(self.context.user_id)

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

        response += "\nKeep up the great work!"
        return response

    def _handle_general_inquiry(self, message: str) -> str:
        """Handle general tutoring inquiries / welcome message."""
        if not self.context.current_subject:
            return (
                "Welcome! I'm your AI Learning Tutor.\n\n"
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

        response = f"You're studying **{self.context.current_subject}**.\n\n"

        if self.context.current_concept:
            concept = get_concept(
                self.context.current_subject, self.context.current_concept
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


def create_tutor_agent(
    llm: BaseChatModel | None = None, verbose: bool = False
) -> TutorAgent:
    """Factory function to create a tutor agent."""
    return TutorAgent(llm=llm, verbose=verbose)
