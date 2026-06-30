import json
import socket
import urllib.error
import urllib.request


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:3b"
REQUEST_TIMEOUT = 180


class OllamaNotRunning(Exception):
    pass


class OllamaTimeout(Exception):
    pass


def stream_ollama(question, profile, lessons=None, context=None, model=MODEL):
    lesson_text = ""
    if lessons:
        lines = [f"- {item['topic']}: {item['lesson']}" for item in lessons]
        lesson_text = "\n\nRelated lessons:\n" + "\n".join(lines)
    context_text = ""
    if context:
        lines = [
            f"User: {turn['user']}\nAssistant: {turn['assistant']}"
            for turn in context[-6:]
        ]
        context_text = "\n\nRecent conversation:\n" + "\n".join(lines)
    prompt = f"{profile.strip()}{lesson_text}{context_text}\n\nCurrent user message: {question}".strip()
    data = json.dumps({"model": model or MODEL, "prompt": prompt, "stream": True}).encode()
    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            for line in response:
                chunk = json.loads(line.decode())
                if chunk.get("response"):
                    yield chunk["response"]
                if chunk.get("done"):
                    break
    except (TimeoutError, socket.timeout) as error:
        raise OllamaTimeout from error
    except urllib.error.URLError as error:
        if isinstance(error.reason, (TimeoutError, socket.timeout)):
            raise OllamaTimeout from error
        raise OllamaNotRunning from error
    except ConnectionError as error:
        raise OllamaNotRunning from error
