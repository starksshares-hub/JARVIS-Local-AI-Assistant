import json
import os
import re
import shlex
import shutil
import subprocess
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path


LOG_PATH = Path("memory/commands_log.jsonl")
FUZZY_CUTOFF = 0.76

SAFE_COMMANDS = {
    "dir",
    "ls",
    "pwd",
    "whoami",
    "cd",
    "git status",
    "git log --oneline -5",
    "git branch",
    "git diff",
    "git diff --stat",
    "git remote -v",
    "python --version",
    "pip --version",
    "python main.py",
    "python -m pytest",
    "python -m unittest",
    "node --version",
    "npm --version",
    "npm run dev",
    "npm run build",
    "npm test",
    "ollama list",
    "ollama ps",
    "ollama --version",
}

MEDIUM_COMMANDS = {
    "git add .",
    "git pull",
    "git push",
    "pip install -r requirements.txt",
    "npm install",
    "pnpm install",
    "pnpm run dev",
    "pnpm run build",
}

DANGEROUS_WORDS = {
    "del",
    "delete",
    "remove",
    "destroy",
    "kill",
    "erase",
    "rmdir",
    "rd",
    "rm",
    "format",
    "shutdown",
    "restart",
    "taskkill",
    "reg",
    "diskpart",
    "curl",
    "wget",
    "sudo",
    "chmod",
    "chown",
}

NATURAL_ALIASES = {
    "git status": [
        "check git status",
        "chek git status",
        "git stat",
        "git ka status dikhao",
        "git status bata",
        "repo status",
        "repo status dikhao",
        "repository status",
        "kya git status hai",
    ],
    "git log --oneline -5": ["show git history", "last commits dikhao", "show last commits"],
    "git branch": ["show branches", "git branches", "branch list"],
    "git diff": ["git diff bata", "kya changes hue", "show changes"],
    "git diff --stat": ["git diff stat", "changes summary", "change summary dikhao"],
    "git remote -v": ["show git remote", "git remote bata", "repo remote"],
    "git add .": ["stage all files", "add everything to git", "git add all"],
    "git pull": ["pull latest code", "git pull karo", "latest code lao"],
    "git push": ["push code", "code push kar", "git push karo"],
    "python --version": ["check python version", "python version", "python version bata"],
    "pip --version": ["check pip version", "pip version", "pip version bata"],
    "python main.py": ["run jarvis", "start the python app", "run python app"],
    "python -m pytest": ["run tests", "run pytest", "pytest chalao"],
    "python -m unittest": ["run unittest", "run unit tests"],
    "node --version": ["check node version", "node version", "node version bata"],
    "npm --version": ["check npm version", "npm version", "npm version bata"],
    "npm run dev": ["start dev server", "npm dev", "run dev server"],
    "npm run build": ["build project", "npm build", "project build karo"],
    "npm test": ["run npm test", "npm test chalao"],
    "npm install": ["install npm packages", "npm install karo"],
    "pnpm install": ["pnpm install karo"],
    "pnpm run dev": ["pnpm dev", "start pnpm dev server"],
    "pnpm run build": ["pnpm build"],
    "ollama list": [
        "show local ai models",
        "what models do i have",
        "ollama models dikhao",
        "ai models list",
        "local models bata",
        "models dikhao",
    ],
    "ollama ps": ["ollama running models", "show running models"],
    "ollama --version": ["ollama version", "check ollama version"],
    "dir": ["show my files", "list files", "project files dikhao", "folder me kya hai", "files bata"],
    "pwd": ["current folder", "where am i", "project path bata"],
}


def interpret_natural_command(user_text):
    text = _clean(user_text)
    if _is_dangerous(text):
        return command_info(user_text)

    command = _dynamic_command(user_text, text)
    if command:
        return command_info(command)

    best_command = ""
    best_score = 0
    for command, aliases in NATURAL_ALIASES.items():
        for alias in aliases:
            score = SequenceMatcher(None, text, alias).ratio()
            if score > best_score:
                best_command = command
                best_score = score

    if best_score >= FUZZY_CUTOFF:
        return command_info(best_command)
    return None


def command_info(command):
    command = _normalize(command)
    if _is_dangerous(command):
        return {"command": command, "risk_level": "blocked", "allowed": False}
    if command in SAFE_COMMANDS or _is_safe_template(command):
        return {"command": command, "risk_level": "safe", "allowed": True}
    if command in MEDIUM_COMMANDS or _is_medium_template(command):
        return {"command": command, "risk_level": "medium", "allowed": True}
    return {"command": command, "risk_level": "blocked", "allowed": False}


def run_pc_command(command, user_text=None):
    info = command_info(command)
    if not info["allowed"]:
        message = "Blocked for safety."
        log_command(user_text or command, info["command"], info["risk_level"], False, message)
        return False, message

    try:
        output = _run_known_command(info["command"])
    except Exception as error:
        output = str(error)

    log_command(user_text or command, info["command"], info["risk_level"], True, output)
    return True, output


def log_command(user_text, interpreted_command, risk_level, allowed, output_or_error):
    LOG_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "user_text": user_text,
        "interpreted_command": interpreted_command,
        "risk_level": risk_level,
        "allowed": allowed,
        "output_or_error": output_or_error,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    with LOG_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _dynamic_command(user_text, text):
    if text.startswith("commit with message "):
        return f'git commit -m "{user_text[len("commit with message "):].strip()}"'
    if text.startswith("commit bana message "):
        return f'git commit -m "{user_text[len("commit bana message "):].strip()}"'
    if text.startswith("commit message "):
        return f'git commit -m "{user_text[len("commit message "):].strip()}"'

    if text.startswith("switch to ") and text.endswith(" branch"):
        branch = user_text[len("switch to ") : -len(" branch")].strip()
        return f"git switch {branch}"
    if text.startswith("checkout ") and text.endswith(" branch"):
        branch = user_text[len("checkout ") : -len(" branch")].strip()
        return f"git checkout {branch}"

    if text.startswith("add ") and text.endswith(" to git"):
        path = user_text[len("add ") : -len(" to git")].strip()
        if _clean(path) in {"all", "all files", "everything"}:
            return "git add ."
        return f"git add {path}"
    if text.startswith("stage "):
        path = user_text[len("stage ") :].strip()
        if path not in {"all files", "everything"}:
            return f"git add {path}"

    if text == "install requirements":
        return "pip install -r requirements.txt"
    if text.startswith("install ") and text.endswith(" package"):
        package = user_text[len("install ") : -len(" package")].strip()
        return f"pip install {package}"
    if text.startswith("pip install "):
        return user_text.strip()

    if text.startswith("add ") and text.endswith(" package"):
        package = user_text[len("add ") : -len(" package")].strip()
        return f"npm install {package}"
    if text.startswith("npm install "):
        return user_text.strip()
    if text.startswith("pnpm add "):
        return user_text.strip()

    if text in {"pull latest code", "git pull karo", "latest code lao"}:
        return "git pull"
    if text.startswith("pull ") or text.startswith("install "):
        model = _model_name(user_text, text)
        if model:
            return f"ollama pull {model}"

    for prefix in ["read file ", "read ", "open file "]:
        if text.startswith(prefix):
            return f"type {user_text[len(prefix):].strip()}"
    if text == "open profile memory":
        return "type memory/profile.md"

    for prefix in ["make folder ", "create folder ", "mkdir "]:
        if text.startswith(prefix):
            return f"mkdir {user_text[len(prefix):].strip()}"
    if text.startswith("copy "):
        return user_text.strip()
    if text.startswith("move "):
        return user_text.strip()

    return ""


def _model_name(user_text, text):
    if "qwen" in text and "coder" in text:
        return "qwen2.5-coder:3b"
    match = re.search(r"(llama[0-9.]+)\s+([0-9]+b)", text)
    if match:
        return f"{match.group(1)}:{match.group(2)}"
    if text.startswith("pull "):
        return user_text[len("pull ") :].strip().replace(" ", ":")
    return ""


def _run_known_command(command):
    tokens = shlex.split(command)
    if command in {"dir", "ls"} and os.name == "nt":
        return _run_subprocess(["cmd", "/c", "dir"])
    if command in {"pwd", "cd"}:
        return str(Path.cwd())
    if tokens[0] == "type":
        return _read_text_file(tokens[1])
    if tokens[0] == "mkdir":
        path = _project_path(tokens[1])
        path.mkdir(parents=True, exist_ok=True)
        return f"Created {path.relative_to(Path.cwd()).as_posix()}"
    if tokens[0] == "copy":
        source = _project_path(tokens[1])
        destination = _project_path(tokens[2])
        shutil.copy2(source, destination)
        return f"Copied {source.name} to {destination.relative_to(Path.cwd()).as_posix()}"
    if tokens[0] == "move":
        source = _project_path(tokens[1])
        destination = _project_path(tokens[2])
        shutil.move(str(source), str(destination))
        return f"Moved {source.name} to {destination.relative_to(Path.cwd()).as_posix()}"
    return _run_subprocess(tokens)


def _run_subprocess(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    return (result.stdout + result.stderr).strip() or "(no output)"


def _is_safe_template(command):
    tokens = _tokens(command)
    if len(tokens) == 2 and tokens[0] in {"type", "mkdir"}:
        return _project_path_or_none(tokens[1]) is not None
    return False


def _is_medium_template(command):
    tokens = _tokens(command)
    if tokens[:2] == ["git", "add"] and len(tokens) == 3:
        return tokens[2] == "." or _project_path_or_none(tokens[2]) is not None
    if tokens[:3] == ["git", "commit", "-m"] and len(tokens) == 4 and tokens[3].strip():
        return True
    if tokens[:2] in (["git", "checkout"], ["git", "switch"]) and len(tokens) == 3:
        return _safe_name(tokens[2])
    if tokens[:2] == ["pip", "install"] and len(tokens) == 3:
        return _safe_name(tokens[2])
    if tokens[:2] == ["npm", "install"] and len(tokens) in {2, 3}:
        return len(tokens) == 2 or _safe_name(tokens[2])
    if tokens[:2] == ["pnpm", "add"] and len(tokens) == 3:
        return _safe_name(tokens[2])
    if tokens[:2] == ["ollama", "pull"] and len(tokens) == 3:
        return _safe_name(tokens[2])
    if tokens and tokens[0] in {"copy", "move"} and len(tokens) == 3:
        return _project_path_or_none(tokens[1]) is not None and _project_path_or_none(tokens[2]) is not None
    return False


def _is_dangerous(command):
    if "powershell -enc" in command.lower():
        return True
    return bool(set(_tokens(command)) & DANGEROUS_WORDS)


def _project_path(path_text):
    path = _project_path_or_none(path_text)
    if path is None:
        raise ValueError("Path is outside the current project.")
    return path


def _project_path_or_none(path_text):
    if not path_text:
        return None
    root = Path.cwd().resolve()
    path = Path(path_text)
    path = path.resolve() if path.is_absolute() else (root / path).resolve()
    return path if path.is_relative_to(root) else None


def _read_text_file(path_text):
    path = _project_path(path_text)
    if not path.is_file():
        return "File not found."
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "I can only read text files."


def _safe_name(value):
    return bool(re.fullmatch(r"[a-zA-Z0-9._:/@-]+", value or ""))


def _tokens(command):
    try:
        return shlex.split(command.lower())
    except ValueError:
        return []


def _normalize(command):
    return " ".join(command.strip().split())


def _clean(text):
    return " ".join(text.lower().split())


def _self_check():
    assert interpret_natural_command("git stat")["command"] == "git status"
    assert interpret_natural_command("stage all files")["risk_level"] == "medium"
    assert command_info("rm main.py")["allowed"] is False
    print("pc_control self-check ok")


if __name__ == "__main__":
    _self_check()
