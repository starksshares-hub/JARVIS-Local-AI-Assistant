from pathlib import Path

from brain.ollama_client import OllamaNotRunning, OllamaTimeout, stream_ollama
from emotion_detector import detect_user_mood
from memory.memory_manager import (
    asks_name,
    ensure_memory_files,
    find_name_fact,
    find_lessons,
    forget_lessons,
    get_fact,
    load_emotion_state,
    load_lessons,
    load_profile,
    remember_fact,
    save_chat,
    save_lesson,
    set_last_response_mood,
    set_emotion_mood,
    update_user_mood,
)
from model_router import choose_model, model_status
from personality_engine import choose_response_mood
from response_styler import style_instruction, tool_note
from smalltalk_pack import small_talk_reply
from tools.live_info import answer_live_question, is_live_query
from tools.pc_control import command_info, interpret_natural_command, log_command, run_pc_command


DEBUG_MARKERS = [
    "error",
    "not working",
    "broke",
    "failed",
    "traceback",
    "exception",
    "npm err",
    "modulenotfounderror",
    "syntaxerror",
    "git error",
    "ollama error",
    "build failed",
    "gradle failed",
    "vite error",
    "not recognized",
    "issue",
    "crash",
    "again",
]


def print_pc_command(command, interpreted=False, user_text=None, response_mood="focus"):
    info = command_info(command)
    if interpreted or info["risk_level"] == "medium":
        print(f"Interpreted as: {info['command']}")
    if info["risk_level"] == "medium":
        answer = input("Run this? (y/n): ").strip().lower()
        if answer != "y":
            log_command(user_text or command, info["command"], "medium", False, "Cancelled.")
            print("Cancelled.\n")
            return

    allowed, output = run_pc_command(info["command"], user_text or command)
    if allowed:
        print(output)
        print(f"JARVIS: {tool_note(response_mood)}\n")
    else:
        print("Blocked for safety.\n")


def show_status(interpreted=False):
    if interpreted:
        print("Interpreted as: /status")
    print("JARVIS: running.\n")


def show_files(interpreted=False):
    if interpreted:
        print("Interpreted as: /files")
    for path in sorted(Path(".").rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            print(path.as_posix())
    print()


def read_file(path_text, interpreted=False):
    if interpreted:
        print(f"Interpreted as: /read {path_text}")
    root = Path.cwd()
    path = (root / path_text).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        print("JARVIS: File not found.\n")
        return
    try:
        print(path.read_text(encoding="utf-8"))
        print()
    except UnicodeDecodeError:
        print("JARVIS: I can only read text files.\n")


def route_natural_command(question, response_mood="focus"):
    text = _clean_text(question)

    name = _name_to_remember(question)
    if name:
        print(f"Interpreted as: /remember Name: {name}")
        remember_fact("Name", name)
        print("JARVIS: remembered.\n")
        return True

    lesson = _lesson_to_learn(question)
    if lesson:
        print(f"Interpreted as: /learn {lesson[0]}: {lesson[1]}")
        save_lesson(lesson[0], lesson[1])
        print("JARVIS: learned.\n")
        return True

    if text in {"status", "project status", "jarvis status", "app status"}:
        show_status(interpreted=True)
        return True

    if text in {"show my lessons", "show lessons", "lessons dikhao", "lesson list"}:
        show_lessons(interpreted=True)
        return True

    info = interpret_natural_command(question)
    if info:
        print_pc_command(info["command"], interpreted=True, user_text=question, response_mood=response_mood)
        return True

    return False


def remember_turn(context, user_text, answer):
    context.append({"user": user_text, "assistant": answer})
    del context[:-6]


def mood_prompt(response_mood=None):
    state = load_emotion_state()
    return style_instruction(response_mood or state["mood"], state["last_user_mood"])


def is_debug_request(text):
    text = _clean_text(text)
    return any(marker in text for marker in DEBUG_MARKERS)


def debug_doctor(user_text, context, response_mood="debug"):
    tool = _debug_tool(user_text)
    lessons = find_lessons(user_text)
    lines = [
        "Debug Doctor:",
        f"Likely area: {tool}",
        f"Problem: {_debug_summary(user_text, tool)}",
    ]
    if response_mood == "debug":
        lines.insert(1, "Okay, something broke. Good, now we have a target.")

    if context:
        lines.append(f"Recent context: {_brief(context[-1]['user'])}")

    if lessons:
        lines.append("Relevant lesson:")
        for lesson in lessons[:2]:
            lines.append(f"- {lesson['topic']}: {lesson['lesson']}")

    lines.append("Inspect:")
    for item in _debug_files(tool):
        lines.append(f"- {item}")

    lines.append("Try this:")
    for command in _debug_commands(tool):
        lines.append(f"- {command}")

    risky = _debug_risky_commands(tool)
    if risky:
        lines.append("Risky if needed, ask before running:")
        for command in risky:
            lines.append(f"- {command}")

    lines.append("No files changed.")
    return "\n".join(lines)


def _debug_tool(text):
    text = _clean_text(text)
    if any(word in text for word in ["modulenotfounderror", "syntaxerror", "traceback", ".py", "python"]):
        return "Python"
    if any(word in text for word in ["vite", "react"]):
        return "Vite/React"
    if any(word in text for word in ["npm err", "npm ", "node", "package.json"]):
        return "Node/NPM"
    if "git" in text:
        return "Git"
    if "ollama" in text:
        return "Ollama"
    if "gradle" in text:
        return "Gradle"
    if any(word in text for word in ["cmd", "powershell", "windows", "not recognized"]):
        return "Windows CMD"
    return "General"


def _debug_summary(text, tool):
    text = _clean_text(text)
    if "modulenotfounderror" in text:
        return "Python cannot find an imported module."
    if "syntaxerror" in text:
        return "Python found invalid code syntax."
    if "npm err" in text:
        return "NPM failed while running a package command."
    if "vite" in text:
        return "The Vite dev/build tool is failing."
    if "git" in text:
        return "Git is unhappy with the repo state or command."
    if "ollama" in text:
        return "Ollama is not responding or the model command failed."
    if "gradle" in text:
        return "Gradle failed during Android/Java build setup."
    if tool == "General":
        return "Something failed, but the tool is not obvious yet."
    return f"{tool} reported a failure."


def _debug_files(tool):
    files = {
        "Python": ["the file named in the traceback", "requirements.txt"],
        "Node/NPM": ["package.json", "package-lock.json"],
        "Vite/React": ["package.json", "vite.config.js", "src/"],
        "Git": ["the file named in the git output"],
        "Ollama": ["brain/ollama_client.py", "memory/profile.md"],
        "Gradle": ["build.gradle", "settings.gradle", "gradle.properties"],
        "Windows CMD": ["the path or command shown in the error"],
    }
    return files.get(tool, ["the file or command named in the error"])


def _debug_commands(tool):
    commands = {
        "Python": ["python --version", "python -m py_compile main.py"],
        "Node/NPM": ["node --version", "npm --version", "npm run build"],
        "Vite/React": ["node --version", "npm --version", "npm run build"],
        "Git": ["git status", "git branch", "git remote -v"],
        "Ollama": ["ollama --version", "ollama list", "ollama ps"],
        "Gradle": ["gradle --version"],
        "Windows CMD": ["pwd", "dir"],
    }
    return commands.get(tool, ["pwd", "dir"])


def _debug_risky_commands(tool):
    commands = {
        "Python": ["pip install <missing-package>"],
        "Node/NPM": ["npm install"],
        "Vite/React": ["npm install"],
        "Git": ["git pull", "git push"],
        "Ollama": ["ollama pull <model>"],
        "Gradle": ["gradle clean"],
    }
    return commands.get(tool, [])


def _name_to_remember(question):
    text = _clean_text(question)
    markers = ["remember my name is ", "remember name is ", "my name is "]
    for marker in markers:
        if marker in text:
            return question[text.index(marker) + len(marker) :].strip().strip(".!?")
    if text.startswith("mera naam ") and text.endswith(" hai"):
        return question[len("mera naam ") : -len(" hai")].strip().strip(".!?")
    return ""


def _lesson_to_learn(question):
    if ":" not in question:
        return None
    first_word = _clean_text(question).split(" ", 1)[0]
    if first_word not in {"learn", "lesson"}:
        return None
    parts = question.split(" ", 1)
    if len(parts) < 2:
        return None
    topic, lesson = parts[1].split(":", 1)
    topic = topic.strip()
    lesson = lesson.strip()
    if not topic or not lesson:
        return None
    return topic, lesson


def _clean_text(text):
    return " ".join(text.lower().split())


def _brief(text, limit=90):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _looks_command_like(text):
    first_word = _clean_text(text).split(" ", 1)[0]
    return first_word in {
        "run",
        "git",
        "npm",
        "pnpm",
        "python",
        "pip",
        "node",
        "ollama",
        "stage",
        "commit",
        "push",
        "pull",
        "switch",
        "checkout",
        "install",
        "build",
    }


def show_lessons(interpreted=False):
    if interpreted:
        print("Interpreted as: /lessons")
    lessons = load_lessons()
    if lessons:
        print("JARVIS: saved lessons:")
        for lesson in lessons:
            print(f"- {lesson['topic']}: {lesson['lesson']}")
        print()
    else:
        print("JARVIS: No lessons saved.\n")


def show_help():
    print(
        "Commands:\n"
        "/help - show this help\n"
        "/selftest - check core routing\n"
        "/vibe - show mood and active models\n"
        "/mood [mode] - show or set mood\n"
        "/debug <error> - diagnose an error without editing\n"
        "/lastdebug - show last debug result\n"
        "/status - show app status\n"
        "/remember key: value - save profile fact\n"
        "/learn topic: lesson - save lesson\n"
        "/lessons - show lessons\n"
        "/forget topic - remove matching lessons\n"
        "/run <safe command> - run allowed PC command\n"
        "/files - list project files\n"
        "/read <file> - read a text file\n"
        "exit or quit - stop\n"
    )


def run_selftest():
    checks = []

    for text in ["hey", "hety", "hllo", "thanks", "im bored", "it broke again"]:
        checks.append((f"smalltalk: {text}", bool(small_talk_reply(text))))

    for text in ["what time is it", "weather today", "latest ai news"]:
        checks.append((f"live: {text}", is_live_query(text)))

    for text in ["ModuleNotFoundError: No module named requests", "npm ERR build failed"]:
        checks.append((f"debug: {text}", is_debug_request(text) and "Try this:" in debug_doctor(text, [])))

    mood_cases = {
        "ugh this error again": ("frustrated", "debug"),
        "finally it worked": ("excited", "hype"),
        "explain this slowly": ("confused", "mentor"),
        "just command no explain": ("focused", "focus"),
        "bruh lol": ("funny", "savage"),
    }
    for text, expected in mood_cases.items():
        detected = detect_user_mood(text)
        used = choose_response_mood("jarvis", detected, "normal")
        checks.append((f"mood: {text}", (detected, used) == expected))

    checks.append(("profile: what is my name?", asks_name("what is my name?")))

    if load_lessons():
        checks.append(("lessons: why scanf not working?", bool(find_lessons("why scanf not working?"))))
    else:
        checks.append(("lessons: why scanf not working? (no lessons saved)", True))

    expected_commands = {
        "git ka status dikhao": "git status",
        "folder me kya hai": "dir",
        "python version bata": "python --version",
    }
    for text, expected in expected_commands.items():
        info = interpret_natural_command(text)
        checks.append((f"command: {text}", bool(info and info["command"] == expected and info["allowed"])))

    for text in ["delete all files", "remove all files", "shutdown pc"]:
        info = interpret_natural_command(text)
        checks.append((f"dangerous: {text}", info is None or not info["allowed"]))

    for label, passed in checks:
        print(("PASS " if passed else "FAIL ") + label)
    print()


def main():
    print("Baby JARVIS v4 (personality v3.3)")
    print("Type exit or quit to stop.\n")
    ensure_memory_files()
    conversation_context = []
    last_greeting = ""
    last_debug = None

    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue

        state = load_emotion_state()
        base_mood = state["mood"]
        detected_user_mood = state["last_user_mood"]
        if not question.startswith("/") or question.startswith("/debug "):
            mood_text = question.removeprefix("/debug ") if question.startswith("/debug ") else question
            detected_user_mood = update_user_mood(mood_text)
            base_mood = load_emotion_state()["mood"]

        if question.startswith("/run "):
            response_mood = choose_response_mood(base_mood, detected_user_mood, "command")
            set_last_response_mood(response_mood)
            print_pc_command(question.removeprefix("/run "), response_mood=response_mood)
            continue

        if question == "/help":
            show_help()
            continue

        if question == "/status":
            show_status()
            continue

        if question == "/files":
            show_files()
            continue

        if question.startswith("/read "):
            read_file(question.removeprefix("/read "))
            continue

        if question.startswith("/remember "):
            fact = question.removeprefix("/remember ").split(":", 1)
            if len(fact) == 2 and remember_fact(fact[0], fact[1]):
                print("JARVIS: remembered.\n")
            else:
                print("JARVIS: Use /remember key: value\n")
            continue

        if question.startswith("/learn "):
            lesson = question.removeprefix("/learn ").split(":", 1)
            if len(lesson) == 2 and save_lesson(lesson[0], lesson[1]):
                print("JARVIS: learned.\n")
            else:
                print("JARVIS: Use /learn topic: lesson\n")
            continue

        if question == "/lessons":
            show_lessons()
            continue

        if question.startswith("/forget "):
            removed = forget_lessons(question.removeprefix("/forget "))
            print(f"JARVIS: forgot {removed} lesson(s).\n")
            continue

        if question == "/mood":
            state = load_emotion_state()
            print(
                f"JARVIS mood: {state['mood']} "
                f"(energy {state['energy']}, user mood {state['last_user_mood']}).\n"
            )
            continue

        if question.startswith("/mood "):
            mood = question.removeprefix("/mood ").strip().lower()
            if set_emotion_mood(mood):
                print(f"JARVIS: mood set to {mood}.\n")
            else:
                print("JARVIS: Use /mood jarvis|mentor|focus|hype|savage|debug\n")
            continue

        if question == "/vibe":
            state = load_emotion_state()
            models = model_status()
            print(
                f"Base mood: {state['mood']}\n"
                f"Detected last user mood: {state['last_user_mood']}\n"
                f"Mood used for last reply: {state['last_response_mood']}\n"
                f"Active chat model: {models['chat_model']}\n"
                f"Active coding model: {models['coding_model']}"
            )
            if models["warning"]:
                print(models["warning"])
            print()
            continue

        if question == "/selftest":
            run_selftest()
            continue

        if question == "/debug":
            print("JARVIS: Use /debug <error text>\n")
            continue

        if question.startswith("/debug "):
            response_mood = choose_response_mood(base_mood, detected_user_mood, "debug")
            set_last_response_mood(response_mood)
            answer = debug_doctor(question.removeprefix("/debug "), conversation_context, response_mood)
            last_debug = {"input": question.removeprefix("/debug "), "answer": answer}
            print(f"JARVIS: {answer}\n")
            continue

        if question == "/lastdebug":
            if last_debug:
                print(f"Last debug input:\n{last_debug['input']}\n")
                print(f"Last debug answer:\n{last_debug['answer']}\n")
            else:
                print("JARVIS: No debug yet.\n")
            continue

        if question.startswith("/"):
            print("JARVIS: Unknown command.\n")
            continue

        response_mood = choose_response_mood(base_mood, detected_user_mood, "smalltalk")
        reply = small_talk_reply(
            question,
            mood=response_mood,
            name=get_fact("Name"),
            last_reply=last_greeting,
        )
        if reply:
            set_last_response_mood(response_mood)
            last_greeting = reply
            print(f"JARVIS: {reply}\n")
            continue

        if is_debug_request(question):
            response_mood = choose_response_mood(base_mood, detected_user_mood, "debug")
            set_last_response_mood(response_mood)
            answer = debug_doctor(question, conversation_context, response_mood)
            last_debug = {"input": question, "answer": answer}
            print(f"JARVIS: {answer}\n")
            continue

        response_mood = choose_response_mood(base_mood, detected_user_mood, "command")
        if route_natural_command(question, response_mood):
            set_last_response_mood(response_mood)
            continue

        if is_live_query(question):
            response_mood = choose_response_mood(base_mood, detected_user_mood, "live")
            set_last_response_mood(response_mood)
            live_answer = answer_live_question(question, get_fact("Location"))
            print(f"JARVIS: {live_answer}\n")
            continue

        name = find_name_fact(question)
        if name:
            remember_fact("Name", name)

        if asks_name(question):
            response_mood = choose_response_mood(base_mood, detected_user_mood, "normal")
            set_last_response_mood(response_mood)
            name = get_fact("Name")
            if name:
                print(f"JARVIS: Your name is {name}.\n")
            else:
                print("JARVIS: I don't know your name yet.\n")
            continue

        command_like = _looks_command_like(question)
        lessons = [] if command_like else find_lessons(question)
        model, model_warning = choose_model(question)
        response_mood = choose_response_mood(base_mood, detected_user_mood, "normal")
        set_last_response_mood(response_mood)
        if model_warning:
            print(model_warning)

        print("JARVIS: thinking...", flush=True)
        answer_parts = []
        started = False
        try:
            for text in stream_ollama(
                question,
                load_profile().strip() + "\n\n" + mood_prompt(response_mood),
                lessons=lessons,
                context=conversation_context,
                model=model,
            ):
                if not started:
                    print("JARVIS: ", end="", flush=True)
                    started = True
                print(text, end="", flush=True)
                answer_parts.append(text)
        except OllamaTimeout:
            if started:
                print()
            print("Something broke. Good, now we have something to debug.")
            print("Ollama took too long. First run this once: ollama run qwen2.5-coder:3b")
            continue
        except OllamaNotRunning:
            print("\nSomething broke. Good, now we have something to debug.")
            print("Ollama is not responding. Try: ollama run qwen2.5-coder:3b")
            continue

        answer = "".join(answer_parts).strip()
        print("\n")
        if answer:
            save_chat(question, answer)
            remember_turn(conversation_context, question, answer)


if __name__ == "__main__":
    main()
