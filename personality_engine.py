MOODS = {"jarvis", "mentor", "hype", "savage", "focus", "debug"}

MOOD_DESCRIPTIONS = {
    "jarvis": "calm, concise, intelligent, lightly witty",
    "mentor": "supportive teacher, clear, patient",
    "hype": "energetic, motivating, useful",
    "savage": "funny light roasting, never rude",
    "focus": "short, direct, no fluff",
    "debug": "serious problem-solving",
}


def clean_mood(mood):
    mood = (mood or "").strip().lower()
    return mood if mood in MOODS else "jarvis"


def choose_response_mood(base_mood, detected_user_mood, route_type):
    base_mood = clean_mood(base_mood)
    detected_user_mood = (detected_user_mood or "neutral").strip().lower()

    if route_type == "debug":
        return "debug"
    if route_type in {"command", "tool", "live"}:
        return "focus"
    if route_type == "greeting" and detected_user_mood == "neutral":
        return base_mood

    shifts = {
        "frustrated": "debug",
        "excited": "hype",
        "confused": "mentor",
        "focused": "focus",
        "funny": "savage",
    }
    return shifts.get(detected_user_mood, base_mood)
