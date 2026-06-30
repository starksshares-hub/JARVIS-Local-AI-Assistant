import json
import urllib.error
import urllib.request


OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
CODING_MODEL = "qwen2.5-coder:3b"
CHAT_MODEL = "llama3.2:3b"


def choose_model(text):
    if is_coding_question(text):
        return CODING_MODEL, ""

    models = installed_models()
    if models is None:
        return CODING_MODEL, ""
    if CHAT_MODEL not in models:
        return CODING_MODEL, "Chat model not found. Run: ollama pull llama3.2:3b"
    return CHAT_MODEL, ""


def model_status():
    chat_model, warning = choose_model("hello")
    return {
        "chat_model": chat_model,
        "coding_model": CODING_MODEL,
        "warning": warning,
    }


def is_coding_question(text):
    text = " ".join(text.lower().split())
    return any(
        word in text
        for word in [
            "code",
            "python",
            "javascript",
            "html",
            "css",
            "function",
            "class",
            "bug",
            "debug",
            "error",
            "traceback",
            "exception",
            "syntaxerror",
            "modulenotfounderror",
            "npm",
            "git",
            "ollama",
            "gradle",
            "vite",
            "react",
        ]
    )


def installed_models():
    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=1) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None
    return {item.get("name", "") for item in data.get("models", [])}
