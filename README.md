# AI Learning Tutor

LangChain-powered personalized learning assistant that adapts to each learner,
explains concepts, drills practice problems, and tracks progress.

## Live Demo

[**View Demo**](https://MUSE-CODE-SPACE.github.io/langchain-learning-tutor/)

## Features

- **Adaptive Learning**: Content adjusts to learner's skill level
- **Interactive Practice**: Problems with hints and instant feedback
- **Progress Tracking**: Track completed concepts and quiz scores
- **Multiple Subjects**: Algebra and Python programming
- **Comprehensive Curriculum**: Structured topics, concepts, examples, tips
- **LLM + Tool Calling**: LangChain 1.x `create_agent` tool-calling agent with Anthropic/OpenAI auto-detect
- **Keyword Router Fallback**: Works offline / no API keys for demos and CI

## Quick Start

### Using `pip`

```bash
git clone https://github.com/MUSE-CODE-SPACE/langchain-learning-tutor.git
cd langchain-learning-tutor

python3.12 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Editable install with dev extras (pytest, ruff, mypy).
pip install -e ".[dev]"

# (optional) configure LLM keys
cp .env.example .env

# Start the dev server
python -m app.api
```

### Using `uv`

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"
python -m app.api
```

### Using `make`

```bash
make install
make dev
make test
make lint
```

## LLM Modes

The agent supports two execution modes and selects one automatically at startup:

| Mode | When it activates | Behavior |
|------|-------------------|----------|
| **LLM-backed** | `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` is set | LangChain 1.x `create_agent` (LangGraph tool-calling loop), with the tutoring tools bound to the model |
| **Keyword router (fallback)** | No API keys present, or `LLM_PROVIDER=none` | Pure-Python rule-based responses, no external calls. Useful for demos, tests, and CI |

You can force a provider with `LLM_PROVIDER=anthropic|openai|none`. Default
models are `claude-haiku-5-5` (Anthropic) and `gpt-5.4-mini` (OpenAI),
overridable via `ANTHROPIC_MODEL` / `OPENAI_MODEL`.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | auto-detect | `anthropic`, `openai`, or `none` |
| `ANTHROPIC_API_KEY` | — | Anthropic API key for the Claude provider |
| `ANTHROPIC_MODEL` | `claude-haiku-5-5` | Override the Claude model id |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `OPENAI_MODEL` | `gpt-5.4-mini` | Override the OpenAI model id |
| `PORT` | `5000` | Port for the Flask dev server / gunicorn |
| `FLASK_DEBUG` | `1` | Set to `0` to disable Werkzeug debug mode |

A ready-to-edit template lives at `.env.example`.

## Docker

```bash
# Build the image (multi-stage, runs as non-root, gunicorn 2 workers)
make docker-build

# Run with your local .env mounted
make docker-run

# ...or directly
docker build -t learning-tutor:dev .
docker run --rm -p 5000:5000 --env-file .env learning-tutor:dev
```

The image is based on `python:3.12-slim`, installs runtime deps from
`requirements.txt`, drops to a non-root `app` user, and serves the Flask app
via gunicorn.

## Architecture

```
langchain-learning-tutor/
├── app/
│   ├── agents/
│   │   └── tutor_agent.py        # Main tutoring agent (LLM or fallback)
│   ├── curriculum/
│   │   └── subjects.py           # Subject content and structure
│   ├── tools/
│   │   └── tutoring_tools.py     # LangChain tools
│   └── api.py                    # Flask API endpoints
├── tests/
│   └── test_smoke.py             # Smoke tests (no API keys required)
├── docs/                         # Static GitHub Pages demo
├── Dockerfile                    # Production-ready image (gunicorn)
├── Makefile                      # install / dev / test / lint / docker
├── pyproject.toml                # PEP 621 metadata + ruff/pytest/mypy config
└── requirements.txt              # Pinned runtime dependencies
```

## LangChain Components

### Tutoring Tools
```python
from app.tools.tutoring_tools import get_tutoring_tools

tools = get_tutoring_tools()
# ListSubjectsTool       - List available subjects
# GetConceptTool         - Get concept details
# ExplainConceptTool     - Detailed explanations
# GetPracticeProblemsTool- Practice problems
# CheckAnswerTool        - Check user answers
# GenerateQuizTool       - Generate quizzes
# GetHintTool            - Get hints
# GetLearningPathTool    - Personalized learning path
# UpdateProgressTool     - Track learner progress
```

### Agent Usage
```python
from app.agents.tutor_agent import create_tutor_agent

tutor = create_tutor_agent()       # picks LLM if a key is present
print(tutor.llm_enabled)           # True / False

response = tutor.chat("Learn algebra")
response = tutor.chat("explain")
response = tutor.chat("practice")
response = tutor.chat("2x - 3")    # submit an answer
response = tutor.chat("hint")
```

### Curriculum Structure
```python
from app.curriculum.subjects import get_subject, get_concept

algebra = get_subject("algebra")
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

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Index (renders `templates/index.html` if present, else JSON) |
| `/api/health` | GET | Health probe (includes `llm_enabled`) |
| `/api/chat` | POST | Chat with the tutor |
| `/api/subjects` | GET | List all subjects |
| `/api/subjects/<id>` | GET | Get subject details |
| `/api/concepts/<subject>/<concept>` | GET | Get concept details |
| `/api/practice` | POST | Get practice problems for a concept |
| `/api/check-answer` | POST | Validate a learner's answer |
| `/api/session/reset` | POST | Reset an agent session |

## Tech Stack

- **LangChain 1.x** (`langchain`, `langchain-core`, `langgraph`)
- **Provider SDKs**: `langchain-anthropic`, `langchain-openai`
- **Flask 3.1** + `flask-cors`
- **Pydantic v2** for tool input schemas
- **Python 3.12** (PEP 585 / PEP 604 typing throughout)
- **Tooling**: `ruff`, `pytest`, `mypy`, `gunicorn`, Docker

## Contributing

Contributions are welcome! Please run `make lint` and `make test` before
opening a PR.

## License

MIT License - feel free to use this project for learning and development.

---

## 한국어

LangChain 1.x 기반의 학습 튜터입니다. 알지브라(대수)와 파이썬 커리큘럼을
탐색하고, 개념 설명/연습 문제/힌트/퀴즈/진도 관리까지 지원합니다.
API 키가 있으면 Anthropic Claude / OpenAI GPT 중 자동 선택해 LLM + 툴콜링으로
응답합니다. 키가 없으면 내장된 키워드 라우터로 폴백되어 외부 호출 없이도 동작합니다.

### 빠른 시작

```bash
git clone https://github.com/MUSE-CODE-SPACE/langchain-learning-tutor.git
cd langchain-learning-tutor

python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env   # 필요 시 API 키 입력
python -m app.api
```

`uv` 사용자는 `uv venv --python 3.12 && uv pip install -e ".[dev]"`도 OK.
간단히 쓰려면 `make install && make dev`.

### LLM 모드

| 조건 | 동작 |
|------|------|
| `ANTHROPIC_API_KEY`만 있음 | Claude (`claude-haiku-5-5`) + 툴콜링 |
| `OPENAI_API_KEY`만 있음 | OpenAI (`gpt-5.4-mini`) + 툴콜링 |
| 둘 다 있음 | Anthropic 우선 |
| 둘 다 없음 | 키워드 라우터로 폴백 (외부 호출 없음) |

`LLM_PROVIDER=anthropic|openai|none`으로 강제 지정 가능.

### 테스트 & 린트

```bash
make test    # pytest 스모크 테스트
make lint    # ruff check
make format  # ruff format + auto-fix
```

테스트는 `LLM_PROVIDER=none`으로 실행되어 API 키 없이도 통과합니다.
