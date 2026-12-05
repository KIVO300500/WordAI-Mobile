import base64
import json
import os
import queue
import random
import re
import sys
import threading
import urllib.error
import urllib.request
import zlib
from pathlib import Path

MODEL = "claude-haiku-5-5"
API_URL = "https://api.anthropic.com/v1/messages"
KEY_FILE = Path.home() / ".ai_word_game_key"
MAX_TRIES = 6
S = 1.4  # size multiplier, set again in main()


def sc(x):
    return int(round(x * S))


# ----------------------------- THEME -----------------------------
BG, PANEL, CHIP = "#121213", "#1c1c1e", "#2f2f33"
WHITE, MUTED = "#ffffff", "#9a9aa2"
ACCENT = "#7c5cff"
GREEN, YELLOW, ABSENT = "#538d4e", "#b59f3b", "#3a3a3c"
KEY_BG, EMPTY_BORDER, FILLED_BORDER = "#818384", "#3a3a3c", "#6b6b6e"
RED = "#ff6b6b"
STATE_COLOR = {"green": GREEN, "yellow": YELLOW, "gray": ABSENT}
RANK = {"gray": 0, "yellow": 1, "green": 2}

TURKISH_ALPHABET = "abcçdefgğhıijklmnoöprsştuüvyz"
ENGLISH_ALPHABET = "abcdefghijklmnopqrstuvwxyz"
EN_ROWS = ["qwertyuiop", "asdfghjkl", ["ENTER"] + list("zxcvbnm") + ["DEL"]]
TR_ROWS = ["ertyuıopğü", "asdfghjklşi", ["ENTER"] + list("zcvbnmöç") + ["DEL"]]
TOPIC_CHOICES = ["Random", "Animals", "Food", "Nature", "Home", "Travel", "Music",
                 "Sports", "Space", "Body", "Jobs", "Science"]
WIN_TITLES = ["Genius!", "Magnificent!", "Impressive!", "Splendid!", "Great!", "Phew!"]

# ----------------------------- WORD DATA -----------------------------
# The big word lists live in word_data.py (keep it in the same folder as this file).
# If it is missing, the game still runs with a small built-in list.
from word_data import BLOB as _BLOB
DATA_FILE = Path(__file__).with_name("word_data.py")

SMALL_EN = {
    4: "tree book game fish bird moon star rain snow wind lake cake door hand love road ship king farm gold",
    5: "apple bread chair dance eagle flame grape house juice knife lemon music ocean piano queen river smile tiger water zebra",
    6: "orange planet garden flower window bridge castle forest island jungle monkey pencil rabbit school silver summer winter yellow",
    7: "balance blanket captain chicken dolphin fantasy giraffe harvest journey kitchen library mystery penguin rainbow sunrise thunder",
}
SMALL_TR = {
    4: "elma masa kedi okul dost gece kalp kale kapı ağaç para saat oyun kuzu kule",
    5: "kitap araba deniz çiçek balık aslan bahar ördek yürek sabah bulut tatlı çocuk kalem hayat sevgi güneş",
    6: "yağmur yıldız kardeş mutfak bardak sinema kaplan kuzgun mevsim toprak",
    7: "kelebek pencere telefon okyanus gökyüzü öğrenci arkadaş turuncu tiyatro hastane lokanta",
}


def load_words():
    if _BLOB is None:
        split = lambda d: {k: v.split() for k, v in d.items()}
        en, tr = split(SMALL_EN), split(SMALL_TR)
        return ({"en": en, "tr": tr}, {"en": {k: set(v) for k, v in en.items()},
                                       "tr": {k: set(v) for k, v in tr.items()}}, {})
    data = json.loads(zlib.decompress(base64.b64decode(_BLOB)).decode("utf-8"))
    split = lambda d: {int(k): v.split() for k, v in d.items()}
    answers = {"en": split(data["en_ans"]), "tr": split(data["tr_ans"])}
    valid = {"en": {k: set(v) for k, v in split(data["en_valid"]).items()},
             "tr": {k: set(v) for k, v in split(data["tr_valid"]).items()}}
    return answers, valid, data["tr_mean"]


ANSWERS, VALID, TR_MEANING = load_words()


def lower(text, turkish):
    if turkish:
        text = text.replace("I", "ı").replace("İ", "i")
    return text.lower()


def upper(text, turkish):
    if turkish:
        text = text.replace("i", "İ").replace("ı", "I")
    return text.upper()


def evaluate(guess, answer):
    """Per-letter result: 'green' / 'yellow' / 'gray' (handles repeated letters)."""
    result = ["gray"] * len(answer)
    remaining = {}
    for i, (g, a) in enumerate(zip(guess, answer)):
        if g == a:
            result[i] = "green"
        else:
            remaining[a] = remaining.get(a, 0) + 1
    for i, g in enumerate(guess):
        if result[i] != "green" and remaining.get(g, 0) > 0:
            result[i] = "yellow"
            remaining[g] -= 1
    return result


def english_definition(word):
    """Free online dictionary lookup (no key). Returns a short definition or None."""
    try:
        req = urllib.request.Request(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}",
                                     headers={"User-Agent": "word-ai-game"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            entry = json.loads(resp.read().decode("utf-8"))[0]
        meaning = entry["meanings"][0]
        text = meaning["definitions"][0]["definition"].strip()
        return f"({meaning.get('partOfSpeech', 'word')}) {text}"[:160]
    except Exception:
        return None


# ----------------------------- OPTIONAL CLAUDE -----------------------------
class AIError(Exception):
    pass


class AI:
    def __init__(self):
        self.key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        self.used = set()
        self.last_error = None

    @property
    def enabled(self):
        return bool(self.key)

    def call(self, prompt, max_tokens=400, temperature=1.0):
        body = json.dumps({"model": MODEL, "max_tokens": max_tokens, "temperature": temperature,
                           "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
        req = urllib.request.Request(API_URL, data=body, headers={
            "content-type": "application/json", "x-api-key": self.key,
            "anthropic-version": "2023-06-01"})
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))["content"][0]["text"]
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise AIError("Invalid API key")
            if e.code == 429:
                raise AIError("Rate limited - try again in a moment")
            raise AIError(f"HTTP {e.code}")
        except urllib.error.URLError:
            raise AIError("No internet connection")
        except Exception as e:
            raise AIError(str(e))

    def ping(self):
        try:
            self.call("Reply with the single word OK.", max_tokens=5, temperature=0)
            return True, None
        except AIError as e:
            return False, str(e)

    def new_round(self, length, turkish, alphabet, topic):
        language = "Turkish" if turkish else "English"
        topic = topic if topic != "Random" else random.choice(TOPIC_CHOICES[1:])
        avoid = ", ".join(sorted(self.used)) or "none"
        extra = " Include the English translation in the meaning." if turkish else ""
        prompt = (
            f"You are the word master of a Wordle-style game. Language: {language}. Topic: {topic}.\n"
            f"Choose ONE common everyday {language} word with exactly {length} letters "
            f"(basic dictionary form, no proper nouns, no abbreviations). "
            f"Never use these already-used words: {avoid}.\n"
            f"Return ONLY a JSON object with these keys:\n"
            f'"word": the word in lowercase,\n'
            f'"hint1": a vague clue in English (must not contain the word),\n'
            f'"hint2": a more specific clue in English (must not contain the word),\n'
            f'"meaning": a short dictionary-style definition in English, max 15 words.{extra}\n'
            f'"fun_fact": one interesting fact or example sentence, max 25 words.')
        for _ in range(3):
            try:
                text = self.call(prompt, max_tokens=300)
                data = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
                word = lower(re.sub(r"[^\w]", "", str(data["word"])), turkish)
            except AIError as e:
                self.last_error = str(e)
                return None
            except Exception:
                continue
            if len(word) == length and all(c in alphabet for c in word) and word not in self.used:
                self.used.add(word)
                clean = lambda k: (str(data.get(k, "")).strip() or None)
                hints = [clean("hint1"), clean("hint2")]
                hints = [h if h and word not in lower(h, turkish) else None for h in hints]
                return {"word": word, "hint1": hints[0], "hint2": hints[1],
                        "meaning": clean("meaning"), "fun_fact": clean("fun_fact")}
        self.last_error = "Claude did not return a usable word"
        return None


