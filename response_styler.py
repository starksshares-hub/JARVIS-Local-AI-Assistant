from personality_engine import MOOD_DESCRIPTIONS, clean_mood


def style_instruction(mood, user_mood="neutral"):
    mood = clean_mood(mood)
    return (
        f"Reply in {mood} mode: {MOOD_DESCRIPTIONS[mood]}. "
        f"User mood: {user_mood}. Do not be cringe."
    )


def tool_note(mood):
    notes = {
        "jarvis": "Done.",
        "mentor": "Good checkpoint.",
        "hype": "Nice, moving.",
        "savage": "Clean enough. Suspicious, but clean.",
        "focus": "Done.",
        "debug": "Checkpoint captured.",
    }
    return notes[clean_mood(mood)]
