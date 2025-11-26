"""
Flask API for Learning Tutor
"""

import os
import json
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from datetime import datetime

from app.agents.tutor_agent import TutorAgent, create_tutor_agent
from app.curriculum.subjects import get_all_subjects, get_subject, get_concept


def create_app():
    """Create and configure Flask application."""
    app = Flask(__name__,
                static_folder='../static',
                template_folder='../templates')
    CORS(app)

    # Store tutors per session
    tutors = {}

    def get_tutor(session_id: str) -> TutorAgent:
        if session_id not in tutors:
            tutors[session_id] = create_tutor_agent()
        return tutors[session_id]

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/static/<path:filename>')
    def serve_static(filename):
        return send_from_directory(app.static_folder, filename)

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'service': 'learning-tutor',
            'timestamp': datetime.utcnow().isoformat()
        })

    @app.route('/api/chat', methods=['POST'])
    def chat():
        data = request.json
        session_id = data.get('session_id', 'default')
        message = data.get('message', '')

        if not message:
            return jsonify({'error': 'Message is required'}), 400

        try:
            tutor = get_tutor(session_id)
            response = tutor.chat(message)

            return jsonify({
                'response': response,
                'context': {
                    'subject': tutor.context.current_subject,
                    'concept': tutor.context.current_concept,
                    'mode': tutor.context.session_mode
                },
                'session_id': session_id
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/subjects', methods=['GET'])
    def list_subjects():
        subjects = get_all_subjects()
        result = []
        for subject in subjects:
            topics_count = len(subject.topics)
            concepts_count = sum(len(t.concepts) for t in subject.topics)
            result.append({
                "id": subject.id,
                "name": subject.name,
                "category": subject.category.value,
                "description": subject.description,
                "topics": topics_count,
                "concepts": concepts_count
            })
        return jsonify({'subjects': result})

    @app.route('/api/subjects/<subject_id>', methods=['GET'])
    def get_subject_detail(subject_id):
        subject = get_subject(subject_id)
        if not subject:
            return jsonify({'error': 'Subject not found'}), 404

        topics = []
        for topic in subject.topics:
            concepts = []
            for concept in topic.concepts:
                concepts.append({
                    'id': concept.id,
                    'name': concept.name,
                    'difficulty': concept.difficulty.value
                })
            topics.append({
                'id': topic.id,
                'name': topic.name,
                'description': topic.description,
                'concepts': concepts,
                'estimated_hours': topic.estimated_hours
            })

        return jsonify({
            'id': subject.id,
            'name': subject.name,
            'description': subject.description,
            'topics': topics
        })

    @app.route('/api/concepts/<subject_id>/<concept_id>', methods=['GET'])
    def get_concept_detail(subject_id, concept_id):
        concept = get_concept(subject_id, concept_id)
        if not concept:
            return jsonify({'error': 'Concept not found'}), 404

        return jsonify({
            'id': concept.id,
            'name': concept.name,
            'description': concept.description,
            'difficulty': concept.difficulty.value,
            'learning_objectives': concept.learning_objectives,
            'key_points': concept.key_points,
            'examples': concept.examples,
            'practice_problems': [
                {'question': p['question'], 'hint': p.get('hint')}
                for p in concept.practice_problems
            ],
            'tips': concept.tips,
            'common_mistakes': concept.common_mistakes
        })

    @app.route('/api/session/reset', methods=['POST'])
    def reset_session():
        data = request.json
        session_id = data.get('session_id', 'default')

        if session_id in tutors:
            tutors[session_id].reset()
            del tutors[session_id]

        return jsonify({'status': 'reset', 'session_id': session_id})

    return app


app = create_app()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
