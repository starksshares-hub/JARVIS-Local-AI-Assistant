from difflib import SequenceMatcher
from random import choice

from personality_engine import clean_mood


GREETINGS = {
    "hi",
    "hii",
    "hello",
    "hey",
    "heyy",
    "hllo",
    "helo",
    "hety",
    "yo",
    "namaste",
    "kya haal",
    "good morning",
    "good evening",
}

REPLIES = {
    "greeting": {
        "jarvis": ["Systems awake. What are we building?", "At your service{name}.", "Go ahead{name}."],
        "mentor": ["I'm here. Show me the problem and we'll break it down.", "Hey{name}. Ready to learn?"],
        "hype": ["Yessir, let's cook.", "Back online. Give me the mission."],
        "savage": ["Online. Try not to bully Gradle again.", "Yes? What did we accidentally destroy today?"],
        "focus": ["Ready.", "Go."],
        "debug": ["Debug mode awake.", "Show me the failing part."],
    },
    "thanks": {
        "jarvis": ["Naturally.", "Anytime{name}."],
        "mentor": ["Glad it helped.", "Good. Lock that in."],
        "hype": ["Let's go.", "W."],
        "savage": ["I live to reduce chaos.", "Miracles, apparently."],
        "focus": ["Done.", "Sure."],
        "debug": ["Noted.", "Resolved enough for now."],
    },
    "laugh": {
        "jarvis": ["Amusing. Continue.", "I'll allow it."],
        "mentor": ["Good, we're still alive.", "A laugh means the bug lost a little power."],
        "hype": ["Energy restored.", "That's the spirit."],
        "savage": ["Laugh now, commit later.", "Careful, confidence is how bugs enter."],
        "focus": ["Good.", "Next."],
        "debug": ["Humor logged.", "Back to the trace."],
    },
    "bye": {
        "jarvis": ["Powering down. Good night{name}.", "Until next time{name}."],
        "mentor": ["Rest. We'll solve more tomorrow.", "Good work today{name}."],
        "hype": ["Recharge. Big build energy later.", "Mission paused."],
        "savage": ["Go sleep before you refactor feelings into it.", "Fine. Try not to dream in stack traces."],
        "focus": ["Bye.", "Good night."],
        "debug": ["Session paused.", "Close the loop tomorrow."],
    },
    "bored": {
        "jarvis": ["Pick a tiny mission. We can build something in ten minutes.", "Boredom detected. Dangerous, but useful."],
        "mentor": ["Let's learn one small thing. What topic?", "Give me a skill and we'll practice it."],
        "hype": ["Perfect. Bored means we need a mini quest.", "Say the word and we build."],
        "savage": ["Bored? Excellent, time to create future bugs.", "Let's do something before you open settings again."],
        "focus": ["Pick a task.", "Build something small."],
        "debug": ["Define a target. Then we move."],
    },
    "stuck": {
        "jarvis": ["Show me the stuck part. We'll isolate it.", "Good. A stuck point is just a named enemy."],
        "mentor": ["Send the error or code. We'll go step by step.", "No panic. First, what changed?"],
        "hype": ["We can crack it. Paste the error.", "Stuck is temporary. Drop the details."],
        "savage": ["The bug is acting confident. Rude. Show me.", "Paste it before it grows opinions."],
        "focus": ["Paste error.", "Show code."],
        "debug": ["Send the exact error and last change."],
    },
    "worked": {
        "jarvis": ["Excellent. Save the win.", "Clean. Now don't touch it for sport."],
        "mentor": ["Nice. Now note what fixed it.", "Good work. Commit while it's stable."],
        "hype": ["YES. Ship that tiny victory.", "That's the spark."],
        "savage": ["It worked? Suspicious. Commit immediately.", "Rare footage of code behaving."],
        "focus": ["Good.", "Commit it."],
        "debug": ["Resolved. Record the fix."],
    },
    "broke": {
        "jarvis": ["Something broke. Good, now we have something to debug.", "Paste the error. We'll corner it."],
        "mentor": ["Okay. What changed right before it broke?", "Send the error and we'll unwind it."],
        "hype": ["Fresh bug. Fresh hunt. Paste it.", "No stress. Show me the crash."],
        "savage": ["Naturally. It missed us.", "The bug returned with confidence. Paste it."],
        "focus": ["Paste error.", "What changed?"],
        "debug": ["Send trace and last change."],
    },
}


def small_talk_reply(text, mood="jarvis", name="", last_reply=""):
    kind = _kind(text)
    if not kind:
        return ""
    mood = clean_mood(mood)
    options = [_name(reply, name) for reply in REPLIES[kind][mood]]
    reply = choice(options)
    if reply == last_reply and len(options) > 1:
        reply = options[(options.index(reply) + 1) % len(options)]
    return reply


def _kind(text):
    text = " ".join(text.lower().strip(" .!?").split())
    if _is_greeting(text):
        return "greeting"
    if text in {"thanks", "thank you", "thx"}:
        return "thanks"
    if any(word in text for word in ["lol", "haha", "lmao", "bruh"]):
        return "laugh"
    if text in {"bye", "good night"}:
        return "bye"
    if text in {"im bored", "i'm bored", "i am bored"}:
        return "bored"
    if text in {"im stuck", "i'm stuck", "i am stuck"}:
        return "stuck"
    if text in {"it worked", "its working", "it's working"} or "worked" in text or "working" in text:
        return "worked"
    if text in {"it broke again", "it broke"}:
        return "broke"
    return ""


def _is_greeting(text):
    if text in GREETINGS:
        return True
    if len(text) > 18:
        return False
    return any(SequenceMatcher(None, text, greeting).ratio() >= 0.78 for greeting in GREETINGS)


def _name(text, name):
    suffix = f", {name}" if name else ""
    return text.replace("{name}", suffix)
