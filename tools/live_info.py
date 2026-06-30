import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path


LOG_PATH = Path("memory/commands_log.jsonl")
WEATHER_ALIASES = [
    "any chance of rain today",
    "anychances of rain today",
    "chances of rain",
    "rain today",
    "will it rain",
    "barish hogi kya",
    "aaj barish hogi",
    "weather today",
    "temperature today",
    "mausam kaisa hai",
]


def is_live_query(user_text):
    text = _clean(user_text)
    return _is_time_question(text) or _is_weather_question(text) or _is_news_question(text)


def answer_live_question(user_text, default_location=""):
    text = _clean(user_text)

    if _is_time_question(text):
        return _with_log(user_text, "time", "", _time_answer(text))

    if _is_weather_question(text):
        explicit_city = _weather_city(user_text, "")
        city = explicit_city or default_location.strip()
        if not city:
            output = "Which city? You can set default with /remember Location: Delhi"
            return _with_log(user_text, "weather", "", output)
        try:
            output = _weather_answer(city)
        except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError):
            output = "Live weather failed. Check internet or try again."
        return _with_log(user_text, "weather", city, output)

    if _is_news_question(text):
        query = _news_query(text)
        try:
            output = _news_answer(query)
        except (OSError, urllib.error.URLError, TimeoutError, ET.ParseError):
            output = "I could not fetch news right now. Please try again in a minute."
        return _with_log(user_text, "news", query, output)

    return None


def _time_answer(text):
    now = datetime.now()
    if "time" in text:
        return f"Current time: {now:%H:%M}"
    if "din" in text or "day" in text:
        return f"Today is {now:%A}."
    return f"Today is {now:%A}, {now.day} {now:%B %Y}"


def _weather_answer(city):
    url = "https://wttr.in/" + urllib.parse.quote(city) + "?format=j1"
    with urllib.request.urlopen(url, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))

    current = data["current_condition"][0]
    weather = data["weather"][0]
    condition = current["weatherDesc"][0]["value"]
    rain_chance = _rain_chance(weather)
    rain_line = "Rain chance: unknown."
    if rain_chance is not None:
        likely = "likely" if rain_chance >= 50 else "unlikely"
        rain_line = f"Rain chance: {rain_chance}%. Rain looks {likely}."
    return (
        f"City: {city}\n"
        f"Condition: {condition}\n"
        f"Temperature: {current['temp_C']}C\n"
        f"{rain_line}"
    )


def _news_answer(query):
    url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(query)
    with urllib.request.urlopen(url, timeout=15) as response:
        root = ET.fromstring(response.read())

    items = root.findall(".//item")[:5]
    if not items:
        return "No news found right now."

    lines = [f"Top news for {query}:"]
    for index, item in enumerate(items, start=1):
        title = item.findtext("title", default="No title")
        source = item.findtext("source", default="")
        prefix = f"{index}. "
        lines.append(f"{prefix}{source}: {title}" if source else f"{prefix}{title}")
    return "\n".join(lines)


def _weather_city(user_text, default_location):
    text = _clean(user_text)
    match = re.search(r"weather in ([a-zA-Z .-]+)", user_text, re.IGNORECASE)
    if match:
        return match.group(1).strip(" .?!")

    match = re.search(r"([a-zA-Z .-]+) ka weather", user_text, re.IGNORECASE)
    if match:
        return match.group(1).strip(" .?!")

    if text.startswith("weather ") and text != "weather today":
        return user_text.split(" ", 1)[1].strip(" .?!")

    return default_location.strip()


def _news_query(text):
    if "openai" in text:
        return "openai"
    if "ai" in text:
        return "artificial intelligence"
    if "tech" in text:
        return "technology"
    if "about " in text:
        return text.split("about ", 1)[1].strip()
    return "latest news"


def _is_time_question(text):
    return text in {
        "what time is it",
        "time now",
        "current time",
        "current date",
        "today",
        "date today",
        "today date",
        "aaj date kya hai",
        "aaj konsa din hai",
        "what day is it",
        "day of week",
    }


def _is_weather_question(text):
    if any(word in text for word in ["weather", "barish", "temperature", "rain", "mausam"]):
        return True
    return any(SequenceMatcher(None, text, alias).ratio() >= 0.78 for alias in WEATHER_ALIASES)


def _rain_chance(weather):
    if weather.get("chanceofrain"):
        return int(weather["chanceofrain"])

    chances = []
    for hour in weather.get("hourly", []):
        if hour.get("chanceofrain"):
            chances.append(int(hour["chanceofrain"]))
    return max(chances) if chances else None


def _is_news_question(text):
    return any(
        phrase in text
        for phrase in [
            "latest news",
            "current affairs",
            "latest ai news",
            "latest ai updates",
            "latest tech news",
            "latest startup news",
            "news about",
            "tech news today",
            "startup news",
            "aaj ki news",
        ]
    )


def _with_log(user_text, tool, query, output):
    if LOG_PATH.exists():
        entry = {
            "user_text": user_text,
            "tool": tool,
            "query": query,
            "output_or_error": output,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        with LOG_PATH.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return output


def _clean(text):
    return " ".join(text.lower().split())


def _self_check():
    global LOG_PATH
    old_log_path = LOG_PATH
    LOG_PATH = Path("__no_live_log__.jsonl")
    try:
        assert answer_live_question("time now")
        assert is_live_query("latest ai news")
        assert answer_live_question("weather today", "") == "Which city? You can set default with /remember Location: Delhi"
        assert answer_live_question("hello") is None
    finally:
        LOG_PATH = old_log_path
    print("live_info self-check ok")


if __name__ == "__main__":
    _self_check()
