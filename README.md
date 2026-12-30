# Autonomous Research Agent

An incremental, multi-step research agent built with Python, LangGraph, LangChain, Tavily, and local or hosted language models.

It plans search queries, gathers and deduplicates web evidence, synthesizes a structured Markdown report, adds source references, and can run as either a linear workflow or a persistent LangGraph workflow.

## Features

- Generates focused search plans from a research topic and objective
- Searches the web through Tavily
- Deduplicates sources by canonical URL
- Produces cited Markdown reports with an executive summary and limitations
- Supports Ollama or OpenAI chat models
- Supports quick, standard, and deep research depth levels
- Provides optional JSON output
- Saves LangGraph state in SQLite and supports thread inspection
- Adds source-diversity and citation-verification checks

## Requirements

- Python 3.11 or newer
- A Tavily API key
- One model provider:
  - Ollama running locally, or
  - An OpenAI API key

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e "."
```

For development and test dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Configuration

Copy the example environment file and add the required credentials:

```bash
cp .env.example .env
```

The available settings are:

| Variable | Default | Description |
| --- | --- | --- |
| `RESEARCH_MODEL_PROVIDER` | `ollama` | Model provider: `ollama` or `openai` |
| `RESEARCH_MODEL_NAME` | `qwen3:8b` | Ollama model name or OpenAI model name |
| `RESEARCH_MODEL_TEMPERATURE` | `0.1` | Sampling temperature |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OPENAI_API_KEY` | - | Required when using the OpenAI provider |
| `TAVILY_API_KEY` | - | Required Tavily search API key |
| `RESEARCH_MAX_RESULTS_PER_QUERY` | `5` | Maximum results per search query |
| `RESEARCH_MAX_QUERIES` | `4` | Maximum number of planned queries |
| `RESEARCH_REQUEST_TIMEOUT_SECONDS` | `30` | Request timeout for OpenAI calls |

### Ollama setup

Install Ollama, start its service, and pull the default model:

```bash
ollama pull qwen3:8b
ollama serve
```

Then set the provider and model in `.env`:

```dotenv
RESEARCH_MODEL_PROVIDER=ollama
RESEARCH_MODEL_NAME=qwen3:8b
OLLAMA_BASE_URL=http://localhost:11434
TAVILY_API_KEY=your-tavily-key
```

### OpenAI setup

```dotenv
RESEARCH_MODEL_PROVIDER=openai
RESEARCH_MODEL_NAME=gpt-4o-mini
OPENAI_API_KEY=your-openai-key
TAVILY_API_KEY=your-tavily-key
```

## Usage

The installed CLI is available as `research-agent`.

```bash
research-agent research "The impact of solid-state batteries on grid storage" \
  --objective "Compare technical readiness, costs, and deployment barriers" \
  --depth deep \
  --output solid-state-battery-report.md \
  --json-output solid-state-battery-report.json
```

The CLI supports:

- `--objective` / `-o`: a specific research objective
- `--depth`: `quick`, `standard`, or `deep`
- `--output`: Markdown report path; defaults to `research-report.md`
- `--json-output`: optional JSON report path

Without an output path, the report is saved to `research-report.md`.

## LangGraph workflow

For a stateful graph workflow with a SQLite checkpoint:

```bash
python -m research_agent.graph_cli research \
  "The impact of solid-state batteries on grid storage" \
  --objective "Compare technical readiness, costs, and deployment barriers" \
  --max-iterations 3 \
  --max-search-queries 12 \
  --output graph-report.md \
  --json-output graph-report.json
```

The workflow returns a thread ID, which can be inspected with:

```bash
python -m research_agent.graph_cli inspect <thread-id>
```

Checkpoints are stored in `research_checkpoints.sqlite` by default.

A graph run writes an `-unverified` output name and exits with a non-zero status if citation verification fails.

## Testing

```bash
pytest
```

To run linting and type checks:

```bash
ruff check .
mypy src
```

## Project structure

```text
src/research_agent/
├── cli.py                 # Linear workflow CLI
├── graph_cli.py           # LangGraph workflow CLI
├── config.py              # Environment-backed settings
├── llm.py                 # Ollama and OpenAI model setup
├── models.py              # Pydantic request and report models
├── search.py              # Tavily search provider
├── service.py             # Planning, retrieval, and synthesis workflow
└── graph/                 # LangGraph builder, nodes, routing, and state
```

## How it works

1. Creates a structured research plan and search queries.
2. Runs searches through Tavily and deduplicates the results.
3. Checks source-domain diversity.
4. Sends the evidence to the configured language model for synthesis.
5. Adds inline citation IDs and a references section.
6. Optionally persists and inspects the workflow through LangGraph checkpoints.
