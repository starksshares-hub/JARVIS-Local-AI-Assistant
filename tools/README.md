# Tools

This folder contains early tool modules for Baby JARVIS.

## Current Tools

- `live_info.py` handles simple live queries such as time/date, weather, and news.
- `pc_control.py` handles a restricted set of local command routes.

## Tool Safety

Tools should stay local-first and safe by default. Any tool that can change files, run commands, access private data, or contact the network should have clear limits and user confirmation where needed.

## Planned Tool Areas

- File reading and summarization
- Web search
- Local automation
- Project inspection
- Document memory
- Voice input/output
