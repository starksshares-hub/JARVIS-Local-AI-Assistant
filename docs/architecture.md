# Architecture

Baby JARVIS is a local-first terminal assistant built around a small Python core and a local Ollama runtime.

## Current Runtime Flow

1. `main.py` starts the terminal loop.
2. Memory files are prepared through `ensure_memory_files()`.
3. User input is routed through built-in commands, mood detection, natural command parsing, live info checks, debug checks, and memory lookup.
4. Normal AI prompts are sent to Ollama through `brain/ollama_client.py`.
5. Ollama streams tokens back to the terminal.
6. Completed answers are saved to `memory/questions.jsonl`.

## Core Modules

### `main.py`

Coordinates the application. It owns the terminal loop, command routing, context window, model selection, and response streaming.

### `brain/ollama_client.py`

Wraps the Ollama `/api/generate` endpoint and yields streamed response chunks. It also converts connection and timeout failures into app-level exceptions.

### `memory/memory_manager.py`

Manages profile facts, chat logs, lesson entries, and emotion state. Memory is file-based and local.

### `model_router.py`

Chooses the active model. Coding/debug-style requests use `qwen2.5-coder:3b`. General chat can use `llama3.2:3b` when it is installed, otherwise the app falls back to `qwen2.5-coder:3b`.

### Personality Modules

`emotion_detector.py`, `personality_engine.py`, `response_styler.py`, and `smalltalk_pack.py` provide the early personality and mood layer.

### `tools/`

Contains early local tools. Current tools are intentionally limited and should remain safe by default.

## Memory Design

The project currently uses simple local files:

- `memory/profile.md` for prompt context and user facts
- `memory/questions.jsonl` for saved Q/A history
- `memory/lessons.jsonl` for saved lesson entries
- `memory/emotion_state.json` for mood state

This is intentionally simple for the early stage. Future versions can add indexing, embeddings, summarization, and retrieval without changing the local-first principle.

## Tool Design

Tools should be explicit, narrow, and safe. Current command execution is restricted to a small catalog. Destructive or broad automation should require stronger confirmation and clear guardrails before it is added.

## Configuration

`config/settings.example.json` documents the expected shape of future runtime configuration. The current app still uses constants in Python modules.

## Design Principles

- Local-first by default
- Free local AI runtime through Ollama
- Small, readable Python modules
- Memory stored in transparent local files
- Planned features documented separately from completed features
- Safe tools before powerful tools
