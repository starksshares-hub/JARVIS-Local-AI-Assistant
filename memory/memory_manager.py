import json
import re
from datetime import datetime
from pathlib import Path

from emotion_detector import detect_user_mood
from personality_engine import MOODS, clean_mood


PROFILE_PATH = Path("memory/profile.md")
QUESTIONS_PATH = Path("memory/questions.jsonl")
LESSONS_PATH = Path("memory/lessons.jsonl")
EMOTION_PATH = Path("memory/emotion_state.json")
DEFAULT_EMOTION = {
    "mood": "jarvis",
    "energy": 70,
    "last_user_mood": "neutral",
    "last_response_mood": "jarvis",
}


def ensure_memory_files():
    PROFILE_PATH.parent.mkdir(exist_ok=True)
    if not PROFILE_PATH.exists():
        PROFILE_PATH.write_text("# Baby JARVIS Profile\n", encoding="utf-8")
    if not LESSONS_PATH.exists():
        LESSONS_PATH.write_text("", encoding="utf-8")
    load_emotion_state()


def load_profile():
    if not PROFILE_PATH.exists():
        ensure_memory_files()
    return PROFILE_PATH.read_text(encoding="utf-8")


def remember_fact(key, value):
    key = key.strip()
    value = value.strip()
    if not key or not value:
        return False

    lines = load_profile().splitlines()
    new_line = f"{key}: {value}"
    for index, line in enumerate(lines):
        if line.lower().startswith(f"{key.lower()}:"):
            lines[index] = new_line
            break
    else:
        lines.append(new_line)

    PROFILE_PATH.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return True


def get_fact(key):
    for line in load_profile().splitlines():
        if line.lower().startswith(f"{key.lower()}:"):
            return line.split(":", 1)[1].strip()
    return ""


def load_emotion_state():
    if not EMOTION_PATH.exists():
        save_emotion_state(DEFAULT_EMOTION.copy())

    try:
        state = json.loads(EMOTION_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        state = DEFAULT_EMOTION.copy()

    for key, value in DEFAULT_EMOTION.items():
        state.setdefault(key, value)
    if state["mood"] not in MOODS:
        state["mood"] = "jarvis"
    save_emotion_state(state)
    return state


def save_emotion_state(state):
    EMOTION_PATH.parent.mkdir(exist_ok=True)
    EMOTION_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def set_emotion_mood(mood):
    mood = mood.strip().lower()
    if mood not in MOODS:
        return False
    state = load_emotion_state()
    state["mood"] = mood
    save_emotion_state(state)
    return True


def update_user_mood(text):
    state = load_emotion_state()
    state["last_user_mood"] = detect_user_mood(text)
    save_emotion_state(state)
    return state["last_user_mood"]


def set_last_response_mood(mood):
    state = load_emotion_state()
    state["last_response_mood"] = clean_mood(mood)
    save_emotion_state(state)


def find_name_fact(question):
    match = re.match(r"(?i)^\s*(my name is|i am|i'm|call me)\s+(.+?)\s*[.!?]*\s*$", question)
    if not match:
        return ""
    return match.group(2).strip().strip(".!?").strip()


def asks_name(question):
    return _clean(question).rstrip("?").strip() in {"what is my name", "who am i"}


def save_lesson(topic, lesson):
    topic = topic.strip()
    lesson = lesson.strip()
    if not topic or not lesson:
        return False

    LESSONS_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "topic": topic,
        "lesson": lesson,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    with LESSONS_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return True


def load_lessons():
    if not LESSONS_PATH.exists():
        return []

    lessons = []
    for line in LESSONS_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("topic") and entry.get("lesson"):
            lessons.append(entry)
    return lessons


def find_lessons(question):
    question_words = _words(question)
    matches = []
    # ponytail: simple JSONL scan; add an index only when lessons get slow.
    for lesson in reversed(load_lessons()):
        score = len(question_words & _words(lesson["topic"]))
        if score:
            matches.append((score, lesson))
    return [lesson for score, lesson in sorted(matches, key=lambda item: item[0], reverse=True)[:3]]


def forget_lessons(topic):
    topic = topic.strip().lower()
    if not topic:
        return 0

    lessons = load_lessons()
    kept = [lesson for lesson in lessons if topic not in lesson["topic"].lower()]
    LESSONS_PATH.write_text(
        "".join(json.dumps(lesson, ensure_ascii=False) + "\n" for lesson in kept),
        encoding="utf-8",
    )
    return len(lessons) - len(kept)


def save_chat(question, answer):
    QUESTIONS_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "question": question,
        "answer": answer,
    }
    with QUESTIONS_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _clean(text):
    return " ".join(text.lower().split())


def _words(text):
    return set(re.findall(r"[a-z0-9_]+", text.lower()))
