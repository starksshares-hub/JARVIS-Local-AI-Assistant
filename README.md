# Baby JARVIS Local AI

Baby JARVIS is a local-first personal AI assistant built with Python and Ollama. It focuses on private local AI, streaming conversation, memory, personality, and future tool use. The project is an early foundation for a Jarvis-style assistant that can learn from the user, remember useful context, and become more capable over time.

## Project Vision

Baby JARVIS is intended to become a personal AI system, not a basic chatbot. The long-term goal is an assistant with useful memory, personality, emotional tone, local reasoning, safe tools, and learning behavior while keeping the main AI runtime private and free through local models.

## Problem Statement

Most AI assistants depend on cloud services, paid APIs, or stateless chat sessions. Baby JARVIS explores a local-first alternative: a personal assistant that can run on a user's machine, remember helpful context, stream answers in the terminal, and gradually gain tools without giving up control of local data.

## Current Features

- Local AI chat using Ollama
- Streaming responses
- Default model support for `qwen2.5-coder:3b`
- Memory folder structure
- Q/A logging in `memory/questions.jsonl`
- Profile/context loading from `memory/profile.md`
- Local-first design
- Early modular direction
- Basic mood and personality routing
- Basic safe command routing for selected local commands
- Read-only debug helper for common development errors
- Basic live info routes for time/date, weather, and news
- Self-test command for core routing checks

## Planned Features

- Better long-term memory
- Lesson memory
- Personality and emotional tone system
- Tool calling
- File reading
- Voice input/output
- Web search module
- Local automation tools
- RAG/document memory
- Multi-model support
- Configurable assistant behavior
- Better CLI or web interface

## Architecture Overview

Baby JARVIS currently runs as a Python terminal application. `main.py` handles the main loop, routes commands, loads memory context, chooses a model, and streams responses from Ollama.

The current architecture is intentionally simple:

- `main.py` coordinates chat, commands, memory, mood, and tool routes.
- `brain/ollama_client.py` sends streaming generation requests to Ollama.
- `memory/memory_manager.py` manages profile facts, Q/A logs, lesson entries, and emotion state.
- `model_router.py` selects between the coding model and an optional chat model.
- `personality_engine.py`, `emotion_detector.py`, and `response_styler.py` shape tone and mood.
- `tools/` contains early local tools such as safe PC commands and live information helpers.

See [docs/architecture.md](docs/architecture.md) for more detail.

## Folder Structure

```text
baby-jarvis-local-ai/
|
|-- main.py
|-- README.md
|-- requirements.txt
|-- .gitignore
|
|-- brain/
|   `-- ollama_client.py
|
|-- memory/
|   |-- profile.md
|   |-- questions.jsonl
|   |-- lessons.md
|   |-- lessons.jsonl
|   |-- emotion_state.json
|   `-- memory_manager.py
|
|-- docs/
|   |-- architecture.md
|   `-- roadmap.md
|
|-- config/
|   `-- settings.example.json
|
|-- tools/
|   |-- README.md
|   |-- live_info.py
|   `-- pc_control.py
|
`-- tests/
    `-- README.md
```

Some runtime memory files are generated locally and should not be committed with personal data.

## How It Works

1. The user starts the assistant with `python main.py`.
2. Baby JARVIS loads profile context from `memory/profile.md`.
3. The input is checked for built-in commands, natural command routes, debug requests, live information requests, profile facts, and lesson matches.
4. Normal AI responses are sent to Ollama and streamed back into the terminal.
5. Completed Q/A pairs are appended to `memory/questions.jsonl`.
6. Recent conversation context is kept in memory for the active session.

## Setup

### 1. Install Python

Use Python 3.10 or newer.

```powershell
python --version
```

### 2. Install Ollama

Install Ollama from the official Ollama website, then make sure it is running locally.

```powershell
ollama --version
```

### 3. Pull the required model

Baby JARVIS defaults to `qwen2.5-coder:3b`.

```powershell
ollama pull qwen2.5-coder:3b
```

Optional chat model:

```powershell
ollama pull llama3.2:3b
```

If `llama3.2:3b` is not installed, the app falls back to `qwen2.5-coder:3b`.

### 4. Install Python requirements

The current project uses only the Python standard library.

```powershell
pip install -r requirements.txt
```

## How To Run

```powershell
python main.py
```

Stop the assistant with:

```text
exit
quit
```

Useful commands:

```text
/help
/selftest
/vibe
/status
/mood
/remember Name: Example
/remember Location: Delhi
/learn C scanf: use & before normal variables
/lessons
/forget C scanf
/debug ModuleNotFoundError: No module named flask
/lastdebug
/run git status
/files
/read main.py
```

## Ollama Model Requirement

Ollama must be available at:

```text
http://localhost:11434
```

Required model:

```text
qwen2.5-coder:3b
```

Optional model:

```text
llama3.2:3b
```

## Memory System

Baby JARVIS has an early local memory system:

- `memory/profile.md` stores profile and context facts used in prompts.
- `memory/questions.jsonl` stores local Q/A history.
- `memory/lessons.jsonl` stores lessons saved with `/learn`.
- `memory/lessons.md` is a human-readable placeholder for planned lesson notes.
- `memory/emotion_state.json` stores the current mood state.

Memory is local-first. Runtime memory logs can contain personal information, so they are ignored by `.gitignore`.

## Roadmap

- Improve long-term memory quality and retrieval
- Expand lesson memory beyond simple JSONL lookup
- Add richer personality and emotional tone control
- Add safe tool calling
- Add document and file memory
- Add voice input and voice output
- Add a better CLI or web interface
- Add local automation modules
- Add RAG over personal documents
- Add configurable model and assistant settings

See [docs/roadmap.md](docs/roadmap.md) for the staged roadmap.

## Future Modules

- `voice/` for speech input and output
- `rag/` for document indexing and retrieval
- `automation/` for safe local workflows
- `ui/` for a richer CLI or web interface
- `config/` for user-editable runtime settings
- `tests/` for automated checks as the project grows

## Screenshots

Screenshots will be added after the interface stabilizes.

```text
docs/screenshots/
```

## Demo

A short demo video or terminal recording will be added later.

```text
Coming soon.
```

## Tech Stack

- Python
- Ollama
- Local LLMs
- JSONL memory logs
- Markdown documentation
- Standard library networking and file handling

## License

No license has been selected yet. Add a license file before publishing or accepting external contributions.
