# AI Learning Tutor

LangChain-powered personalized learning assistant with adaptive tutoring.

## Live Demo

[**View Demo**](https://yoon-k.github.io/langchain-learning-tutor/)

## Features

- **Adaptive Learning**: Content adjusts to learner's skill level
- **Interactive Practice**: Problems with hints and instant feedback
- **Progress Tracking**: Track completed concepts and quiz scores
- **Multiple Subjects**: Algebra and Python programming
- **Comprehensive Curriculum**: Structured learning paths

## Architecture

```
langchain-learning-tutor/
├── app/
│   ├── agents/
│   │   └── tutor_agent.py        # Main tutoring agent
│   ├── curriculum/
│   │   └── subjects.py           # Subject content and structure
│   ├── tools/
│   │   └── tutoring_tools.py     # LangChain tools
│   └── api.py                    # Flask API
├── docs/                         # GitHub Pages demo
└── requirements.txt
```

## LangChain Components

### Tutoring Tools
```python
from app.tools.tutoring_tools import get_tutoring_tools

tools = get_tutoring_tools()
# ListSubjectsTool - List available subjects
# GetConceptTool - Get concept details
# ExplainConceptTool - Get detailed explanations
# GetPracticeProblemsTool - Get practice problems
# CheckAnswerTool - Check user answers
# GenerateQuizTool - Generate quizzes
# GetHintTool - Get hints for problems
# GetLearningPathTool - Get personalized learning path
# UpdateProgressTool - Track learner progress
```

### Agent Usage
```python
from app.agents.tutor_agent import create_tutor_agent

tutor = create_tutor_agent()

# Start learning
response = tutor.chat("Learn algebra")
response = tutor.chat("explain")
response = tutor.chat("practice")

# Submit answer
response = tutor.chat("x = 7")

# Get help
response = tutor.chat("hint")
```

### Curriculum Structure
```python
from app.curriculum.subjects import get_subject, get_concept

# Get subject
algebra = get_subject("algebra")

# Get specific concept
concept = get_concept("algebra", "alg_equations")
print(concept.key_points)
print(concept.practice_problems)
```

## Available Subjects

### Algebra
- Variables and Expressions
- Solving Linear Equations
- Quadratic Equations

### Python Programming
- Python Basics
- Functions
- Lists and Comprehensions
- Object-Oriented Programming

## Installation

```bash
git clone https://github.com/yoon-k/langchain-learning-tutor.git
cd langchain-learning-tutor

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt
python -m app.api
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Chat with the tutor |
| `/api/subjects` | GET | List all subjects |
| `/api/subjects/<id>` | GET | Get subject details |
| `/api/concepts/<subject>/<concept>` | GET | Get concept details |

## License

MIT License
