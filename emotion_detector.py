def detect_user_mood(text):
    text = " ".join(text.lower().split())
    moods = {
        "focused": ["short", "quick", "just command", "no explain", "only steps"],
        "funny": ["roast", "funny", "savage", "bruh", "lol", "lmao"],
        "frustrated": [
            "ugh",
            "annoying",
            "broken",
            "not working",
            "stuck",
            "error",
            "failed",
            "issue",
            "crash",
            "traceback",
            "again",
            "hate",
        ],
        "excited": ["working", "finally", "yes", "omg", "nice", "lets go", "done", "fixed"],
        "confused": ["idk", "confused", "why", "how", "explain", "what does", "teach me"],
    }
    for mood, words in moods.items():
        if any(word in text for word in words):
            return mood
    return "neutral"
