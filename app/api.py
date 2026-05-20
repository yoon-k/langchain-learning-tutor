"""
Flask API for Learning Tutor.

Run for development with:

    python -m app.api

For production, prefer running through gunicorn:

    gunicorn --bind 0.0.0.0:5000 --workers 2 app.api:app
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from flask.wrappers import Response
from flask_cors import CORS

from app.agents.tutor_agent import TutorAgent, create_tutor_agent
from app.curriculum.subjects import get_all_subjects, get_concept, get_subject

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_STATIC = _REPO_ROOT / "static"
_DEFAULT_TEMPLATES = _REPO_ROOT / "templates"


def create_app() -> Flask:
    """Application factory."""
    app = Flask(
        __name__,
        static_folder=str(_DEFAULT_STATIC),
        template_folder=str(_DEFAULT_TEMPLATES),
    )
    CORS(app)

    agents: dict[str, TutorAgent] = {}

    def get_agent(session_id: str) -> TutorAgent:
        if session_id not in agents:
            agents[session_id] = create_tutor_agent()
        return agents[session_id]

    @app.route("/")
    def index() -> Response | str:
        # Templates are optional in this repo (the demo lives under docs/).
        if (_DEFAULT_TEMPLATES / "index.html").exists():
            return render_template("index.html")
        return jsonify(
            {
                "service": "learning-tutor",
                "message": "Learning Tutor API. See /api/health and /api/subjects.",
            }
        )

    @app.route("/static/<path:filename>")
    def serve_static(filename: str) -> Response:
        return send_from_directory(app.static_folder, filename)

    @app.route("/api/health", methods=["GET"])
    def health_check() -> Response:
        agent_count = len(agents)
        sample_agent = next(iter(agents.values()), None)
        llm_enabled = sample_agent.llm_enabled if sample_agent is not None else False
        return jsonify(
            {
                "status": "healthy",
                "service": "learning-tutor",
                "timestamp": datetime.now(UTC).isoformat(),
                "active_sessions": agent_count,
                "llm_enabled": llm_enabled,
            }
        )

    @app.route("/api/chat", methods=["POST"])
    def chat() -> tuple[Response, int] | Response:
        data = request.get_json(silent=True) or {}
        session_id = data.get("session_id", "default")
        message = data.get("message", "")

        if not message:
            return jsonify({"error": "Message is required"}), 400

        try:
            agent = get_agent(session_id)
            response = agent.chat(message)
            return jsonify(
                {
                    "response": response,
                    "context": {
                        "subject": agent.context.current_subject,
                        "concept": agent.context.current_concept,
                        "mode": agent.context.session_mode,
                    },
                    "session_id": session_id,
                    "llm_enabled": agent.llm_enabled,
                }
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/subjects", methods=["GET"])
    def list_subjects() -> Response:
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
        return jsonify({"subjects": result})

    @app.route("/api/subjects/<subject_id>", methods=["GET"])
    def get_subject_detail(subject_id: str) -> tuple[Response, int] | Response:
        subject = get_subject(subject_id)
        if not subject:
            return jsonify({"error": "Subject not found"}), 404

        topics = []
        for topic in subject.topics:
            concepts = [
                {
                    "id": concept.id,
                    "name": concept.name,
                    "difficulty": concept.difficulty.value,
                }
                for concept in topic.concepts
            ]
            topics.append(
                {
                    "id": topic.id,
                    "name": topic.name,
                    "description": topic.description,
                    "concepts": concepts,
                    "estimated_hours": topic.estimated_hours,
                }
            )

        return jsonify(
            {
                "id": subject.id,
                "name": subject.name,
                "category": subject.category.value,
                "description": subject.description,
                "topics": topics,
            }
        )

    @app.route("/api/concepts/<subject_id>/<concept_id>", methods=["GET"])
    def get_concept_detail(
        subject_id: str, concept_id: str
    ) -> tuple[Response, int] | Response:
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return jsonify({"error": "Concept not found"}), 404

        return jsonify(
            {
                "id": concept.id,
                "name": concept.name,
                "description": concept.description,
                "difficulty": concept.difficulty.value,
                "learning_objectives": concept.learning_objectives,
                "key_points": concept.key_points,
                "examples": concept.examples,
                "practice_problems": [
                    {"question": p["question"], "hint": p.get("hint")}
                    for p in concept.practice_problems
                ],
                "tips": concept.tips,
                "common_mistakes": concept.common_mistakes,
            }
        )

    @app.route("/api/practice", methods=["POST"])
    def practice() -> tuple[Response, int] | Response:
        """Return practice problems for a given subject/concept."""
        data = request.get_json(silent=True) or {}
        subject_id = data.get("subject_id")
        concept_id = data.get("concept_id")
        count = data.get("count", 3)

        if not subject_id or not concept_id:
            return (
                jsonify({"error": "subject_id and concept_id are required"}),
                400,
            )

        concept = get_concept(subject_id, concept_id)
        if not concept:
            return jsonify({"error": "Concept not found"}), 404

        try:
            count_int = int(count)
        except (TypeError, ValueError):
            count_int = 3

        problems = [
            {
                "index": i,
                "question": p["question"],
                "hint": p.get("hint"),
            }
            for i, p in enumerate(concept.practice_problems[:count_int])
        ]

        return jsonify(
            {
                "subject_id": subject_id,
                "concept_id": concept_id,
                "concept_name": concept.name,
                "problems": problems,
                "total_available": len(concept.practice_problems),
            }
        )

    @app.route("/api/check-answer", methods=["POST"])
    def check_answer() -> tuple[Response, int] | Response:
        """Check a user's answer to a practice problem."""
        data = request.get_json(silent=True) or {}
        subject_id = data.get("subject_id")
        concept_id = data.get("concept_id")
        problem_index = data.get("problem_index", 0)
        user_answer = data.get("user_answer", "")

        if not subject_id or not concept_id:
            return (
                jsonify({"error": "subject_id and concept_id are required"}),
                400,
            )

        concept = get_concept(subject_id, concept_id)
        if not concept:
            return jsonify({"error": "Concept not found"}), 404

        try:
            idx = int(problem_index)
        except (TypeError, ValueError):
            return jsonify({"error": "problem_index must be an integer"}), 400

        if idx < 0 or idx >= len(concept.practice_problems):
            return jsonify({"error": "problem_index out of range"}), 400

        problem = concept.practice_problems[idx]
        correct_answer = str(problem["answer"]).lower().strip()
        clean = str(user_answer).lower().strip()

        is_correct = (
            clean == correct_answer
            or clean in correct_answer
            or correct_answer in clean
        )

        return jsonify(
            {
                "is_correct": is_correct,
                "user_answer": user_answer,
                "correct_answer": problem["answer"],
                "hint": problem.get("hint"),
                "feedback": (
                    "Correct! Well done!"
                    if is_correct
                    else f"Not quite. The correct answer is: {problem['answer']}"
                ),
            }
        )

    @app.route("/api/session/reset", methods=["POST"])
    def reset_session() -> Response:
        data = request.get_json(silent=True) or {}
        session_id = data.get("session_id", "default")

        if session_id in agents:
            agents[session_id].reset()
            del agents[session_id]

        return jsonify({"status": "reset", "session_id": session_id})

    return app


app = create_app()


if __name__ == "__main__":
    # Development entry point only. Use gunicorn (or another WSGI server) in
    # production: ``gunicorn --bind 0.0.0.0:5000 --workers 2 app.api:app``.
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
