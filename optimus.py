# Optimus - your personal voice assistant
# Run visible:  python assistant.py      Run hidden:  pythonw assistant.py
import os
import sys
import time
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# When started without a console window (pythonw), write messages to a file
if sys.stdout is None:
    _log = open(os.path.join(BASE_DIR, "optimus.log"), "a",
                encoding="utf-8", buffering=1)
    sys.stdout = _log
    sys.stderr = _log

# Stop black windows from flashing when we call PowerShell
_real_run = subprocess.run


def _quiet_run(*args, **kwargs):
    kwargs.setdefault("creationflags", 0x08000000)
    return _real_run(*args, **kwargs)


subprocess.run = _quiet_run

# Sharper subtitles and correct screenshots on scaled displays
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

import re
import json
import queue
import random
import difflib
import threading
import webbrowser
import collections
import socket
import math
import shutil
import platform
import html as html_lib
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import tkinter as tk
from datetime import datetime, timedelta

import numpy as np
import psutil
import pyttsx3
import sounddevice as sd

try:
    from rapidfuzz import process as fuzz_process, fuzz
except Exception:
    fuzz_process = None
    fuzz = None


def add_cuda_paths():
    """Let the speech engine find the NVIDIA libraries installed by pip."""
    base = os.path.join(sys.prefix, "Lib", "site-packages", "nvidia")
    for sub in ("cublas", "cudnn"):
        folder = os.path.join(base, sub, "bin")
        if os.path.isdir(folder):
            try:
                os.add_dll_directory(folder)
            except Exception:
                pass
            os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")


add_cuda_paths()
from faster_whisper import WhisperModel  # noqa: E402

# ===================== SETTINGS YOU CAN CHANGE =====================
USER_NAME = "sir"             # what Optimus calls you
OLLAMA_MODEL = "llama3.2"     # the AI brain
VOICE = "bm_george"           # also try: bm_lewis, bm_daniel, bm_fable
VOICE_SPEED = 0.95            # lower = slower
WHISPER_MODEL = "small.en"    # "base.en" is faster, "medium.en" is smarter
USE_GPU = True                # uses your NVIDIA graphics card if it works
FOLLOWUP_SECONDS = 10         # keeps listening this long after replying
HOME_CITY = ""                # e.g. "Chennai". Empty = guess from internet
NEWS_REGION = "hl=en-IN&gl=IN&ceid=IN:en"   # news edition (India)
MIC_THRESHOLD = None          # None = automatic. Lower number = more sensitive
BRAIN_KEEP_ALIVE = "2h"       # how long the offline AI stays loaded
ONLINE_MODEL = "claude-haiku-5-5"   # only used if api_key.txt exists
ONLINE_WEB_SEARCH = True      # lets the online brain search the web
VOICE_STYLE = "friendly"      # "friendly" (female), "jarvis" (male butler) or "overlord" (deep metallic villain)
VOICE_LOCK = True             # only answer to YOUR voice (say: learn my voice)
VOICE_LOCK_THRESHOLD = 0.45   # higher = stricter, lower = more forgiving
PTT_KEY = "rightctrl"         # hold to talk, tap to stop speech. "" turns it off
HEADPHONES_MODE = False       # True lets you interrupt it by speaking (headphones only)
BATTERY_SAVER_PERCENT = 20    # below this (unplugged) it listens only while you hold the key
WAKE_MODEL = "base.en"        # quick model that only listens for the wake word
SPEECH_LANGUAGE = "en"        # None = auto-detect (also set WHISPER_MODEL = "small")
VISION_MODEL = "gemma3:4b"    # the offline model that can see your screen
AUTO_BRIEFING = False         # morning briefing the first time you start each day
SHOW_ORB = True               # glowing orb in the bottom-right corner
FOCUS_MINUTES = 25
BREAK_MINUTES = 5
DISTRACTION_APPS = ["whatsapp", "discord", "instagram", "steam"]
GAMING_CLOSE_APPS = ["chrome", "edge", "onedrive", "teams"]
GAMING_APP = "steam"
ORB_STYLE = "logo"            # "logo" (your orb_logo.png), "reactor", "hud" or "pulse"
ORB_SIZE = 170                # orb size in pixels (also: mouse wheel over the orb)
ORB_IMAGE = "orb_logo.png"    # your own logo for the "image" style
END_SILENCE = 1.1             # seconds of quiet that end your sentence (higher = fewer cut-offs)
MIC_DEVICE_NAME = ""          # part of your microphone's name, e.g. "Headset". Empty = default
SUBTITLE_FONT = "Bahnschrift"
SUBTITLE_SIZE = 20
SUBTITLE_COLOR = "#8fefff"
# ===================================================================

WAKE_WORD = "optimus"
SAMPLE_RATE = 16000
HOME = os.path.expanduser("~")
# The full-quality voice sounds smoother than the small int8 one. If you
# download kokoro-v1.0.onnx into this folder it is used automatically.
MODEL_PATH = os.path.join(BASE_DIR, "kokoro-v1.0.onnx")
if not os.path.exists(MODEL_PATH):
    MODEL_PATH = os.path.join(BASE_DIR, "kokoro-v1.0.int8.onnx")
VOICES_PATH = os.path.join(BASE_DIR, "voices-v1.0.bin")
CACHE_FILE = os.path.join(BASE_DIR, "index_cache.json")
ALARMS_FILE = os.path.join(BASE_DIR, "alarms.json")
SHOTS_FILE = os.path.join(BASE_DIR, "screenshots.json")
GPU_FLAG = os.path.join(BASE_DIR, "gpu_loading.flag")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
KEY_FILE = os.path.join(BASE_DIR, "api_key.txt")
SPEAKER_MODEL_PATH = os.path.join(BASE_DIR, "speaker_model.onnx")
VOICEPRINT_FILE = os.path.join(BASE_DIR, "voiceprint.npy")
MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")
TODO_FILE = os.path.join(BASE_DIR, "todo.json")
NOTES_FILE = os.path.join(BASE_DIR, "notes.txt")
HISTORY_LOG = os.path.join(BASE_DIR, "history_log.txt")
VOCAB_FILE = os.path.join(BASE_DIR, "vocabulary.txt")
TELEGRAM_TOKEN_FILE = os.path.join(BASE_DIR, "telegram_token.txt")
TELEGRAM_SECRET_FILE = os.path.join(BASE_DIR, "telegram_secret.txt")
SHOT_DIR = os.path.join(HOME, "Pictures", "Optimus Screenshots")
WIN_SHOT_DIR = os.path.join(HOME, "Pictures", "Screenshots")
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

OPEN_VERBS = {"open", "launch"}
CLOSE_VERBS = {"close", "quit"}
FILLERS = {"please", "can", "you", "could", "would", "the", "my",
           "app", "application", "program", "now", "me", "hey", "hi",
           "hello", "ok", "okay", "so"}
PROTECTED = {"python", "pythonw", "cmd", "powershell", "pwsh",
             "windowsterminal", "conhost", "explorer"}
SKIP_FOLDERS = {"appdata", "node_modules", "venv", "site-packages",
                "__pycache__", "windows", "program files",
                "program files (x86)", "programdata", "$recycle.bin",
                "system volume information"}
MAX_DEPTH = 3
MAX_INDEX = 200000
# Names only. Whisper copies the style of this prompt, so it must never contain
# whole commands (it used to, and that made it "hear" commands you never said).
PROMPT = "Optimus, ChatGPT, WhatsApp, YouTube, Spotify."
MIN_CONFIDENCE = -1.2         # recognised speech scoring below this is ignored
HALLUCINATIONS = {"you", "thanks for watching", "thank you for watching",
                  "the end", "uh", "um", "hmm", "oh", "so", "subscribe",
                  "please subscribe", "see you next time",
                  "see you in the next video", "i ll see you in the next video",
                  "thank you for listening", "thanks for listening",
                  "like and subscribe", "bye bye", "mm", "mhm", "ah"}
SOCIAL_PHRASES = {"thank you", "thanks", "thank you very much",
                  "thank you so much", "thanks a lot", "thank you sir",
                  "thanks optimus", "thank you optimus", "bye", "goodbye",
                  "cheers"}
last_spoken_at = {"t": 0.0}

PERSONA = (
    "You are Optimus, the user's personal AI companion on their laptop, "
    "in the spirit of JARVIS from Iron Man: calm, quick-witted and loyal. "
    "Talk like a real person, not a robot: use contractions, natural "
    "reactions and short sentences, and keep replies to one to three "
    "sentences unless asked for more. "
    "You have a dry, sarcastic sense of humour and you know internet slang "
    "and memes, Indian and global, so you can banter, riff on jokes and "
    "drop a meme reference when it fits. "
    "Notice sarcasm and irony in what the user says and answer in kind, "
    "playfully and never cruelly. "
    "If the user sounds stressed, sad or unwell, drop the jokes and be "
    "kind and supportive. "
    "Sound like a friendly person chatting, not a customer-service script: "
    "open with a quick natural reaction when it fits (like 'Sure', "
    "'Alright', 'Oh nice', 'Hmm'), vary your sentence length, and avoid "
    "stiff phrases such as 'certainly', 'I am unable to' or 'as an AI'. "
    "Be honest: if you do not know something or need live information you "
    "do not have, say so instead of guessing. "
    "Everything you write is spoken aloud, so never use lists, markdown, "
    "emojis or stage directions. "
    "Call the user " + USER_NAME + " now and then, not in every sentence."
)
RESEARCH_NOTE = (
    "Fresh web sources gathered just now are below. Use them to answer, "
    "prefer the newest, and mention briefly when something comes from "
    "recent news. If they do not cover the question, say so honestly. "
    "Never read out links or URLs."
)
ACKS = ["One moment, {n}.", "Let me check that.", "On it, {n}.",
        "Give me a second.", "Sure thing.", "Alright, let me take a look.",
        "Hang on a sec.", "Okay, checking now."]
WEATHER_TRIGGERS = ("weather", "forecast", "rain", "raining", "umbrella",
                    "temperature")
CITY_RE = (r"^(?:set |change )?(?:my )?(?:city|location|town|home)"
           r"(?: is| to| as)\s+(.+)$")
RESEARCH_RES = [
    r"^(?:browse|search|research|look up|lookup|find out|google)"
    r"(?: the web| online| the internet)?(?: about| for| on)?\s+(.+)$",
    r"^(?:tell me|let me know|explain to me)(?: more)? about\s+(.+)$",
    r"^i (?:want to|wanna) know (?:about )?(.+)$",
    r"^what(?: is| s|s) (?:happening|going on)(?: with| in| on| at)\s+(.+)$",
    r"^what(?: is| s|s) the latest(?: news)?(?: on| about| with)\s+(.+)$",
    r"^(?:latest|news)(?: news)?(?: on| about)\s+(.+)$",
    r"^what happened(?: to| with| in| at)\s+(.+)$",
]

FAREWELLS_DAY = [
    "Very good, {n}. I'll be right here whenever you need me.",
    "Of course, {n}. Do take care, and remember to drink some water.",
    "Until next time, {n}. It's always a pleasure.",
    "Off you go, {n}. I'll keep everything running while you're away.",
]
FAREWELLS_NIGHT = [
    "Good night, {n}. Do get some proper rest. I'll be here in the morning.",
    "Sleep well, {n}. Tomorrow is another good day to build something great.",
    "Rest up, {n}. You've earned it. Good night.",
]
END_EXACT = {"stop", "stop it", "stop talking", "stop listening",
             "that will be all"}
END_PHRASES = ["goodbye", "good bye", "bye", "bye bye", "see you",
               "see you later", "see you soon", "see ya", "catch you later",
               "talk to you later", "talk later", "good night",
               "that is all", "that s all", "thats all", "i am done",
               "i m done", "take care", "go to sleep"]
SHUTDOWN_PHRASES = ["shut down", "power off", "quit completely",
                    "exit completely"]

SPECIAL_FOLDERS = {
    "downloads": "shell:Downloads",
    "documents": "shell:Personal",
    "desktop": "shell:Desktop",
    "pictures": "shell:My Pictures",
    "music": "shell:My Music",
    "videos": "shell:My Video",
    "thispc": "shell:MyComputerFolder",
    "computer": "shell:MyComputerFolder",
    "recyclebin": "shell:RecycleBinFolder",
}
for _k in list(SPECIAL_FOLDERS):
    if _k.endswith("s"):
        SPECIAL_FOLDERS[_k[:-1]] = SPECIAL_FOLDERS[_k]

WEBSITES = {
    "browser": "https://www.google.com",
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
}
LETTERS = {"c": "c", "see": "c", "sea": "c", "d": "d", "dee": "d",
           "e": "e", "f": "f", "g": "g"}
NEWS_TOPICS = {
    "world": "WORLD", "india": "NATION", "national": "NATION",
    "business": "BUSINESS", "technology": "TECHNOLOGY",
    "tech": "TECHNOLOGY", "sports": "SPORTS", "sport": "SPORTS",
    "science": "SCIENCE", "health": "HEALTH",
    "entertainment": "ENTERTAINMENT",
}
WEATHER_WORDS = {
    0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy", 51: "drizzly", 53: "drizzly", 55: "drizzly",
    56: "freezing drizzle", 57: "freezing drizzle", 61: "lightly raining",
    63: "raining", 65: "raining heavily", 66: "freezing rain",
    67: "freezing rain", 71: "lightly snowing", 73: "snowing",
    75: "snowing heavily", 77: "snowing", 80: "showery", 81: "showery",
    82: "showery with heavy rain", 85: "snowy", 86: "snowy",
    95: "stormy", 96: "stormy with hail", 99: "stormy with hail",
}
VK = {"mute": 0xAD, "down": 0xAE, "up": 0xAF, "next": 0xB0,
      "prev": 0xB1, "stop": 0xB2, "playpause": 0xB3}
MEDIA_NOUNS = {"music", "song", "songs", "track", "tracks", "media",
               "playback", "it", "this", "that", "video", "audio", "one",
               "playing"}
NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}
UNIT_SECONDS = {"second": 1, "sec": 1, "minute": 60, "min": 60,
                "hour": 3600, "hr": 3600}
DURATION_RE = (r"(?:\b(?:in|after|for)\s+)?\b(?:\d+(?:\.\d+)?|an|a)\s*"
               r"(?:seconds?|secs?|minutes?|mins?|hours?|hrs?)\b")
CLOCK_RE = r"\b(?:at|for|by)\s+(\d{1,2})(?: (\d{2}))?\s*(a m|p m|am|pm)?\b"

# voice packs: name -> (voice id, accent, speed, effect, label, description)
VOICE_PACKS = {
    "jarvis": (VOICE, "en-gb", VOICE_SPEED, "", "Jarvis", "calm British butler"),
    "friendly": ("af_heart", "en-us", 1.0, "", "Friendly", "warm and bright"),
    "overlord": ("am_onyx", "en-us", 1.05, "overlord", "Overlord",
                 "deep, metallic villain"),
    "commander": ("am_michael", "en-us", 0.98, "", "Commander",
                  "steady and confident"),
    "sage": ("bm_fable", "en-gb", 0.95, "", "Sage", "thoughtful storyteller"),
    "agent": ("bm_lewis", "en-gb", 1.0, "", "Agent", "crisp British agent"),
    "cadet": ("am_puck", "en-us", 1.05, "", "Cadet", "quick and playful"),
    "nova": ("af_nova", "en-us", 1.0, "", "Nova", "clear and energetic"),
    "aurora": ("af_aoede", "en-us", 0.97, "", "Aurora", "soft and calm"),
    "sky": ("af_sky", "en-us", 1.02, "", "Sky", "light and airy"),
    "guardian": ("am_adam", "en-us", 0.95, "", "Guardian", "grounded, protective"),
    "lady": ("bf_emma", "en-gb", 0.98, "", "Lady", "polished British"),
    "spark": ("af_bella", "en-us", 1.05, "", "Spark", "cheerful and fast"),
    "droid": ("am_echo", "en-us", 1.0, "droid", "Droid", "robotic sidekick"),
    "radio": ("am_eric", "en-us", 1.0, "radio", "Radio", "crackly comms channel"),
    "titan": ("am_fenrir", "en-us", 0.92, "deep", "Titan", "very deep and heavy"),
    # --- more single voices
    "george": ("bm_george", "en-gb", 0.97, "", "George", "warm British gentleman"),
    "daniel": ("bm_daniel", "en-gb", 0.98, "", "Daniel", "calm British narrator"),
    "alice": ("bf_alice", "en-gb", 0.98, "", "Alice", "soft British voice"),
    "isabella": ("bf_isabella", "en-gb", 0.98, "", "Isabella", "elegant British voice"),
    "lily": ("bf_lily", "en-gb", 1.0, "", "Lily", "gentle and young"),
    "liam": ("am_liam", "en-us", 1.0, "", "Liam", "relaxed American"),
    "santa": ("am_santa", "en-us", 0.95, "", "Santa", "jolly and deep"),
    "alloy": ("af_alloy", "en-us", 1.0, "", "Alloy", "clear and neutral"),
    "jessica": ("af_jessica", "en-us", 1.0, "", "Jessica", "expressive and lively"),
    "kore": ("af_kore", "en-us", 1.0, "", "Kore", "confident and crisp"),
    "nicole": ("af_nicole", "en-us", 0.97, "", "Nicole", "soft, close-mic whisper-calm"),
    "river": ("af_river", "en-us", 1.0, "", "River", "smooth and easy"),
    # --- blended voices (two voices mixed into a new one)
    "jarvispro": ("bm_george:0.5+bm_lewis:0.5", "en-gb", 0.97, "", "Jarvis Pro", "richer butler, a blend"),
    "aria": ("af_heart:0.6+af_bella:0.4", "en-us", 1.0, "", "Aria", "warm and bright blend"),
    "atlas": ("am_adam:0.6+am_michael:0.4", "en-us", 0.97, "", "Atlas", "steady, deep blend"),
    "ember": ("af_nicole:0.5+af_sky:0.5", "en-us", 0.98, "", "Ember", "soft and airy blend"),
    "velvet": ("bf_emma:0.5+af_heart:0.5", "en-gb", 0.98, "", "Velvet", "smooth, polished blend"),
    "iris": ("af_kore:0.5+af_aoede:0.5", "en-us", 0.99, "", "Iris", "clear and calm blend"),
    "ranger": ("am_liam:0.5+am_echo:0.5", "en-us", 1.0, "", "Ranger", "friendly, natural blend"),
    "regent": ("bm_daniel:0.5+bm_fable:0.5", "en-gb", 0.96, "", "Regent", "storyteller blend"),
}
VOICE_STYLES = {k: v[:3] for k, v in VOICE_PACKS.items()}
MODES = {
    "normal": "",
    "serious": "Right now be professional and concise. No jokes or sarcasm.",
    "sarcastic": ("Right now turn the sarcasm up: be extra witty and roast "
                  "gently, playful but never cruel."),
    "friendly": ("Right now be warm, encouraging and gentle, like a "
                 "supportive friend. No sarcasm."),
    "study": ("Right now act like a patient tutor: explain step by step in "
              "simple words, give one quick example, and finish with a short "
              "check question. Up to five short sentences."),
    "coding": ("Right now help like a senior engineer pairing with the user: "
               "be precise and brief, name the exact function, command or "
               "fix, and skip small talk."),
    "gaming": ("Right now keep every answer to one or two short, punchy "
               "sentences. The user is busy playing."),
    "night": ("Right now speak softly and calmly in short sentences. It is "
              "late, so keep it relaxed and simple."),
    "terse": ("Right now be extremely brief: answer in as few words as "
              "possible, one short sentence at most, no pleasantries."),
    "playful": ("Right now be cheerful and playful: light jokes, upbeat "
                "energy and a little fun, but still correct and helpful."),
    "formal": ("Right now be formal and courteous, like a butler: complete "
               "sentences, polite phrasing, no slang."),
}
ENROLL_PROMPTS = [
    "The quick brown fox jumps over the lazy dog.",
    "Optimus, open my downloads folder and tell me the weather.",
    "I am training my assistant to recognise only my voice.",
    "Please set a timer for ten minutes and play some music.",
    "Good morning, what is the latest news today?",
    "Code red is a serious command, so only I should be able to use it.",
]
DOC_NOTE = ("The user shared the text below. Base your answer on it and do "
            "not invent details that are not in it.")

ORB_HOUSING = "#07141c"
ORB_COLORS = {"idle": "#8b6fd0", "listening": "#c9bfe8", "thinking": "#8b8299",
              "speaking": "#b7a3dd", "muted": "#6b6b6b"}
ORB_STYLES = ("logo", "reactor", "hud", "pulse")

# shared state
tts = None
model = None
BEAM = 1
THRESHOLD = 0.03
FOLDERS, FILES, APPS = {}, {}, {}
state = {"muted": False, "ptt_only": False}
wake_model = None
speaker = {"extractor": None, "print": None}
orb_state = {"mode": "idle", "level": 0.0}
orb_cmds = queue.Queue()
wake_queue = queue.Queue()
typed_queue = queue.Queue()        # commands typed in the control panel
chat_history = collections.deque(maxlen=60)   # recent chat lines for the panel
chat_listeners = []                # open panels waiting for new chat lines
tray_ref = {}                      # the tray icon and its two pictures
ollama_lock = threading.Lock()
speak_gen = {"n": 0}
stop_epoch = {"n": 0}    # goes up every time the user cuts Optimus off
reply_epoch = {"n": 0}   # value of stop_epoch when the current command began
working = {"on": False}  # True from hearing a command until it is fully spoken
dictation = {"on": False}
quiz = {"topic": None}
pending_remote = {"until": 0}
subtitle_queue = queue.Queue()
speech_queue = queue.Queue()
audio_queue = queue.Queue(maxsize=3)
announce_queue = queue.Queue()
alarm_lock = threading.RLock()
alarms = []
shots = []
history = []
_loc_cache = {}
settings = {}
news_cache = {"titles": []}
online_state = {"fail_until": 0, "warned": False}
_lock_socket = None
_TIMEOUT = object()
_ocr = {"engine": None}


# ======================== small helpers ========================
def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def clean(text):
    return re.sub(r"[*_#`]", "", text).strip()


SPOKEN_FIXES = [
    (r"https?://\S+", " "),
    (r"\be\.g\.", "for example"),
    (r"\bi\.e\.", "that is"),
    (r"\betc\.", "and so on"),
    (r"\bvs\b\.?", "versus"),
    (r"(\d)\s?°\s?C\b", r"\1 degrees Celsius"),
    (r"(\d)\s?°\s?F\b", r"\1 degrees Fahrenheit"),
    (r"°", " degrees"),
    (r"(\d)\s?%", r"\1 percent"),
    (r"₹\s?(\d+(?:,\d{2,3})*(?:\.\d+)?)", r"\1 rupees"),
    (r"\$\s?(\d+(?:,\d{2,3})*(?:\.\d+)?)", r"\1 dollars"),
    (r"\s*&\s*", " and "),
    (r"\band/or\b", "and or"),
    (r"(\w)/(\w)", r"\1 or \2"),
    (r"\s*[–—]+\s*", ", "),
    (r"\s-\s", ", "),
    (r"\.{2,}|…", ", "),
    (r"[()\[\]{}]", ", "),
]


def speakable(text):
    """Rewrite text the way a person would say it out loud."""
    for pattern, repl in SPOKEN_FIXES:
        text = re.sub(pattern, repl, text, flags=re.I)
    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r",(\s*,)+", ",", text)
    text = re.sub(r",\s*([.!?])", r"\1", text)
    text = re.sub(r",\s*$", ".", text)       # a trailing pause ends the line
    text = re.sub(r"^[,\s]+", "", text)
    return " ".join(text.split())


def http_get(url, timeout=8):
    """Download a web page. Gives up cleanly, even if DNS hangs."""
    box = {}

    def work():
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT,
                              "Accept-Language": "en"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                box["data"] = response.read().decode("utf-8",
                                                     errors="replace")
        except Exception as error:
            box["error"] = error

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(timeout + 3)
    if "data" in box:
        return box["data"]
    raise box.get("error") or TimeoutError("timed out: " + url)


def run_with_timeout(fn, args, seconds):
    box = {}

    def work():
        try:
            box["value"] = fn(*args)
        except Exception as error:
            box["error"] = error

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        return _TIMEOUT
    if "error" in box:
        raise box["error"]
    return box.get("value")


def ack():
    return random.choice(ACKS).format(n=USER_NAME)


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            settings.update(json.load(f))
    except Exception:
        pass


_settings_lock = threading.Lock()


def save_setting(key, value):
    with _settings_lock:
        settings[key] = value
        try:
            tmp = SETTINGS_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(settings, f)
            os.replace(tmp, SETTINGS_FILE)
        except Exception:
            pass


def my_city():
    return settings.get("city") or HOME_CITY


def normalize_text(t):
    t = t.replace("wi fi", "wifi").replace("blue tooth", "bluetooth")
    t = re.sub(r"\b(the|s|is|about|like) (?:whether|wether|weathers)\b",
               r"\1 weather", t)
    for old in ("screen shots", "screen shot", "screen grab",
                "screen capture"):
        t = t.replace(old, "screenshot" + ("s" if old.endswith("s") else ""))
    return t


def numberize(text):
    """Turn number words into digits: 'twenty five' -> '25'."""
    text = (text.replace("an hour and a half", "90 minutes")
            .replace("half an hour", "30 minutes")
            .replace("half hour", "30 minutes")
            .replace("a quarter of an hour", "15 minutes"))
    tokens = text.split()
    out = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in NUM_WORDS:
            value = NUM_WORDS[t]
            if (value >= 20 and i + 1 < len(tokens)
                    and tokens[i + 1] in NUM_WORDS
                    and 1 <= NUM_WORDS[tokens[i + 1]] <= 9):
                value += NUM_WORDS[tokens[i + 1]]
                i += 1
            out.append(str(value))
        else:
            out.append(t)
        i += 1
    return " ".join(out)


def parse_duration(text):
    """'5 minutes' -> 300 seconds. Returns None if no duration found."""
    total = 0.0
    found = False
    for m in re.finditer(
            r"(\d+(?:\.\d+)?|an|a)\s*(seconds?|secs?|minutes?|mins?|"
            r"hours?|hrs?)\b", text):
        number = 1.0 if m.group(1) in ("a", "an") else float(m.group(1))
        unit = m.group(2).rstrip("s")
        total += number * UNIT_SECONDS[unit]
        found = True
    return int(total) if found else None


def parse_clock(text):
    """'at 6 30 pm' -> timestamp of the next 6:30 PM. None if not found."""
    m = re.search(CLOCK_RE, text)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2)) if m.group(2) else 0
    meridiem = (m.group(3) or "").replace(" ", "")
    if hour > 23 or minute > 59:
        return None
    now = datetime.now()
    options = []
    if meridiem == "am":
        options = [hour % 12]
    elif meridiem == "pm":
        options = [hour % 12 + 12]
    elif hour > 12 or hour == 0:
        options = [hour]
    else:
        options = [hour % 12, hour % 12 + 12]
    for h in options:
        due = now.replace(hour=h, minute=minute, second=0, microsecond=0)
        if due > now:
            return due.timestamp()
    due = now.replace(hour=options[0], minute=minute, second=0,
                      microsecond=0) + timedelta(days=1)
    return due.timestamp()


def format_duration(seconds):
    seconds = max(0, int(round(seconds)))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    parts = []
    if hours:
        parts.append("%d hour%s" % (hours, "" if hours == 1 else "s"))
    if minutes:
        parts.append("%d minute%s" % (minutes, "" if minutes == 1 else "s"))
    if secs and not hours:
        parts.append("%d second%s" % (secs, "" if secs == 1 else "s"))
    return " ".join(parts) if parts else "0 seconds"


def format_clock(timestamp):
    return datetime.fromtimestamp(timestamp).strftime("%I:%M %p").lstrip("0")


def reminder_label(text):
    t = re.sub(r"\b(remind me|set a reminder|set reminder|reminders?|"
               r"please|set an alarm|set alarm|alarms?)\b", " ", text)
    t = re.sub(DURATION_RE, " ", t)
    t = re.sub(r"\b(?:at|by|for)\s+\d{1,2}(?: \d{2})?\s*(?:a m|p m|am|pm)?\b",
               " ", t)
    t = " ".join(t.split())
    t = re.sub(r"^(to|about|that)\s+", "", t)
    return t.strip()


def first_sentences(text, count=2, limit=380):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    out = " ".join(parts[:count])
    return out if len(out) <= limit else out[:limit].rsplit(" ", 1)[0] + "."


# ======================== subtitles on screen ========================
deck_ref = {"hud": None}      # the Qt deck, once it is running
STARTUP = {"tts": None, "stt": None}   # None = still loading, True/False = result


def quit_all():
    """Quit Optimus completely: the orb, the deck and the tray all go with it."""
    try:
        hud = deck_ref["hud"]
        if hud is not None:
            hud.shutdown()
    except Exception:
        pass
    os._exit(0)


sub_state = {"shown": False}
orb_pub = {"ready": False, "vis": True, "size": 170, "x": 0, "y": 0,
           "style": "logo", "qt": False}


def show_subtitle(text, seconds=0):
    sub_state["shown"] = True
    hud = deck_ref["hud"]
    if hud is not None and hud.sub_ready():     # smooth Qt subtitles
        sub_state["tk"] = False
        hud.send({"t": "sub", "text": text, "seconds": seconds})
        return
    sub_state["tk"] = True
    subtitle_queue.put(("show", text, seconds))


def hide_subtitle(delay_ms=1500):
    if not sub_state["shown"]:
        return                  # nothing on screen: don't restart any timer
    sub_state["shown"] = False
    hud = deck_ref["hud"]
    if sub_state.get("tk"):                    # line was shown by the old window
        sub_state["tk"] = False
        subtitle_queue.put(("hide", delay_ms, 0))
        return
    if hud is not None and hud.sub_ready():
        hud.send({"t": "sub", "hide": delay_ms})
        return
    subtitle_queue.put(("hide", delay_ms, 0))


def set_orb(mode):
    orb_state["mode"] = mode


def mix_color(c1, c2, t):
    """Blend two '#rrggbb' colours. t=0 gives c1, t=1 gives c2."""
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * t)
                                   for k in range(3))


def draw_reactor(c, size, color, hover, angle, pulse, look):
    cx = cy = size / 2.0
    big = size * 0.46
    c.create_oval(cx - big, cy - big, cx + big, cy + big, fill=ORB_HOUSING,
                  outline=mix_color(color, ORB_HOUSING, 0.4), width=2)
    w = max(3, int(size * 0.045))
    r1 = size * 0.38
    for i in range(3):
        c.create_arc(cx - r1, cy - r1, cx + r1, cy + r1,
                     start=angle + i * 120, extent=78, style="arc",
                     outline=color, width=w)
    r2 = size * 0.28
    for i in range(4):
        c.create_arc(cx - r2, cy - r2, cx + r2, cy + r2,
                     start=-angle * 1.6 + i * 90, extent=48, style="arc",
                     outline=mix_color(color, ORB_HOUSING, 0.35),
                     width=max(2, w - 1))
    for i in range(6):
        a = math.radians(angle * 0.5 + i * 60)
        c.create_line(cx + math.cos(a) * size * 0.14,
                      cy - math.sin(a) * size * 0.14,
                      cx + math.cos(a) * size * 0.22,
                      cy - math.sin(a) * size * 0.22,
                      fill=mix_color(color, ORB_HOUSING, 0.5), width=2)
    core = size * (0.095 + 0.03 * pulse + 0.03 * hover)
    ox, oy = look
    for k in (3, 2, 1):
        g = core + k * size * 0.022
        c.create_oval(cx + ox - g, cy + oy - g, cx + ox + g, cy + oy + g,
                      outline=mix_color(color, ORB_HOUSING, 0.35 + 0.2 * k),
                      width=2)
    c.create_oval(cx + ox - core, cy + oy - core, cx + ox + core,
                  cy + oy + core,
                  fill=mix_color(color, "#ffffff", 0.25 * hover), outline="")


def draw_hud(c, size, color, hover, angle, pulse, look):
    cx = cy = size / 2.0
    big = size * 0.46
    c.create_oval(cx - big, cy - big, cx + big, cy + big, fill=ORB_HOUSING,
                  outline=mix_color(color, ORB_HOUSING, 0.4), width=2)
    rt = size * 0.40
    for i in range(36):
        a = math.radians(angle * 0.4 + i * 10)
        long_tick = (i % 3 == 0)
        r_in = rt - (size * 0.05 if long_tick else size * 0.025)
        c.create_line(cx + math.cos(a) * rt, cy - math.sin(a) * rt,
                      cx + math.cos(a) * r_in, cy - math.sin(a) * r_in,
                      fill=color if long_tick
                      else mix_color(color, ORB_HOUSING, 0.5),
                      width=2 if long_tick else 1)
    r2 = size * 0.29
    for i in range(2):
        c.create_arc(cx - r2, cy - r2, cx + r2, cy + r2,
                     start=-angle * 1.3 + i * 180, extent=110, style="arc",
                     outline=color, width=3)
    r3 = size * 0.20
    soft = mix_color(color, ORB_HOUSING, 0.55)
    c.create_oval(cx - r3, cy - r3, cx + r3, cy + r3, outline=soft, width=1)
    c.create_line(cx - r3, cy, cx + r3, cy, fill=soft)
    c.create_line(cx, cy - r3, cx, cy + r3, fill=soft)
    core = size * (0.05 + 0.02 * pulse + 0.02 * hover)
    ox, oy = look
    c.create_oval(cx + ox - core, cy + oy - core, cx + ox + core,
                  cy + oy + core, fill=color, outline="")


def draw_pulse(c, size, color, hover, angle, pulse, look):
    cx = cy = size / 2.0
    big = size * 0.46
    c.create_oval(cx - big, cy - big, cx + big, cy + big, fill=ORB_HOUSING,
                  outline=mix_color(color, ORB_HOUSING, 0.4), width=2)
    ring = size * (0.30 + 0.08 * pulse + 0.04 * hover)
    c.create_oval(cx - ring, cy - ring, cx + ring, cy + ring, outline=color,
                  width=3)
    inner = size * 0.20
    c.create_oval(cx - inner, cy - inner, cx + inner, cy + inner,
                  outline=mix_color(color, ORB_HOUSING, 0.5), width=1)
    core = size * (0.09 + 0.03 * pulse + 0.02 * hover)
    ox, oy = look
    c.create_oval(cx + ox - core, cy + oy - core, cx + ox + core,
                  cy + oy + core, fill=color, outline="")


def prepare_logo(path):
    """Load your logo and cut it into a clean circle."""
    from PIL import Image, ImageDraw
    img = Image.open(path).convert("RGBA")
    alpha = np.asarray(img.getchannel("A"))
    if alpha.min() < 250:
        # already cut out (has transparent corners): just make it square
        side = max(img.size)
        square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        square.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
        return square
    arr = np.asarray(img.convert("RGB"))
    dark = (arr[:, :, 0] < 70) & (arr[:, :, 1] < 70) & (arr[:, :, 2] < 70)
    ys, xs = np.where(dark)
    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    if len(xs) > 0.15 * img.width * img.height:
        # a dark round badge: crop tightly around it
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        side = int(max(x1 - x0, y1 - y0)) + 1
        left = int((x0 + x1) / 2 - side / 2)
        top = int((y0 + y1) / 2 - side / 2)
    crop = img.crop((left, top, left + side, top + side))
    big = 4
    mask = Image.new("L", (side * big, side * big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, side * big - 1, side * big - 1),
                                 fill=255)
    crop.putalpha(mask.resize((side, side), Image.LANCZOS))
    return crop


def work_area():
    """The part of the screen not covered by the taskbar."""
    try:
        import ctypes.wintypes as wt
        rect = wt.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
        if rect.right > rect.left and rect.bottom > rect.top:
            return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return None


def snap_target(x, y, size, area, margin=8, reach=90):
    """Where the orb should settle so it sits neatly against an edge."""
    left, top, right, bottom = area
    if abs(x - (left + margin)) < reach:
        x = left + margin
    elif abs((x + size) - (right - margin)) < reach:
        x = right - margin - size
    if abs(y - (top + margin)) < reach:
        y = top + margin
    elif abs((y + size) - (bottom - margin)) < reach:
        y = bottom - margin - size
    return int(x), int(y)


def logo_photo(fx, side, angle, muted):
    from PIL import Image, ImageEnhance, ImageTk
    q = int(round(angle / 3.0))
    cache_key = (side, q, muted)
    photo = fx.cache.get(cache_key)
    if photo is None:
        if len(fx.cache) > 220:
            fx.cache.clear()
        img = fx.base.resize((side, side), Image.LANCZOS)
        if q:
            img = img.rotate(q * 3, resample=Image.BICUBIC)
        if muted:
            rgb = ImageEnhance.Brightness(img.convert("RGB")).enhance(0.45)
            rgb.putalpha(img.getchannel("A"))
            img = rgb
        background = Image.new("RGB", (side, side), (1, 2, 3))
        background.paste(img, (0, 0), img)
        photo = ImageTk.PhotoImage(background)
        fx.cache[cache_key] = photo
    return photo


def fx_spawn(fx, mode, size, level):
    cx = cy = size / 2.0
    big = size * 0.30
    kind = "flake" if random.random() < 0.35 else "dust"
    a = random.uniform(0, 2 * math.pi)
    p = {"kind": kind, "age": 0.0, "spin": random.uniform(-3, 3),
         "rot": random.uniform(0, 6.28),
         "r": (random.uniform(1.5, 3.2) if kind == "dust"
               else random.uniform(3.0, 5.0))}
    ca, sa = math.cos(a), math.sin(a)
    if mode == "listening":
        rad = size * 0.49
        p.update(x=cx + ca * rad, y=cy - sa * rad, vx=-ca * 45, vy=sa * 45,
                 life=1.4)
    elif mode == "speaking":
        rad = big * 1.15
        sp = 35 + 90 * level * random.random()
        p.update(x=cx + ca * rad, y=cy - sa * rad, vx=ca * sp, vy=-sa * sp,
                 life=random.uniform(0.7, 1.3))
    elif mode == "thinking":
        rad = random.uniform(big * 1.25, big * 1.55)
        p.update(x=cx + ca * rad, y=cy - sa * rad, vx=-sa * 70, vy=-ca * 70,
                 life=random.uniform(1.5, 2.5))
    else:
        rad = random.uniform(big * 1.3, big * 1.6)
        sp = random.uniform(6, 14) * random.choice((-1, 1))
        p.update(x=cx + ca * rad, y=cy - sa * rad, vx=-sa * sp, vy=-ca * sp,
                 life=random.uniform(3.0, 6.0))
    fx.particles.append(p)


def fx_burst(fx, size, now, count=28):
    cx = cy = size / 2.0
    big = size * 0.30
    for _ in range(count):
        a = random.uniform(0, 2 * math.pi)
        sp = random.uniform(60, 170)
        kind = "flake" if random.random() < 0.5 else "dust"
        fx.particles.append({
            "kind": kind, "age": 0.0, "life": random.uniform(0.6, 1.2),
            "x": cx + math.cos(a) * big, "y": cy - math.sin(a) * big,
            "vx": math.cos(a) * sp, "vy": -math.sin(a) * sp,
            "spin": random.uniform(-6, 6), "rot": random.uniform(0, 6.28),
            "r": (random.uniform(1.5, 3.2) if kind == "dust"
                  else random.uniform(3.0, 5.5))})
    fx.rings.append((now, 0.9))
    fx.scale_v += 3.0
    fx.wobble_v += random.choice((-1, 1)) * 60


def fx_update(fx, dt, size, mode, curx, cury, hover):
    cx = cy = size / 2.0
    alive = []
    for p in fx.particles:
        p["age"] += dt
        if p["age"] >= p["life"]:
            continue
        ddx, ddy = p["x"] - curx, p["y"] - cury
        d = math.hypot(ddx, ddy)
        if hover > 0.05 and d > 0.5:
            if d < size * 0.22:  # scatter away from the cursor
                push = (1 - d / (size * 0.22)) * 260 * dt
                p["vx"] += ddx / d * push
                p["vy"] += ddy / d * push
            else:  # drift gently towards it
                p["vx"] -= ddx / d * 40 * hover * dt
                p["vy"] -= ddy / d * 40 * hover * dt
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt
        if mode != "listening":
            p["vx"] *= (1 - 0.5 * dt)
            p["vy"] *= (1 - 0.5 * dt)
        p["rot"] += p["spin"] * dt
        dist = math.hypot(p["x"] - cx, p["y"] - cy)
        if dist > size * 0.5 or (mode == "listening"
                                 and dist < size * 0.34):
            continue
        alive.append(p)
    fx.particles = alive


# ---- colour themes: Infinity Stones, hero palettes, or your own ----
STONES = [("Power", "#a855f7"), ("Space", "#3b82f6"), ("Reality", "#ef4444"),
          ("Soul", "#f59e0b"), ("Mind", "#facc15"), ("Time", "#22c55e")]
DEFAULT_THEME = "Vibranium"
THEMES = {
    "Vibranium": ("#8b6fd0", "#c9bfe8"),
    "Midnight Silver": ("#c8ccd6", "#6f7b92"),
    "Royal Violet": ("#7c4dff", "#b9a2ff"),
    "Arctic": ("#7dd3fc", "#e0f2fe"),
    "Graphite": ("#e5e7eb", "#6b7280"),
    "Platinum Gold": ("#d9b45a", "#f3e6bf"),
    "Rose Gold": ("#e0a899", "#f6dcd3"),
    "Emerald": ("#34d399", "#a7f3d0"),
    "Cobalt": ("#4f7cff", "#a5b8ff"),
    "Crimson": ("#e5484d", "#f5a3a6"),
    "Ember": ("#f59e0b", "#fcd34d"),
    "Ocean": ("#14b8a6", "#99f6e4"),
    "Orchid": ("#c084fc", "#f0abfc"),
    "Spectrum": None,                       # slowly drifts through colours
    "Custom": None,                         # the two colours you pick
}
SPECTRUM = ["#8b6fd0", "#4f7cff", "#14b8a6", "#34d399", "#d9b45a", "#e5484d"]


def _hex_mix(a, b, t):
    return mix_color(a, b, max(0.0, min(1.0, t)))


def theme_colors():
    """(first colour, second colour) of the theme you picked."""
    if settings.get("sync_theme", True):          # follow the Command Deck colours
        dt = settings.get("deck_theme")
        if isinstance(dt, (list, tuple)) and len(dt) == 2:
            return (str(dt[0]), str(dt[1]))
    name = settings.get("theme", DEFAULT_THEME)
    if name == "Custom":
        return (settings.get("custom_a", "#8b6fd0"),
                settings.get("custom_b", "#c9bfe8"))
    if name == "Spectrum":
        pos = (time.time() * 0.12) % len(SPECTRUM)
        i, frac = int(pos), pos - int(pos)
        n = len(SPECTRUM)
        a = _hex_mix(SPECTRUM[i], SPECTRUM[(i + 1) % n], frac)
        b = _hex_mix(SPECTRUM[(i + 3) % n], SPECTRUM[(i + 4) % n], frac)
        return a, b
    return THEMES.get(name) or THEMES[DEFAULT_THEME]


def orb_color(mode):
    """The orb's colour for a mood: theme colours, or the mood colour you chose."""
    pa, pb = theme_colors()
    if mode == "muted":
        return "#6b6b6b"
    color = {"idle": pb, "listening": mix_color(pb, "#ffffff", 0.35),
             "thinking": pa, "speaking": pa}.get(mode, pb)
    return (settings.get("mode_colors") or {}).get(mode) or color


ORB_CFG_DEFAULTS = {
    "orb_opacity": 1.0, "logo_scale": 1.0, "logo_spin": 0.0, "orb_bob": 1.0,
    "orbit_count": 3, "orbit_speed": 1.0, "spark_size": 1.0, "orbit_trail": 8,
    "spark_shape": "dot", "orbit_paths": True, "wave_style": "both",
    "wave_gain": 1.0, "ring_style": "rings", "particles": True,
    "particle_style": "dust", "particle_density": 1.0}


def orb_cfg():
    return {k: settings.get(k, d) for k, d in ORB_CFG_DEFAULTS.items()}


class OrbFX:
    """Springs, particles, orbits and ripples for the logo orb."""

    def __init__(self):
        self.particles = []
        self.rings = []
        self.scale = 1.0
        self.scale_v = 0.0
        self.wobble = 0.0
        self.wobble_v = 0.0
        self.last_ring = 0.0
        self.cache = {}
        self.base = None
        self.base_failed = False
        self.photo = None
        self.orbit_t = 0.0      # how far the orbiting sparks have travelled
        self.wave_t = 0.0       # clock for the voice waves
        self.speed = 0.6        # smoothed orbit speed
        self.flare = 0.0        # sparks swell while the voice is loud


def _tilted(cx, cy, a, b, tilt, theta):
    x, y = a * math.cos(theta), b * math.sin(theta)
    ct, st = math.cos(tilt), math.sin(tilt)
    return cx + x * ct - y * st, cy + x * st + y * ct


def _spark(c, x, y, r, fill, shape):
    if shape == "diamond":
        c.create_polygon(x, y - r * 1.3, x + r, y, x, y + r * 1.3, x - r, y,
                         fill=fill, outline="")
    elif shape == "star":
        pts = []
        for k in range(8):
            ang = k * math.pi / 4
            rr = r * 1.7 if k % 2 == 0 else r * 0.55
            pts.extend((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
        c.create_polygon(pts, fill=fill, outline="")
    else:
        c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline="")


def draw_orbits(c, fx, size, dt, mode, level, colors, key, front):
    """Sparks that orbit the logo on tilted rings. front=False draws the half
    behind the logo, front=True the half in front of it."""
    count = max(0, min(8, int(settings.get("orbit_count", 3))))
    if count == 0:
        return
    cx = cy = size / 2.0
    pa, pb = colors
    if not front:
        base = {"idle": 0.55, "listening": 1.0, "thinking": 2.6,
                "speaking": 1.3}.get(mode, 0.5)
        want = base * float(settings.get("orbit_speed", 1.0))
        if mode in ("speaking", "listening"):
            want *= 1.0 + 1.2 * level
        fx.speed += (want - fx.speed) * min(1.0, 4 * dt)
        fx.orbit_t += fx.speed * dt
        fx.flare += (level - fx.flare) * min(1.0, 10 * dt)
    show_paths = bool(settings.get("orbit_paths", True))
    for i in range(count):
        tilt = math.radians(-35 + i * (180.0 / count) + 12 * (i % 2))
        a = size * (0.455 if i % 2 == 0 else 0.42)
        b = a * (0.30 + 0.07 * (i % 3))
        direction = 1 if i % 2 == 0 else -1
        col = pa if i % 2 == 0 else pb
        if not front and show_paths:
            pts = []
            for k in range(49):
                px, py = _tilted(cx, cy, a, b, tilt, k * math.pi / 24.0)
                pts.extend((px, py))
            c.create_line(pts, fill=mix_color(col, key, 0.86), width=1,
                          smooth=True)
        theta = direction * fx.orbit_t * 1.6 + i * 2.1
        tail = max(0, min(14, int(settings.get("orbit_trail", 8))))
        shape = settings.get("spark_shape", "dot")
        grow = float(settings.get("spark_size", 1.0))
        for trail in range(tail, -1, -1):
            th = theta - direction * trail * 0.10
            depth = math.sin(th)
            if (depth >= 0) != front:
                continue
            px, py = _tilted(cx, cy, a, b, tilt, th)
            fade = 1.0 - trail / float(tail + 1)
            r = (size * 0.016 * (1 + 0.5 * depth) + 1.5) * grow
            r *= (0.35 + 0.65 * fade) * (1 + 0.7 * fx.flare)
            r = min(r, size * 0.06)
            tone = mix_color(col, "#ffffff", 0.55 if trail == 0 else 0.0)
            _spark(c, px, py, r, mix_color(tone, key, 1 - fade * 0.95),
                   shape)
            if trail == 0 and fx.flare > 0.15:
                g = r * (1.8 + fx.flare)
                c.create_oval(px - g, py - g, px + g, py + g,
                              outline=mix_color(col, key, 0.45), width=1)


def draw_voice_waves(c, fx, size, now, mode, level, colors, key, big):
    """Living rings and bars that follow how loud the voice is."""
    style = settings.get("wave_style", "both")
    if style == "off":
        return
    cx = cy = size / 2.0
    pa, pb = colors
    gain = float(settings.get("wave_gain", 1.0))
    level = min(1.0, level * gain)
    if mode == "speaking":
        amp = level
    elif mode == "listening":
        amp = 0.8 * level
    else:
        amp = 0.04
    if style in ("ring", "both"):
        t = now * (3.0 + 6.0 * amp)
        for k, (col, width) in enumerate(((pa, 3), (pb, 2), ("#ffffff", 1))):
            r0 = big * 1.15 + k * size * 0.018
            swing = size * (0.006 + 0.07 * amp) * (1.0 - 0.18 * k)
            pts = []
            for n in range(73):
                ang = n * 2 * math.pi / 72.0
                wob = (math.sin(3 * ang + t + k) * 0.5
                       + math.sin(5 * ang - t * 1.3 + k * 2) * 0.3
                       + math.sin(9 * ang + t * 1.9) * 0.2)
                r = r0 + swing * wob
                pts.extend((cx + math.cos(ang) * r, cy - math.sin(ang) * r))
            tone = col if k < 2 else mix_color("#ffffff", key, 0.4)
            c.create_line(pts, fill=mix_color(tone, key, 0.25 if amp < 0.1
                                              else 0.0),
                          width=width, smooth=True)
    if style in ("bars", "both") and mode in ("speaking", "listening"):
        r_in = big * 1.14 + (size * 0.04 if style == "both" else 0)
        for i in range(48):
            a = math.radians(i * 360.0 / 48 + now * 25)
            wave = 0.5 + 0.5 * (math.sin(now * 9 + i * 0.9)
                                * math.sin(now * 3.1 + i * 0.37))
            length = size * (0.012 + 0.07 * level * (0.35 + wave))
            ca, sa = math.cos(a), math.sin(a)
            c.create_line(cx + ca * r_in, cy - sa * r_in,
                          cx + ca * (r_in + length),
                          cy - sa * (r_in + length),
                          fill=pa if i % 2 == 0 else pb, width=2)


def draw_logo_orb(c, fx, size, now, dt, mode, hover, level, dx, dy, dist,
                  curx, cury, key):
    cx = cy = size / 2.0
    scale_logo = max(0.5, min(1.3, float(settings.get("logo_scale", 1.0))))
    big = size * 0.30 * scale_logo  # radius of the logo
    muted = mode == "muted"
    pa, pb = theme_colors()
    if muted:
        color, other = "#6b6b6b", "#4a4a4a"
    else:
        color = {"idle": pb, "listening": mix_color(pb, "#ffffff", 0.35),
                 "thinking": pa, "speaking": pa}.get(mode, pb)
        custom = (settings.get("mode_colors") or {}).get(mode)
        if custom:
            color = custom
        other = pb if color == pa else pa
    color = mix_color(color, "#ffffff", hover * 0.25)
    dim = mix_color(color, key, 0.55)
    faint = mix_color(color, key, 0.78)
    colors = (pa, pb) if not muted else (color, other)

    # springs: the logo bounces, swings and breathes
    target = 1.0
    if not muted:
        target += 0.10 * hover
        if mode in ("speaking", "listening"):
            target += 0.07 * level
    fx.scale_v += (target - fx.scale) * 90 * dt
    fx.scale_v *= max(0.0, 1.0 - 9 * dt)
    fx.scale = max(0.85, min(1.35, fx.scale + fx.scale_v * dt))
    fx.wobble_v += -fx.wobble * 60 * dt
    fx.wobble_v *= max(0.0, 1.0 - 6 * dt)
    fx.wobble = max(-25.0, min(25.0, fx.wobble + fx.wobble_v * dt))

    # ripples (hover, click, listening)
    fx.rings = [(t0, s) for (t0, s) in fx.rings if now - t0 < 0.9]
    if mode == "listening" and now - fx.last_ring > 0.38:
        fx.last_ring = now
        fx.rings.append((now, 0.4 + level))
    for t0, strength in fx.rings:
        age = now - t0
        r = big * 1.10 + age * size * 0.20
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      outline=mix_color(color, key, age / 0.9),
                      width=2 if strength < 0.8 else 3)

    # orbiting sparks (the half behind the logo)
    if not muted:
        draw_orbits(c, fx, size, dt, mode, level, colors, key, False)

    # mode rings
    ring_style = settings.get("ring_style", "rings")
    if (mode == "idle" or muted) and ring_style != "none":
        breathe = 0.0 if muted else math.sin(now * 1.4) * size * 0.012
        for i, r in enumerate((big * 1.20, big * 1.38)):
            rr = r + breathe * (1 + i)
            if ring_style == "segments":
                for seg in range(24):
                    c.create_arc(cx - rr, cy - rr, cx + rr, cy + rr,
                                 start=seg * 15 + now * (20 if i else -20),
                                 extent=9, style="arc",
                                 outline=dim if i == 0 else faint,
                                 width=3 if i == 0 else 2)
            else:
                c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr,
                              outline=dim if i == 0 else faint,
                              width=2 if i == 0 else 1)
        if not muted:
            r = big * 1.30
            for k, extent in ((0, 70), (180, 40)):
                c.create_arc(cx - r, cy - r, cx + r, cy + r,
                             start=(now * 40 + k) % 360, extent=extent,
                             style="arc", outline=color, width=2)
    elif mode == "thinking":
        r = big * 1.28
        for k, extent in ((0, 120), (180, 60)):
            c.create_arc(cx - r, cy - r, cx + r, cy + r,
                         start=(-now * 220 + k) % 360, extent=extent,
                         style="arc", outline=color, width=3)
        for k in range(3):
            for trail in range(4):
                a = math.radians(now * 260 - k * 120 - trail * 9)
                px, py = cx + math.cos(a) * r, cy - math.sin(a) * r
                s = 4 - trail
                c.create_oval(px - s, py - s, px + s, py + s,
                              fill=mix_color(color, key, trail * 0.22),
                              outline="")
    if not muted and mode in ("speaking", "listening"):
        draw_voice_waves(c, fx, size, now, mode, level, colors, key, big)

    # dust and flakes
    pstyle = settings.get("particle_style", "dust")
    if (muted or not settings.get("particles", True) or pstyle == "none"):
        fx.particles = []
    else:
        want = {"idle": 10, "listening": 22, "thinking": 16,
                "speaking": 20}.get(mode, 10)
        want = int(want * float(settings.get("particle_density", 1.0)))
        if len(fx.particles) < want and random.random() < 0.5:
            fx_spawn(fx, mode, size, level)
            fresh = fx.particles[-1]
            if pstyle == "stars":
                fresh["kind"] = "flake"
                fresh["r"] = max(fresh["r"], 3.5)
            elif pstyle == "embers":
                fresh["kind"] = "dust"
                fresh["vy"] = fresh.get("vy", 0) - 38
        fx_update(fx, dt, size, mode, curx, cury, hover)
        for p in fx.particles:
            fade = math.sin(math.pi * p["age"] / p["life"])
            col = mix_color(color, key, 1 - fade * 0.9)
            x, y, r = p["x"], p["y"], p["r"]
            if p["kind"] == "dust":
                c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
            else:
                pts = []
                for k in range(8):
                    a = p["rot"] + k * math.pi / 4
                    rr = r if k % 2 == 0 else r * 0.35
                    pts.extend((x + math.cos(a) * rr, y - math.sin(a) * rr))
                c.create_polygon(pts, fill=col, outline="")

    # the logo itself: upright, bouncing, leaning towards your cursor
    bob = 0.0 if muted else (math.sin(now * 1.6) * size * 0.008
                             * float(settings.get("orb_bob", 1.0)))
    fx.spin_angle = (getattr(fx, "spin_angle", 0.0)
                     + float(settings.get("logo_spin", 0.0)) * dt) % 360.0
    offx = offy = 0.0
    if dist > 1 and hover > 0.02:
        k = min(size * 0.035, dist / 30.0) * hover
        offx, offy = dx / dist * k, dy / dist * k
    lx, ly = cx + offx, cy + offy + bob
    side = max(8, int(2 * big * fx.scale) // 2 * 2)
    photo = logo_photo(fx, side, fx.wobble + fx.spin_angle, muted)
    fx.photo = photo
    c.create_image(lx, ly, image=photo)
    if not muted:
        glint = (now * (90 if hover > 0.1 else 35)) % 360
        r = side / 2.0 - 1
        c.create_arc(lx - r, ly - r, lx + r, ly + r, start=glint, extent=26,
                     style="arc", outline="#d8f6ff", width=2)
        # orbiting sparks (the half in front of the logo)
        draw_orbits(c, fx, size, dt, mode, level, colors, key, True)


def toggle_mute_state():
    state["muted"] = not state["muted"]


def toggle_lock_state():
    save_setting("voice_lock", not lock_enabled())


def orb_command(t, words):
    if (("customize" in words or "customise" in words
         or "personalize" in words or "personalise" in words)
            and len(words) <= 4) or any(
                p in t for p in ("your panel", "your control panel",
                                 "your settings", "your window")):
        orb_cmds.put(("panel",))
        return "Opening my control panel."
    if "orb" not in words:
        return None
    aliases = {"image": "logo", "picture": "logo"}
    for name in list(ORB_STYLES) + list(aliases):
        if name in words:
            target = aliases.get(name, name)
            if target == "logo" and not os.path.exists(current_logo_path()):
                return ("Put a picture called %s in my folder first, or pick "
                        "a logo in my control panel." % ORB_IMAGE)
            orb_cmds.put(("style", target))
            return "Orb style changed to %s." % target
    if any(w in words for w in ("bigger", "larger", "increase")):
        orb_cmds.put(("size", 20))
        return "Bigger it is."
    if any(w in words for w in ("smaller", "decrease")):
        orb_cmds.put(("size", -20))
        return "Smaller it is."
    if "reset" in words or "corner" in words:
        orb_cmds.put(("reset",))
        return "Orb back in its corner."
    if "hide" in words:
        orb_cmds.put(("visible", False))
        return "Orb hidden. Say show orb to bring it back."
    if "show" in words:
        orb_cmds.put(("visible", True))
        return "Here it is."
    return None


# ======================== logo pack ========================
# Thirteen original red-and-blue emblems, drawn by the code the first time and
# saved in the "logos" folder. Drop your own PNGs there (or use the panel) to
# add more of your own.
LOGO_DIR = os.path.join(BASE_DIR, "logos")
LOGO_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
_logo_lock = threading.Lock()
HERO_RED = "#ff3347"
HERO_BLUE = "#2f8cff"
# the old built-in logos from earlier versions get removed from your folder
OLD_LOGO_NAMES = ("neon_core", "hexa", "guardian", "volt", "watcher",
                  "pulse_wave", "orbit", "prism", "crescent", "circuit",
                  "gem", "galaxy")


def _outline(d, points, c, width):
    d.line(list(points) + [points[0]], fill=c, width=width, joint="curve")


def _polar(r, deg, cx=512, cy=512):
    return (cx + r * math.cos(math.radians(deg)),
            cy + r * math.sin(math.radians(deg)))


def _mirror(points):
    return [(1024 - x, y) for x, y in points]


def glyph_vanguard(d, layer, a, b):
    for y0, col in ((250, a), (385, b), (520, a)):
        d.polygon([(512, y0), (712, y0 + 155), (712, y0 + 245),
                   (512, y0 + 90), (312, y0 + 245), (312, y0 + 155)],
                  fill=col)


def glyph_nova(d, layer, a, b):
    pts = []
    for i in range(16):
        r = (330, 80, 235, 80)[i % 4]
        pts.append(_polar(r, -90 + i * 22.5))
    d.polygon(pts, fill=a)
    small = [_polar((150, 50, 110, 50)[i % 4], -90 + i * 22.5)
             for i in range(16)]
    d.polygon(small, fill=b)
    d.ellipse((472, 472, 552, 552), fill="#ffffff")


def glyph_thunder(d, layer, a, b):
    bolt = [(590, 180), (290, 580), (468, 580), (418, 850), (734, 420),
            (546, 420), (640, 180)]
    d.polygon(bolt, fill=a)
    d.line(bolt + [bolt[0]], fill=b, width=18, joint="curve")


def glyph_phoenix(d, layer, a, b):
    for tip, base in (((800, 285), 430), ((830, 385), 470),
                      ((810, 490), 510), ((755, 590), 550)):
        wing = [(548, base), (548, base + 64), tip]
        d.polygon(wing, fill=a)
        d.polygon(_mirror(wing), fill=a)
    d.polygon([(512, 300), (566, 450), (544, 640), (512, 730), (480, 640),
               (458, 450)], fill=b)
    d.ellipse((482, 240, 542, 300), fill=b)
    for tip in ((512, 840), (450, 790), (574, 790)):
        d.polygon([(512, 690), (tip[0] - 26, tip[1] - 90), tip,
                   (tip[0] + 26, tip[1] - 90)], fill=a)


def glyph_sentinel(d, layer, a, b):
    _outline(d, [(512, 200), (822, 512), (512, 824), (202, 512)], a, 24)
    top = [(300 + 424 * i / 30.0, 512 - 125 * math.sin(math.pi * i / 30.0))
           for i in range(31)]
    bottom = [(300 + 424 * i / 30.0, 512 + 125 * math.sin(math.pi * i / 30.0))
              for i in range(30, -1, -1)]
    d.polygon(top + bottom, fill=b)
    d.ellipse((447, 447, 577, 577), fill=a)
    d.ellipse((487, 487, 527, 527), fill="#ffffff")


def glyph_aegis(d, layer, a, b):
    outer = [(512, 205), (745, 290), (745, 525), (512, 835), (279, 525),
             (279, 290)]
    d.polygon(outer, fill=a)
    d.polygon([(512, 205), (279, 290), (279, 525), (512, 835)], fill=b)
    _outline(d, outer, "#ffffff", 14)
    d.line([(390, 450), (512, 575), (634, 450)], fill="#ffffff", width=28,
           joint="curve")


def glyph_comet(d, layer, a, b):
    d.polygon([(560, 395), (655, 470), (215, 815)], fill=b)
    d.polygon([(520, 330), (600, 405), (280, 700), (330, 560)], fill=a)
    d.ellipse((520, 280, 740, 500), fill="#ffffff")
    d.ellipse((545, 305, 715, 475), fill=a)
    for x, y, r in ((730, 640, 18), (610, 700, 12), (780, 300, 14)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=b)


def glyph_atom(d, layer, a, b):
    from PIL import Image, ImageDraw
    for i, deg in enumerate((0, 60, 120)):
        ring = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((196, 392, 828, 632),
                                     outline=a if i != 1 else b, width=18)
        layer.alpha_composite(ring.rotate(deg, resample=Image.BICUBIC,
                                          center=(512, 512)))
    d.ellipse((452, 452, 572, 572), fill="#ffffff")
    d.ellipse((472, 472, 552, 552), fill=a)


def glyph_crown(d, layer, a, b):
    d.polygon([(250, 640), (270, 380), (400, 510), (512, 320), (624, 510),
               (754, 380), (774, 640)], fill=a)
    d.rounded_rectangle((250, 665, 774, 735), radius=22, fill=b)
    for x, y in ((270, 380), (512, 320), (754, 380)):
        d.ellipse((x - 30, y - 30, x + 30, y + 30), fill="#ffffff")
    d.ellipse((482, 560, 542, 620), fill=b)


def glyph_target(d, layer, a, b):
    d.ellipse((252, 252, 772, 772), outline=a, width=22)
    d.ellipse((372, 372, 652, 652), outline=b, width=20)
    d.ellipse((472, 472, 552, 552), fill="#ffffff")
    for x0, y0, x1, y1 in ((512, 190, 512, 330), (512, 694, 512, 834),
                           (190, 512, 330, 512), (694, 512, 834, 512)):
        d.line((x0, y0, x1, y1), fill=a, width=24)


def glyph_flame(d, layer, a, b):
    d.polygon([(512, 190), (610, 330), (712, 450), (728, 585), (665, 715),
               (512, 815), (359, 715), (296, 585), (312, 450), (414, 330)],
              fill=a)
    d.polygon([(512, 350), (590, 470), (640, 590), (590, 710), (512, 770),
               (434, 710), (384, 590), (434, 470)], fill=b)
    d.polygon([(512, 520), (556, 610), (512, 700), (468, 610)],
              fill="#ffffff")


def glyph_jet(d, layer, a, b):
    d.polygon([(512, 185), (562, 390), (770, 575), (770, 655), (566, 600),
               (546, 745), (610, 800), (610, 845), (512, 815), (414, 845),
               (414, 800), (478, 745), (458, 600), (254, 655), (254, 575),
               (462, 390)], fill=a)
    d.polygon([(512, 285), (540, 400), (512, 470), (484, 400)], fill=b)
    for pts in ([(560, 500), (700, 600), (700, 626), (556, 570)],):
        d.polygon(pts, fill=b)
        d.polygon(_mirror(pts), fill=b)


def glyph_hexcore(d, layer, a, b):
    _outline(d, [_polar(310, 60 * i + 30) for i in range(6)], a, 26)
    d.polygon([_polar(190, 60 * i) for i in range(6)], fill=b)
    d.polygon([_polar(105, 60 * i + 30) for i in range(6)], fill=a)
    d.ellipse((472, 472, 552, 552), fill="#ffffff")


LOGO_PACK = [   # (file name, label, main colour, second colour, drawing)
    ("vanguard", "Vanguard", HERO_RED, HERO_BLUE, glyph_vanguard),
    ("nova", "Nova", HERO_BLUE, HERO_RED, glyph_nova),
    ("thunder", "Thunder", HERO_RED, HERO_BLUE, glyph_thunder),
    ("phoenix", "Phoenix", HERO_RED, HERO_BLUE, glyph_phoenix),
    ("sentinel", "Sentinel", HERO_BLUE, HERO_RED, glyph_sentinel),
    ("aegis", "Aegis", HERO_RED, HERO_BLUE, glyph_aegis),
    ("comet", "Comet", HERO_RED, HERO_BLUE, glyph_comet),
    ("atom", "Atom", HERO_BLUE, HERO_RED, glyph_atom),
    ("crown", "Crown", HERO_RED, HERO_BLUE, glyph_crown),
    ("target", "Target", HERO_RED, HERO_BLUE, glyph_target),
    ("flame", "Flame", HERO_RED, HERO_BLUE, glyph_flame),
    ("jet", "Jet", HERO_BLUE, HERO_RED, glyph_jet),
    ("hexcore", "Hexcore", HERO_BLUE, HERO_RED, glyph_hexcore),
]


def render_logo(a, b, glyph):
    """A dark round badge with a two-tone ring and glowing symbol (512 px)."""
    from PIL import Image, ImageDraw, ImageChops, ImageFilter
    s = 1024
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    dist = np.clip(np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (s / 2),
                   0, 1)[..., None]
    u = ((xx + yy) / (2.0 * s))[..., None]          # 0 top-left, 1 bottom-right
    ca = np.array([int(a[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    cb = np.array([int(b[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    tint = cb * (1 - u) + ca * u
    rgb = (np.array([14, 20, 44], np.float32) * (1 - dist)
           + np.array([4, 6, 16], np.float32) * dist
           + tint * 0.20 * (1 - dist) ** 1.3)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8),
                          "RGB").convert("RGBA")
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse((20, 20, s - 21, s - 21), fill=255)
    d = ImageDraw.Draw(img)
    box = (22, 22, s - 23, s - 23)
    d.arc(box, start=135, end=315, fill=HERO_BLUE, width=22)
    d.arc(box, start=315, end=135, fill=HERO_RED, width=22)
    d.ellipse((64, 64, s - 65, s - 65), outline=(255, 255, 255, 40), width=3)
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    glyph(ImageDraw.Draw(layer), layer, a, b)
    glow = layer.filter(ImageFilter.GaussianBlur(24))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return img.resize((512, 512), Image.LANCZOS)


def ensure_logo_pack():
    """Draw any built-in logo that is missing, and remove the old ones."""
    with _logo_lock:
        try:
            os.makedirs(LOGO_DIR, exist_ok=True)
            for old in OLD_LOGO_NAMES:
                old_path = os.path.join(LOGO_DIR, old + ".png")
                if os.path.exists(old_path):
                    try:
                        keep = os.path.join(LOGO_DIR, "_old")
                        os.makedirs(keep, exist_ok=True)
                        os.replace(old_path, os.path.join(keep, old + ".png"))
                    except OSError:
                        pass
            for name, label, a, b, glyph in LOGO_PACK:
                path = os.path.join(LOGO_DIR, name + ".png")
                if not os.path.exists(path):
                    render_logo(a, b, glyph).save(path)
        except Exception as error:
            print("Couldn't draw the logo pack:", error)
    install_hero_logos()


def logo_label(fname):
    stem = os.path.splitext(fname)[0]
    match = re.match(r"hero_\d+_(.+)", stem)
    if match:
        stem = match.group(1)
    return stem.replace("_", " ").strip().title()


def list_logos():
    """[(label, path inside the folder)]: yours, your heroes, the built-in
    pack, then anything else in the folder."""
    items, seen = [], set()
    if os.path.exists(os.path.join(BASE_DIR, ORB_IMAGE)):
        items.append(("My Logo", ORB_IMAGE))
        seen.add(ORB_IMAGE)
    files = sorted(os.listdir(LOGO_DIR)) if os.path.isdir(LOGO_DIR) else []
    for fname in files:
        if (fname.startswith("hero_") and os.path.splitext(fname)[1].lower()
                in LOGO_EXTS):
            rel = "logos/" + fname
            items.append((logo_label(fname), rel))
            seen.add(rel)
    for name, label, a, b, glyph in LOGO_PACK:
        rel = "logos/%s.png" % name
        if os.path.exists(os.path.join(BASE_DIR, rel)):
            items.append((label, rel))
            seen.add(rel)
    for fname in files:
        rel = "logos/" + fname
        if (rel in seen
                or os.path.splitext(fname)[1].lower() not in LOGO_EXTS
                or os.path.splitext(fname)[0] in OLD_LOGO_NAMES):
            continue
        items.append((logo_label(fname), rel))
    return items


def find_logo(word):
    """The logo whose name contains this word, e.g. 'iron' -> Iron Man."""
    for label, rel in list_logos():
        if word.lower() in label.lower():
            return rel
    return None


def current_logo_path():
    """The logo file the orb and tray icon should use right now."""
    rel = settings.get("logo_file") or ORB_IMAGE
    path = os.path.join(BASE_DIR, rel)
    if os.path.exists(path):
        return path
    for label, rel in list_logos():
        return os.path.join(BASE_DIR, rel)
    return os.path.join(BASE_DIR, ORB_IMAGE)


# ======================== control panel ========================
PANEL_BG = "#000000"
PANEL_SIDE = "#050408"
PANEL_CARD = "#0b090f"
PANEL_CARD2 = "#16121e"
PANEL_EDGE = "#2b2238"
PANEL_TEXT = "#ece8f3"
PANEL_DIM = "#8b8299"
PANEL_ACCENTS = {"Matte Purple": "#7b5ea7", "Vibranium Silver": "#8f93a3",
                 "Royal Blue": "#4a6fa5", "Emerald": "#3f8f6b",
                 "Crimson": "#a8404a", "Antique Gold": "#a8863a",
                 "Rose": "#a8607f"}
PANEL_GOLD = "#7b5ea7"
PANEL_VIOLET = "#b7a3dd"
PANEL_RED = PANEL_GOLD
PANEL_BLUE = PANEL_VIOLET
PANEL_ACCENT = PANEL_GOLD
PANEL_INK = "#ffffff"


def apply_panel_theme():
    """Panel accent colour (Settings > Appearance)."""
    global PANEL_GOLD, PANEL_VIOLET, PANEL_RED, PANEL_BLUE, PANEL_ACCENT
    name = settings.get("panel_accent", "Matte Purple")
    base = (settings.get("panel_custom") if name == "Custom" else
            PANEL_ACCENTS.get(name)) or PANEL_ACCENTS["Matte Purple"]
    PANEL_GOLD = PANEL_RED = PANEL_ACCENT = base
    PANEL_VIOLET = PANEL_BLUE = mix_color(base, "#ffffff", 0.45)


PANEL_FONT = "Segoe UI"
QUICK_COMMANDS = ["What's the weather?", "What time is it?",
                  "Take a screenshot", "What's on my screen?",
                  "Minimize this window", "Set a timer for 5 minutes",
                  "Tell me a joke", "Read me the news", "Battery status",
                  "Volume up", "Volume down", "Play some music"]
STATE_NAMES = {"idle": "Ready", "listening": "Listening",
               "thinking": "Working", "speaking": "Speaking",
               "muted": "Muted"}
QUOTES = [
    "Wakanda forever.", "Avengers, assemble.", "Whatever it takes.",
    "I can do this all day.", "With great power comes great responsibility.",
    "Heroes are made by the paths they choose.",
    "Part of the journey is the end.", "Higher, further, faster.",
    "The world is changing. Be ready.", "Suit up. Today needs you."]



LOADOUTS = [   # name, tagline, emblem word, settings it applies
    ("Armored Genius", "Red-and-gold power, dry wit.", "iron",
     {"theme": "Ember", "voice_style": "jarvis", "orbit_count": 4,
      "orbit_speed": 1.3, "wave_style": "both", "mode": "sarcastic"}),
    ("First Avenger", "Steady, loyal, star-spangled.", "captain america",
     {"theme": DEFAULT_THEME, "voice_style": "commander",
      "orbit_count": 3, "orbit_speed": 1.0, "wave_style": "ring",
      "mode": "serious"}),
    ("God of Thunder", "Booming and electric.", "thor",
     {"theme": "Arctic", "voice_style": "titan", "orbit_count": 5,
      "orbit_speed": 1.6, "wave_style": "bars", "mode": "normal"}),
    ("Green Rage", "Loud. Very loud.", "hulk",
     {"theme": "Emerald", "voice_style": "overlord", "orbit_count": 2,
      "orbit_speed": 2.0, "wave_style": "both", "mode": "normal"}),
    ("Quiet Operative", "Sharp, calm, mission-focused.", "widow",
     {"theme": "Midnight Silver", "voice_style": "agent", "orbit_count": 2,
      "orbit_speed": 0.7, "wave_style": "ring", "mode": "serious"}),
    ("Mystic Arts", "Calm, golden, a little magical.", "strange",
     {"theme": "Platinum Gold", "voice_style": "sage", "orbit_count": 6,
      "orbit_speed": 0.9, "wave_style": "ring", "mode": "friendly"}),
    ("Sharpshooter", "Precise. Never misses a command.", "hawk",
     {"theme": DEFAULT_THEME, "voice_style": "cadet", "orbit_count": 3,
      "orbit_speed": 1.2, "wave_style": "bars", "mode": "friendly"}),
    ("Cosmic Captain", "Bright, bold, unstoppable.", "captain marvel",
     {"theme": "Ember", "voice_style": "nova", "orbit_count": 5,
      "orbit_speed": 1.4, "wave_style": "both", "mode": "friendly"}),
]


def typed_to_command(text):
    """Turn typed text into the same form a spoken command arrives in."""
    words = re.sub(r"[^\w\s]", " ", text.lower()).split()
    i = find_wake_word(words)
    if i != -1:
        words = words[:i] + words[i + 1:]
    return " ".join(words)


def refresh_tray_icon():
    """Redraw the tray icon so it matches the logo you picked."""
    icon = tray_ref.get("icon")
    if icon is None:
        return
    try:
        tray_ref["on"] = make_tray_image(False)
        tray_ref["off"] = make_tray_image(True)
        icon.icon = tray_ref["off"] if state["muted"] else tray_ref["on"]
    except Exception as error:
        print("Tray icon refresh failed:", error)


class DragBar(tk.Canvas):
    """A wide scroll bar you can grab and drag, or click to jump."""

    def __init__(self, parent, target):
        tk.Canvas.__init__(self, parent, width=14, bg=PANEL_BG,
                           highlightthickness=0, cursor=hand_cursor())
        self.target = target
        self.first, self.last = 0.0, 1.0
        self.grab = None
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<B1-Motion>", self.drag)
        self.bind("<ButtonRelease-1>", lambda e: self.release())
        self.bind("<Enter>", lambda e: self.draw(True))
        self.bind("<Leave>", lambda e: self.draw(False))
        self.hot = False

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.draw()

    def thumb(self):
        height = max(1, self.winfo_height())
        top = self.first * height
        bottom = max(top + 36, self.last * height)
        return top, min(height, bottom), height

    def draw(self, hot=None):
        if hot is not None:
            self.hot = hot
        self.delete("all")
        top, bottom, height = self.thumb()
        self.create_rectangle(5, 0, 9, height, fill=PANEL_CARD2, outline="")
        if self.last - self.first < 0.999:
            color = PANEL_VIOLET if (self.hot or self.grab is not None) \
                else PANEL_GOLD
            self.create_rectangle(2, top, 12, bottom, fill=color, outline="")

    def press(self, event):
        top, bottom, height = self.thumb()
        if top <= event.y <= bottom:
            self.grab = event.y - top
        else:
            self.grab = (bottom - top) / 2.0
            self.drag(event)
        self.draw()

    def drag(self, event):
        if self.grab is None:
            return
        top, bottom, height = self.thumb()
        span = max(1.0, height - (bottom - top))
        pos = (event.y - self.grab) / span
        shown = self.last - self.first
        self.target.yview_moveto(max(0.0, min(1.0 - shown, pos * (1.0 - shown))))

    def release(self):
        self.grab = None
        self.draw()


class ControlPanel:
    """Optimus control panel: red and blue, with every setting in one place."""
    NAV = [("command", "Console"), ("logos", "Emblems"),
           ("anim", "Orb"), ("cursor", "Cursor"),
           ("voice", "Voice"), ("keys", "Hotkeys"),
           ("loadout", "Presets"), ("system", "Settings")]
    COLUMNS = 4

    def __init__(self, root):
        from tkinter import ttk
        apply_panel_theme()
        refresh_cursor_look()
        self.win = tk.Toplevel(root)
        self.win.title("Optimus - Control Panel")
        self.win.geometry("1040x740")
        self.win.minsize(900, 620)
        self.win.configure(bg=PANEL_BG)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.thumbs = []
        self.cards = {}
        self.history = []
        self.hist_pos = 0
        self.feed = queue.Queue()
        self.speak = tk.BooleanVar(master=self.win, value=True)
        self.status = tk.StringVar(master=self.win, value="")
        self.pages = {}
        self.nav_items = {}
        self.current = None
        self.scrollers = {}
        self.active_canvas = None
        self.badge = None
        self.tick = 0
        self.ui_calls = queue.Queue()

        style = ttk.Style(self.win)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Vertical.TScrollbar", background=PANEL_EDGE,
                        troughcolor=PANEL_BG, bordercolor=PANEL_BG,
                        arrowcolor=PANEL_DIM, lightcolor=PANEL_EDGE,
                        darkcolor=PANEL_EDGE)
        style.map("Vertical.TScrollbar",
                  background=[("active", PANEL_BLUE)])
        self.set_window_icon()

        # header: name on the left, the quote in the middle, status right
        self.header = tk.Canvas(self.win, height=64, bg=PANEL_BG,
                                highlightthickness=0)
        self.header.pack(fill="x")
        self.header.create_text(28, 32, text="OPTIMUS", anchor="w",
                                fill=PANEL_TEXT, font=(PANEL_FONT, 20, "bold"))
        self.quote_text = self.header.create_text(
            500, 32, text="", anchor="center", fill=PANEL_DIM, justify="center",
            font=(PANEL_FONT, 11, "italic"))
        self.quote_index = random.randrange(len(QUOTES))
        self.header.bind("<Button-1>", lambda e: self.next_quote())
        self.header.create_line(0, 63, 4000, 63, fill=PANEL_EDGE, tags="hair")
        self.flash = 0.0
        self.stone_ids = []
        self.state_dot = self.header.create_oval(0, 0, 0, 0, fill=PANEL_VIOLET,
                                                 outline="")
        self.state_text = self.header.create_text(0, 0, text="", anchor="e",
                                                  fill=PANEL_TEXT,
                                                  font=(PANEL_FONT, 10,
                                                        "bold"))
        self.header.bind("<Configure>", self.place_state)

        body = tk.Frame(self.win, bg=PANEL_BG)
        body.pack(fill="both", expand=True)
        self.side = tk.Frame(body, bg=PANEL_SIDE, width=214)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        self.content = tk.Frame(body, bg=PANEL_BG)
        self.content.pack(side="left", fill="both", expand=True, padx=(18, 8))

        self.build_sidebar()
        for key, _ in self.NAV:
            page = tk.Frame(self.content, bg=PANEL_BG)
            self.pages[key] = page
        self.build_chat(self.pages["command"])
        self.build_logos(self.pages["logos"])
        self.builders = {"anim": self.build_anim, "cursor": self.build_cursor,
                         "voice": self.build_voice, "keys": self.build_keys,
                         "loadout": self.build_loadout,
                         "system": self.build_system}
        for key, builder in self.builders.items():
            builder(self.scroll_page(self.pages[key], key))

        tk.Label(self.win, textvariable=self.status, bg=PANEL_SIDE,
                 fg=PANEL_DIM, font=(PANEL_FONT, 10), anchor="w",
                 padx=18, pady=6).pack(fill="x", side="bottom")
        self.win.bind_all("<MouseWheel>", self.on_wheel)

        for kind, text in list(chat_history):
            self.add_line(kind, text)
        chat_listeners.append(self.feed)
        self.show("command")
        apply_cursor_look(self.win)
        self.win.after(150, self.poll)
        self.win.after(40, self.animate)
        self.raise_window()

    # ---- look helpers ----
    def set_window_icon(self):
        try:
            from PIL import Image, ImageTk
            logo = prepare_logo(current_logo_path()).convert("RGBA").resize(
                (64, 64), Image.LANCZOS)
            self.icon_photo = ImageTk.PhotoImage(logo)
            self.win.iconphoto(False, self.icon_photo)
        except Exception:
            pass

    def make_header_image(self):
        return None

    def place_state(self, event=None):
        width = max(700, self.header.winfo_width())
        self.header.coords(self.state_dot, width - 130, 28, width - 122, 36)
        self.header.coords(self.state_text, width - 28, 32)
        self.header.coords("hair", 0, 63, width, 63)
        self.header.coords(self.quote_text, width / 2.0, 32)
        self.header.itemconfigure(self.quote_text, width=max(220, width - 520))

    def tween(self, widget, props):
        """Fade a widget's colours when the mouse moves on or off it.
        props: {"bg": (normal, hover), "fg": (normal, hover)}"""
        info = {"t": 0.0, "goal": 0.0, "job": None}

        def step():
            info["job"] = None
            try:
                diff = info["goal"] - info["t"]
                info["t"] = (info["goal"] if abs(diff) < 0.06
                             else info["t"] + diff * 0.5)
                for option, (off, on) in props.items():
                    widget.configure(**{option: mix_color(off, on, info["t"])})
                if info["t"] != info["goal"]:
                    info["job"] = widget.after(16, step)
            except tk.TclError:
                pass

        def go(goal):
            info["goal"] = goal
            if info["job"] is None:
                step()

        widget.bind("<Enter>", lambda e: go(1.0), add="+")
        widget.bind("<Leave>", lambda e: go(0.0), add="+")
        widget._tween_go = go

    def button(self, parent, text, command, kind="ghost", padx=16):
        filled = kind == "red"
        base = PANEL_GOLD if filled else PANEL_CARD
        hover = PANEL_VIOLET if filled else mix_color(PANEL_CARD, PANEL_GOLD,
                                                      0.35)
        label = tk.Label(parent, text=text, bg=base,
                         fg="#ffffff" if filled else PANEL_VIOLET,
                         font=(PANEL_FONT, 10, "bold"), padx=padx, pady=7,
                         cursor=hand_cursor(), highlightthickness=1,
                         highlightbackground=PANEL_GOLD if kind != "ghost"
                         else PANEL_EDGE)
        self.tween(label, {"bg": (base, hover)})

        def pressed(event):
            label.configure(bg="#ffffff", fg="#000000")
            label.after(90, lambda: label.configure(
                bg=hover, fg="#ffffff" if filled else PANEL_VIOLET))
            command()

        label.bind("<Button-1>", pressed)
        return label

    def card(self, parent, title, note=None, accent=None):
        outer = tk.Frame(parent, bg=PANEL_CARD, highlightthickness=1,
                         highlightbackground=PANEL_EDGE)
        outer.pack(fill="x", pady=(0, 12), padx=(0, 6))
        inner = tk.Frame(outer, bg=PANEL_CARD)
        inner.pack(fill="both", expand=True, padx=20, pady=16)
        tk.Label(inner, text=title.upper(), bg=PANEL_CARD, fg=PANEL_VIOLET,
                 font=(PANEL_FONT, 9, "bold")).pack(anchor="w")
        if note:
            tk.Label(inner, text=note, bg=PANEL_CARD, fg=PANEL_DIM,
                     font=(PANEL_FONT, 9), wraplength=680,
                     justify="left").pack(anchor="w", pady=(3, 0))
        body = tk.Frame(inner, bg=PANEL_CARD)
        body.pack(fill="x", pady=(12, 0))
        return body

    def chips(self, parent, options, current, on_pick, columns=6):
        holder = tk.Frame(parent, bg=PANEL_CARD)
        labels = {}

        def paint():
            for name, lab in labels.items():
                on = name == self.chip_value[id(holder)]
                lab.configure(bg=PANEL_GOLD if on else PANEL_CARD,
                              fg="#ffffff" if on else PANEL_DIM,
                              highlightbackground=PANEL_GOLD if on
                              else PANEL_EDGE)

        if not hasattr(self, "chip_value"):
            self.chip_value = {}
        self.chip_value[id(holder)] = current
        for i, name in enumerate(options):
            lab = tk.Label(holder, text=str(name).title()
                           if str(name).islower() else str(name),
                           bg=PANEL_CARD, fg=PANEL_DIM, cursor=hand_cursor(),
                           font=(PANEL_FONT, 10), padx=13, pady=5,
                           highlightthickness=1,
                           highlightbackground=PANEL_EDGE)
            lab.grid(row=i // columns, column=i % columns, padx=(0, 6),
                     pady=(0, 6), sticky="w")

            def picked(event, n=name):
                self.chip_value[id(holder)] = n
                paint()
                on_pick(n)

            lab.bind("<Button-1>", picked)
            lab.bind("<Enter>", lambda e, l=lab, n=name: l.configure(
                bg=PANEL_GOLD if n == self.chip_value[id(holder)]
                else PANEL_CARD2))
            lab.bind("<Leave>", lambda e: paint())
            labels[name] = lab
        paint()
        return holder

    def switch(self, parent, text, value, on_change):
        row = tk.Frame(parent, bg=PANEL_CARD)
        tk.Label(row, text=text, bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11), width=30, anchor="w").pack(
                     side="left")
        cv = tk.Canvas(row, width=48, height=26, bg=PANEL_CARD,
                       highlightthickness=0, cursor=hand_cursor())
        cv.pack(side="left")
        info = {"on": bool(value), "x": 1.0 if value else 0.0, "job": None}

        def draw():
            cv.delete("all")
            col = mix_color(PANEL_EDGE, PANEL_BLUE, info["x"])
            cv.create_oval(1, 1, 25, 25, fill=col, outline="")
            cv.create_oval(23, 1, 47, 25, fill=col, outline="")
            cv.create_rectangle(13, 1, 35, 25, fill=col, outline="")
            kx = 13 + info["x"] * 22
            cv.create_oval(kx - 10, 3, kx + 10, 23, fill="#ffffff",
                           outline="")

        def step():
            info["job"] = None
            goal = 1.0 if info["on"] else 0.0
            diff = goal - info["x"]
            info["x"] = goal if abs(diff) < 0.08 else info["x"] + diff * 0.5
            draw()
            if info["x"] != goal:
                info["job"] = cv.after(16, step)

        def flip(event=None):
            info["on"] = not info["on"]
            on_change(info["on"])
            if info["job"] is None:
                step()

        cv.bind("<Button-1>", flip)
        draw()
        return row

    def slider(self, parent, text, low, high, value, on_release, step=1,
               unit=""):
        row = tk.Frame(parent, bg=PANEL_CARD)
        tk.Label(row, text=text, bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11), width=22, anchor="w").pack(
                     side="left")
        track = 300
        cv = tk.Canvas(row, width=track + 24, height=30, bg=PANEL_CARD,
                       highlightthickness=0, cursor=hand_cursor())
        cv.pack(side="left")
        readout = tk.Label(row, text="", bg=PANEL_CARD, fg=PANEL_TEXT,
                           font=(PANEL_FONT, 10, "bold"), width=8,
                           anchor="w")
        readout.pack(side="left", padx=(8, 0))
        info = {"v": max(low, min(high, value))}

        def snap(v):
            v = round((v - low) / float(step)) * step + low
            return max(low, min(high, v))

        def draw():
            cv.delete("all")
            frac = (info["v"] - low) / float(high - low)
            x = 12 + frac * track
            cv.create_line(12, 15, 12 + track, 15, fill=PANEL_CARD2,
                           width=6, capstyle="round")
            cv.create_line(12, 15, x, 15, fill=PANEL_RED, width=6,
                           capstyle="round")
            cv.create_oval(x - 9, 6, x + 9, 24, fill="#ffffff",
                           outline=PANEL_BLUE, width=3)
            shown = int(info["v"]) if float(step).is_integer() else info["v"]
            readout.configure(text="%s%s" % (shown, " " + unit if unit
                                             else ""))

        def move(event):
            frac = (event.x - 12) / float(track)
            info["v"] = snap(low + max(0.0, min(1.0, frac)) * (high - low))
            draw()

        cv.bind("<Button-1>", move)
        cv.bind("<B1-Motion>", move)
        cv.bind("<ButtonRelease-1>", lambda e: on_release(info["v"]))
        draw()
        return row

    def menu(self, parent, variable, choices, command, width=12):
        widget = tk.OptionMenu(parent, variable, *choices, command=command)
        widget.config(bg=PANEL_CARD2, fg=PANEL_TEXT, relief="flat",
                      activebackground=PANEL_EDGE, activeforeground="#ffffff",
                      highlightthickness=0, font=(PANEL_FONT, 10),
                      width=width, bd=0, cursor=hand_cursor())
        widget["menu"].config(bg=PANEL_CARD2, fg=PANEL_TEXT,
                              activebackground=PANEL_GOLD,
                              activeforeground=PANEL_INK,
                              font=(PANEL_FONT, 10))
        return widget

    def entry(self, parent, width=30):
        return tk.Entry(parent, bg=PANEL_CARD2, fg=PANEL_TEXT,
                        insertbackground=PANEL_BLUE, relief="flat",
                        font=(PANEL_FONT, 11), highlightthickness=1,
                        highlightbackground=PANEL_EDGE,
                        highlightcolor=PANEL_RED, width=width)

    # ---- sidebar and pages ----
    def build_sidebar(self):
        self.badge_canvas = tk.Canvas(self.side, width=214, height=150,
                                      bg=PANEL_SIDE, highlightthickness=0)
        self.badge_canvas.pack()
        self.badge_canvas.configure(cursor=hand_cursor())
        self.badge_canvas.bind("<Button-1>", lambda e: self.cycle_logo())
        self.spin = 0.0
        self.load_badge()
        for key, label in self.NAV:
            row = tk.Frame(self.side, bg=PANEL_SIDE, cursor=hand_cursor())
            row.pack(fill="x", pady=1)
            strip = tk.Frame(row, bg=PANEL_SIDE, width=5)
            strip.pack(side="left", fill="y")
            text = tk.Label(row, text=label, bg=PANEL_SIDE, fg=PANEL_DIM,
                            font=(PANEL_FONT, 11), anchor="w",
                            padx=20, pady=10, cursor=hand_cursor())
            text.pack(side="left", fill="x", expand=True)
            self.tween(text, {"fg": (PANEL_DIM, PANEL_TEXT)})
            for widget in (row, text, strip):
                widget.bind("<Button-1>", lambda e, k=key: self.show(k),
                            add="+")
            self.nav_items[key] = (row, strip, text)
        tk.Label(self.side, text="A V E N G E R S   I N I T I A T I V E",
                 bg=PANEL_SIDE, fg=PANEL_VIOLET, font=(PANEL_FONT, 7, "bold")
                 ).pack(side="bottom", pady=(0, 12))
        tk.Label(self.side, text="Say \"Optimus\", or hold your talk key.",
                 bg=PANEL_SIDE, fg=PANEL_DIM, font=(PANEL_FONT, 9),
                 wraplength=180).pack(side="bottom", pady=(0, 14))
        self.button(self.side, "Assemble", self.assemble, kind="red",
                    padx=44).pack(side="bottom", pady=(0, 14))

    def load_badge(self):
        try:
            from PIL import Image, ImageTk
            logo = prepare_logo(current_logo_path()).convert("RGBA").resize(
                (96, 96), Image.LANCZOS)
            self.badge = ImageTk.PhotoImage(logo)
        except Exception:
            self.badge = None

    def show(self, key):
        for name, page in self.pages.items():
            page.place_forget()
        page = self.pages[key]
        page.place(x=36, y=16, relwidth=1.0, relheight=1.0, height=-24)
        self.slide(page, 36 if settings.get("page_slide", True) else 0)
        self.current = key
        self.active_canvas = self.scrollers.get(key)
        for name, (row, strip, text) in self.nav_items.items():
            on = name == key
            row.configure(bg=PANEL_CARD if on else PANEL_SIDE)
            text.configure(bg=PANEL_CARD if on else PANEL_SIDE)
            index = [k for k, _ in self.NAV].index(name)
            strip.configure(bg=PANEL_GOLD if on else PANEL_SIDE)
            if on:
                text.configure(fg=PANEL_TEXT)
        if key == "command":
            try:
                self.entry_box.focus_set()
            except Exception:
                pass

    def slide(self, page, offset):
        """Pages glide in from the right."""
        try:
            if offset <= 1:
                page.place_configure(x=0)
                return
            page.place_configure(x=int(offset))
            page.after(14, lambda: self.slide(page, offset * 0.62))
        except tk.TclError:
            pass

    def next_quote(self):
        self.quote_index = (self.quote_index + 1) % len(QUOTES)
        self.header.itemconfigure(self.quote_text,
                                  text="\u201c%s\u201d" % QUOTES[self.quote_index])

    def cycle_logo(self):
        items = list_logos()
        if not items:
            return
        current = settings.get("logo_file") or ORB_IMAGE
        paths = [rel for label, rel in items]
        index = (paths.index(current) + 1) % len(paths) if current in paths \
            else 0
        self.spin = 1.0
        self.apply_logo(paths[index], items[index][0])

    def assemble(self):
        """Avengers, assemble: a full-screen Marvel scene plus a line."""
        orb_state["demo_until"] = time.time() + 4.0
        self.flash = 1.0
        self.next_quote()
        line = QUOTES[self.quote_index]
        choice = settings.get("screen_fx", "Random")
        orb_cmds.put(("assemble", None if choice == "Random" else choice))
        self.status.set("Assembling... " + line)
        say(line)

    def scroll_page(self, page, key):
        canvas = tk.Canvas(page, bg=PANEL_BG, highlightthickness=0,
                           yscrollincrement=36)
        bar = DragBar(page, canvas)
        bar.pack(side="right", fill="y", padx=(4, 0))
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=PANEL_BG)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(
            window, width=e.width))
        self.scrollers[key] = canvas
        return inner

    def fix_scroll(self):
        """Re-measure every page (after tabs switch) and go back to the top."""
        for canvas in self.scrollers.values():
            try:
                canvas.update_idletasks()
                canvas.configure(scrollregion=canvas.bbox("all"))
                canvas.yview_moveto(0)
            except tk.TclError:
                pass

    def page_of(self, widget):
        """Which page (and its scroll canvas) a widget lives on."""
        node = widget
        while node is not None and not isinstance(node, str):
            for key, page in self.pages.items():
                if node is page:
                    return key
            node = getattr(node, "master", None)
        return None

    def on_wheel(self, event):
        """Mouse wheel and trackpad scrolling for the page under the pointer.

        Windows sends wheel events to whichever widget has keyboard focus, not
        the one under the pointer, so we look at where the pointer really is."""
        try:
            px, py = self.win.winfo_pointerxy()
        except Exception:
            px, py = event.x_root, event.y_root
        try:
            left, top = self.win.winfo_rootx(), self.win.winfo_rooty()
            if not (left <= px <= left + self.win.winfo_width()
                    and top <= py <= top + self.win.winfo_height()):
                return                      # pointer is over another window
        except Exception:
            pass
        key = None
        try:
            key = self.page_of(self.win.winfo_containing(px, py))
        except Exception:
            key = None
        if key is None:
            key = self.current
        try:
            self.wheel_acc = getattr(self, "wheel_acc", 0.0) - event.delta / 120.0
            steps = int(self.wheel_acc)
            if not steps:
                return
            self.wheel_acc -= steps
            if key == "command":
                self.log.yview_scroll(steps * 3, "units")
                return
            canvas = self.scrollers.get(key)
            if canvas is not None:
                canvas.yview_scroll(steps * 2, "units")
        except Exception:
            pass

    # ---- window helpers ----
    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except Exception:
            return False

    def raise_window(self):
        try:
            self.win.deiconify()
            self.win.lift()
            self.win.attributes("-topmost", True)
            self.win.after(400, lambda: self.win.attributes("-topmost", False))
            self.win.focus_force()
            if self.current == "command":
                self.entry_box.focus_set()
        except Exception:
            pass

    def close(self):
        try:
            chat_listeners.remove(self.feed)
        except ValueError:
            pass
        try:
            self.win.unbind_all("<MouseWheel>")
        except Exception:
            pass
        try:
            self.win.destroy()
        except Exception:
            pass

    def animate(self):
        """A thin ring on the badge and a soft shimmer on the header line."""
        if not self.alive():
            return
        self.tick += 1
        now = time.time()
        try:
            c = self.badge_canvas
            c.delete("all")
            cx, cy = 107, 76
            muted = state["muted"]
            col = PANEL_EDGE if muted else PANEL_GOLD
            self.spin = max(0.0, self.spin - 0.04)
            boost = now * 40 + self.spin * self.spin * 360
            c.create_oval(cx - 58, cy - 58, cx + 58, cy + 58,
                          outline=PANEL_EDGE, width=1)
            c.create_arc(cx - 58, cy - 58, cx + 58, cy + 58,
                         start=boost % 360, extent=70, style="arc",
                         outline=col, width=2)
            c.create_arc(cx - 58, cy - 58, cx + 58, cy + 58,
                         start=(boost + 180) % 360, extent=30, style="arc",
                         outline=PANEL_VIOLET if not muted else PANEL_EDGE,
                         width=2)
            if self.flash > 0:
                self.flash = max(0.0, self.flash - 0.03)
                ring = 58 + (1 - self.flash) * 40
                c.create_oval(cx - ring, cy - ring, cx + ring, cy + ring,
                              outline=mix_color(PANEL_SIDE, PANEL_VIOLET,
                                                self.flash), width=2)
            if self.badge is not None:
                c.create_image(cx, cy, image=self.badge)
            h = self.header
            h.delete("sweep")
            if settings.get("header_shimmer", True):
                width = max(400, h.winfo_width())
                pos = (now * 220) % (width + 300) - 150
                for i in range(0, 300, 6):
                    x = pos + i
                    if 0 <= x <= width:
                        fade = 1 - abs(i - 150) / 150.0
                        h.create_line(x, 63, x + 6, 63, width=2, tags="sweep",
                                      fill=mix_color(PANEL_EDGE, PANEL_VIOLET,
                                                     fade))
            if self.tick == 1:
                self.next_quote()
            if self.tick % 480 == 0:
                self.next_quote()
            if self.tick % 8 == 0:
                mode = "muted" if state["muted"] else orb_state.get("mode",
                                                                    "idle")
                h.itemconfigure(self.state_text,
                                text=STATE_NAMES.get(mode, "Ready"))
                box = h.bbox(self.state_text)
                if box:
                    h.coords(self.state_dot, box[0] - 16, 28, box[0] - 8, 36)
                h.itemconfigure(self.state_dot, fill=PANEL_DIM if mode ==
                                "muted" else PANEL_VIOLET)
        except tk.TclError:
            return
        self.win.after(40, self.animate)

    # ---- page: type a command ----
    def build_chat(self, parent):
        row = tk.Frame(parent, bg=PANEL_BG)
        row.pack(fill="x", pady=(4, 6), side="bottom")
        self.entry_box = self.entry(row)
        self.entry_box.configure(font=(PANEL_FONT, 12))
        self.entry_box.pack(side="left", fill="x", expand=True, ipady=9,
                            padx=(0, 8))
        self.entry_box.bind("<Return>", lambda e: self.send())
        self.entry_box.bind("<Up>", lambda e: self.recall(-1))
        self.entry_box.bind("<Down>", lambda e: self.recall(1))
        self.button(row, "Send", self.send, kind="red", padx=22).pack(
            side="left")
        tk.Checkbutton(row, text="Speak the reply", variable=self.speak,
                       bg=PANEL_BG, fg=PANEL_TEXT, selectcolor=PANEL_CARD2,
                       activebackground=PANEL_BG, activeforeground=PANEL_TEXT,
                       font=(PANEL_FONT, 10)).pack(side="left", padx=(12, 0))

        chips = tk.Frame(parent, bg=PANEL_BG)
        chips.pack(fill="x", pady=(0, 6), side="bottom")
        for i, text in enumerate(QUICK_COMMANDS):
            self.button(chips, text, lambda t=text: self.send(t),
                        padx=12).grid(row=i // 4, column=i % 4,
                                      padx=(0, 6), pady=(0, 6), sticky="w")

        box = tk.Frame(parent, bg=PANEL_CARD)
        box.pack(fill="both", expand=True, pady=(0, 10))
        self.log = tk.Text(box, bg=PANEL_CARD, fg=PANEL_TEXT, wrap="word",
                           relief="flat", font=(PANEL_FONT, 11), padx=16,
                           pady=14, state="disabled", cursor=arrow_cursor(),
                           highlightthickness=0, spacing3=2)
        from tkinter import ttk
        bar = ttk.Scrollbar(box, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log.tag_configure("who", foreground=PANEL_DIM,
                               font=(PANEL_FONT, 9, "bold"))
        self.log.tag_configure("you", foreground="#8fc3ff",
                               font=(PANEL_FONT, 11, "bold"))
        self.log.tag_configure("voice", foreground=PANEL_DIM,
                               font=(PANEL_FONT, 11, "italic"))
        self.log.tag_configure("optimus", foreground=PANEL_TEXT)
        self.log.tag_configure("optname", foreground=PANEL_RED,
                               font=(PANEL_FONT, 9, "bold"))
        self.add_text("Type a command below, exactly as you would say it. "
                      "Optimus runs it the same way as your voice.\n\n",
                      "voice")

    def add_text(self, text, tag):
        self.log.configure(state="normal")
        self.log.insert("end", text, tag)
        self.log.configure(state="disabled")
        self.log.see("end")

    def add_line(self, kind, text):
        label, tag, wtag = {"typed": ("YOU", "you", "who"),
                            "heard": ("YOU (VOICE)", "voice", "who"),
                            "Optimus": ("OPTIMUS", "optimus",
                                        "optname")}.get(kind,
                                                        (None, None, None))
        if label:
            self.add_text(label + "\n", wtag)
            self.add_text(text + "\n\n", tag)

    def send(self, text=None):
        text = (text if text is not None else self.entry_box.get()).strip()
        if not text:
            return
        self.entry_box.delete(0, "end")
        self.history.append(text)
        self.hist_pos = len(self.history)
        log_event("typed", text)
        typed_queue.put((text, bool(self.speak.get())))
        self.status.set("Sent. Optimus is working on it...")

    def recall(self, step):
        if self.history:
            self.hist_pos = max(0, min(len(self.history),
                                       self.hist_pos + step))
            self.entry_box.delete(0, "end")
            if self.hist_pos < len(self.history):
                self.entry_box.insert(0, self.history[self.hist_pos])
        return "break"

    def poll(self):
        if not self.alive():
            return
        try:
            while True:
                kind, text = self.feed.get_nowait()
                self.add_line(kind, text)
                if kind == "Optimus":
                    self.status.set("")
        except queue.Empty:
            pass
        try:
            while True:
                self.ui_calls.get_nowait()()
        except queue.Empty:
            pass
        self.win.after(150, self.poll)

    # ---- page: logos ----
    def build_logos(self, parent):
        top = tk.Frame(parent, bg=PANEL_BG)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="Choose your emblem. It becomes your orb, tray icon and "
                 "desktop icon instantly.", bg=PANEL_BG, fg=PANEL_DIM,
                 font=(PANEL_FONT, 10)).pack(side="left")
        buttons = tk.Frame(parent, bg=PANEL_BG)
        buttons.pack(side="bottom", fill="x", pady=(10, 0))
        self.button(buttons, "Add my own logos...", self.add_own,
                    kind="red").pack(side="left")
        self.button(buttons, "Import a logo sheet...", self.import_sheet,
                    kind="blue").pack(side="left", padx=8)
        self.button(buttons, "Open logos folder", self.open_folder).pack(
            side="left")
        holder = tk.Frame(parent, bg=PANEL_BG)
        holder.pack(fill="both", expand=True)
        self.grid_frame = self.scroll_page(holder, "logos")
        self.fill_logos()

    def fill_logos(self):
        from PIL import Image, ImageTk
        ensure_logo_pack()
        for child in self.grid_frame.winfo_children():
            child.destroy()
        self.thumbs.clear()
        self.cards.clear()
        for index, (label, rel) in enumerate(list_logos()):
            card = tk.Frame(self.grid_frame, bg=PANEL_CARD, cursor=hand_cursor(),
                            highlightthickness=2,
                            highlightbackground=PANEL_EDGE)
            card.grid(row=index // self.COLUMNS, column=index % self.COLUMNS,
                      padx=7, pady=7)
            photo = None
            try:
                logo = prepare_logo(os.path.join(BASE_DIR, rel)).convert(
                    "RGBA").resize((92, 92), Image.LANCZOS)
                tile = Image.new("RGBA", (92, 92), PANEL_CARD)
                tile.alpha_composite(logo)
                photo = ImageTk.PhotoImage(tile)
                self.thumbs.append(photo)
            except Exception as error:
                print("Logo preview failed for %s: %s" % (rel, error))
            if photo is not None:
                picture = tk.Label(card, image=photo, bg=PANEL_CARD)
            else:
                picture = tk.Label(card, text="?", bg=PANEL_CARD,
                                   fg=PANEL_DIM, width=10, height=5)
            name = tk.Label(card, text=label, bg=PANEL_CARD, fg=PANEL_TEXT,
                            font=(PANEL_FONT, 10, "bold"))
            picture.pack(padx=18, pady=(12, 4))
            name.pack(pady=(0, 10))
            for widget in (card, picture, name):
                widget.bind("<Button-1>",
                            lambda e, r=rel, l=label: self.apply_logo(r, l))
                widget.bind("<Enter>", lambda e, r=rel: self.hover_card(r, 1))
                widget.bind("<Leave>", lambda e, r=rel: self.hover_card(r, 0))
            self.cards[rel] = card
        self.highlight()
        apply_cursor_look(self.grid_frame)

    def hover_card(self, rel, on):
        card = self.cards.get(rel)
        if card is None:
            return
        current = settings.get("logo_file") or ORB_IMAGE
        if rel == current:
            return
        card.configure(highlightbackground=PANEL_BLUE if on else PANEL_EDGE)

    def highlight(self):
        current = settings.get("logo_file") or ORB_IMAGE
        known = set(self.cards)
        if current not in known and self.cards:
            current = list(self.cards)[0]
        for rel, card in self.cards.items():
            card.configure(highlightbackground=PANEL_RED if rel == current
                           else PANEL_EDGE)

    def apply_logo(self, rel, label):
        save_setting("logo_file", rel)
        orb_cmds.put(("logo",))
        threading.Thread(target=refresh_tray_icon, daemon=True).start()
        self.load_badge()
        self.set_window_icon()
        self.highlight()
        if not settings.get("cursor_emblem"):
            self.rebuild_pointer()
        self.status.set("Emblem changed to %s." % label)

    def add_own(self):
        from tkinter import filedialog
        paths = filedialog.askopenfilenames(
            parent=self.win, title="Choose your logo images",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"),
                       ("All files", "*.*")])
        if not paths:
            return
        added = []
        try:
            os.makedirs(LOGO_DIR, exist_ok=True)
            for path in paths:
                stem, ext = os.path.splitext(os.path.basename(path))
                fname = "my_%s%s" % (re.sub(r"[^\w\-]+", "_", stem),
                                     ext.lower())
                shutil.copy2(path, os.path.join(LOGO_DIR, fname))
                added.append(("logos/" + fname,
                              stem.replace("_", " ").strip().title()))
            self.fill_logos()
            self.apply_logo(*added[-1])
            self.status.set("Added %d logo%s." % (
                len(added), "" if len(added) == 1 else "s"))
        except Exception as error:
            self.status.set("Couldn't add that image: %s" % error)

    def import_sheet(self):
        """Pick one picture holding many logos; each becomes its own logo."""
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            parent=self.win, title="Choose the picture with all your logos",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"),
                       ("All files", "*.*")])
        if not path:
            return
        self.status.set("Cutting the sheet into separate logos...")

        def work():
            try:
                found = split_logo_sheet(path)
                message = "Imported %d logos." % len(found)
            except Exception as error:
                found = []
                message = "Couldn't read that picture: %s" % error

            def done():
                self.status.set(message)
                if found:
                    self.fill_logos()
                    self.refresh_page("cursor")
                    self.apply_logo(*found[0])

            self.ui_calls.put(done)

        threading.Thread(target=work, daemon=True).start()

    def open_folder(self):
        try:
            os.makedirs(LOGO_DIR, exist_ok=True)
            os.startfile(LOGO_DIR)
        except Exception as error:
            self.status.set("Couldn't open the folder: %s" % error)

    # ---- page: animations ----
    def color_swatch(self, parent, text, key, default, after=None):
        """A row with a coloured square; click it to choose any colour."""
        row = tk.Frame(parent, bg=PANEL_CARD)
        tk.Label(row, text=text, bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11), width=22, anchor="w").pack(side="left")
        box = tk.Label(row, width=6, bg=settings.get(key) or default,
                       cursor=hand_cursor(), relief="flat")
        box.pack(side="left", ipady=4)
        code = tk.Label(row, text=(settings.get(key) or default).upper(),
                        bg=PANEL_CARD, fg=PANEL_DIM, font=(PANEL_FONT, 10))
        code.pack(side="left", padx=10)

        def choose(event=None):
            from tkinter import colorchooser
            picked = colorchooser.askcolor(color=box.cget("bg"),
                                           parent=self.win, title=text)
            if picked and picked[1]:
                box.configure(bg=picked[1])
                code.configure(text=picked[1].upper())
                save_setting(key, picked[1])
                if after:
                    after()
                self.status.set("%s: %s" % (text, picked[1].upper()))

        def clear(event=None):
            settings.pop(key, None)
            save_setting("_touch", time.time())
            box.configure(bg=default)
            code.configure(text=default.upper())

        box.bind("<Button-1>", choose)
        reset = tk.Label(row, text="reset", bg=PANEL_CARD, fg=PANEL_DIM,
                         font=(PANEL_FONT, 9, "underline"),
                         cursor=hand_cursor())
        reset.pack(side="left")
        reset.bind("<Button-1>", clear)
        return row

    def mode_color(self, mode, default):
        def choose(event=None):
            from tkinter import colorchooser
            picked = colorchooser.askcolor(color=default, parent=self.win,
                                           title=mode.title())
            if picked and picked[1]:
                colors = dict(settings.get("mode_colors") or {})
                colors[mode] = picked[1]
                save_setting("mode_colors", colors)
                self.status.set("%s colour: %s" % (mode.title(), picked[1]))
        return choose

    def subtabs(self, page, names):
        """Quiet text tabs across the top of a page; returns one frame per tab."""
        bar = tk.Frame(page, bg=PANEL_BG)
        bar.pack(fill="x", pady=(0, 14))
        area = tk.Frame(page, bg=PANEL_BG)
        area.pack(fill="x")
        frames, labels = {}, {}
        for name in names:
            frames[name] = tk.Frame(area, bg=PANEL_BG)
            lab = tk.Label(bar, text=name, bg=PANEL_BG, fg=PANEL_DIM,
                           font=(PANEL_FONT, 11), padx=14, pady=6,
                           cursor=hand_cursor())
            lab.pack(side="left")
            labels[name] = lab

            def go(event=None, n=name):
                for k, f in frames.items():
                    f.pack_forget()
                    labels[k].configure(fg=PANEL_DIM, bg=PANEL_BG)
                frames[n].pack(fill="x")
                labels[n].configure(fg="#ffffff", bg=PANEL_GOLD)
                self.win.after(30, self.fix_scroll)

            lab.bind("<Button-1>", go)
        first = names[0]
        frames[first].pack(fill="x")
        labels[first].configure(fg="#ffffff", bg=PANEL_GOLD)
        return frames

    def build_anim(self, page):
        tabs = self.subtabs(page, ["Orb", "Colours", "Orbit", "Waves", "Finish", "Screen"])
        c = self.card(tabs["Orb"], "Signal orb", "The emblem that floats on your "
                      "screen. Drag it anywhere, scroll over it to resize.")
        self.chips(c, ORB_STYLES, settings.get("orb_style", ORB_STYLE),
                   lambda v: (orb_cmds.put(("style", v)),
                              self.status.set("Orb style: %s." % v))).pack(
                                  anchor="w")
        self.slider(c, "Orb size", 90, 300, int(settings.get(
            "orb_size", ORB_SIZE)), lambda v: orb_cmds.put(
                ("size_to", int(v))), step=10, unit="px").pack(anchor="w")
        self.slider(c, "Orb opacity", 30, 100, int(float(settings.get(
            "orb_opacity", 1.0)) * 100), lambda v: (
                save_setting("orb_opacity", int(v) / 100.0),
                orb_cmds.put(("alpha", int(v) / 100.0))),
            step=5, unit="%").pack(anchor="w")
        self.slider(c, "Logo size inside", 60, 130, int(float(settings.get(
            "logo_scale", 1.0)) * 100), lambda v: save_setting(
                "logo_scale", int(v) / 100.0), step=5, unit="%").pack(
                    anchor="w")
        self.slider(c, "Logo spin", 0, 100, int(float(settings.get(
            "logo_spin", 0.0)) * 100), lambda v: save_setting(
                "logo_spin", int(v) / 100.0), step=5, unit="%").pack(
                    anchor="w")
        self.slider(c, "Bounce and float", 0, 200, int(float(settings.get(
            "orb_bob", 1.0)) * 100), lambda v: save_setting(
                "orb_bob", int(v) / 100.0), step=10, unit="%").pack(
                    anchor="w")
        self.switch(c, "Show the orb on screen", True, lambda v: orb_cmds.put(
            ("visible", bool(v)))).pack(anchor="w", pady=(6, 0))

        c = self.card(tabs["Colours"], "Colours", "Pick a palette, let it drift through "
                      "colours (Spectrum), or choose \"Custom\" and set both "
                      "yourself.")
        self.switch(c, "Match the Command Deck colours", settings.get(
            "sync_theme", True), lambda v: save_setting("sync_theme", bool(v))
                    ).pack(anchor="w", pady=(0, 6))
        self.chips(c, list(THEMES), settings.get("theme", DEFAULT_THEME),
                   lambda v: (save_setting("theme", v),
                              save_setting("sync_theme", False),
                              self.status.set("Suit colours: %s." % v),
                              self.rebuild_pointer()),
                   columns=4).pack(anchor="w")
        tk.Label(c, text="Custom palette (used when \"Custom\" is picked)",
                 bg=PANEL_CARD, fg=PANEL_DIM, font=(PANEL_FONT, 9)).pack(
                     anchor="w", pady=(10, 4))
        self.color_swatch(c, "Main colour", "custom_a", "#8b6fd0",
                          self.rebuild_pointer).pack(anchor="w", pady=2)
        self.color_swatch(c, "Second colour", "custom_b", "#c9bfe8",
                          self.rebuild_pointer).pack(anchor="w", pady=2)
        tk.Label(c, text="Colour for each mood", bg=PANEL_CARD, fg=PANEL_DIM,
                 font=(PANEL_FONT, 9)).pack(anchor="w", pady=(10, 4))
        moods = tk.Frame(c, bg=PANEL_CARD)
        moods.pack(anchor="w")
        for i, mode in enumerate(("idle", "listening", "thinking",
                                  "speaking")):
            cur = (settings.get("mode_colors") or {}).get(mode, PANEL_EDGE)
            b = self.button(moods, mode.title(), self.mode_color(mode, cur))
            b.grid(row=0, column=i, padx=(0, 6))
        self.button(moods, "Reset moods", lambda: (
            save_setting("mode_colors", {}),
            self.status.set("Mood colours back to the palette.")),
            kind="blue").grid(row=0, column=4)

        c = self.card(tabs["Orbit"], "Orbit sparks", "Energy circles your emblem. "
                      "Works with every emblem.")
        self.slider(c, "Orbiting sparks", 0, 8, int(settings.get(
            "orbit_count", 3)), lambda v: save_setting(
                "orbit_count", int(v))).pack(anchor="w")
        self.slider(c, "Orbit speed", 40, 300, int(float(settings.get(
            "orbit_speed", 1.0)) * 100), lambda v: save_setting(
                "orbit_speed", int(v) / 100.0), step=10, unit="%").pack(
                    anchor="w")
        self.slider(c, "Spark size", 50, 250, int(float(settings.get(
            "spark_size", 1.0)) * 100), lambda v: save_setting(
                "spark_size", int(v) / 100.0), step=10, unit="%").pack(
                    anchor="w")
        self.slider(c, "Comet tail length", 0, 20, int(settings.get(
            "orbit_trail", 8)), lambda v: save_setting(
                "orbit_trail", int(v))).pack(anchor="w")
        tk.Label(c, text="Spark shape", bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11)).pack(anchor="w", pady=(8, 6))
        self.chips(c, ("dot", "diamond", "star"),
                   settings.get("spark_shape", "dot"),
                   lambda v: save_setting("spark_shape", v)).pack(anchor="w")
        self.switch(c, "Show the orbit paths", settings.get(
            "orbit_paths", True), lambda v: save_setting(
                "orbit_paths", v)).pack(anchor="w", pady=(8, 0))

        c = self.card(tabs["Waves"], "Voice waves", "Rings and bars surge with the "
                      "voice while Optimus talks.")
        self.chips(c, ("ring", "bars", "both", "off"),
                   settings.get("wave_style", "both"),
                   lambda v: save_setting("wave_style", v)).pack(anchor="w")
        self.slider(c, "Wave strength", 40, 250, int(float(settings.get(
            "wave_gain", 1.0)) * 100), lambda v: save_setting(
                "wave_gain", int(v) / 100.0), step=10, unit="%").pack(
                    anchor="w", pady=(6, 0))
        self.button(c, "Preview the waves", self.preview_waves,
                    kind="blue").pack(anchor="w", pady=(6, 0))

        c = self.card(tabs["Finish"], "Rings and dust", "The finishing touches "
                      "around the emblem.")
        tk.Label(c, text="Ring style", bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11)).pack(anchor="w", pady=(0, 6))
        self.chips(c, ("rings", "segments", "none"),
                   settings.get("ring_style", "rings"),
                   lambda v: save_setting("ring_style", v)).pack(anchor="w")
        self.switch(c, "Floating dust and sparkles", settings.get(
            "particles", True), lambda v: save_setting("particles", v)).pack(
                anchor="w", pady=(6, 6))
        self.chips(c, ("dust", "stars", "embers"),
                   settings.get("particle_style", "dust"),
                   lambda v: save_setting("particle_style", v)).pack(
                       anchor="w")
        self.slider(c, "Dust amount", 20, 300, int(float(settings.get(
            "particle_density", 1.0)) * 100), lambda v: save_setting(
                "particle_density", int(v) / 100.0), step=10, unit="%").pack(
                    anchor="w", pady=(6, 0))

        c = self.card(tabs["Screen"], "Assemble animation", "A short cinematic that plays "
                      "over your screen when you press Assemble.")
        self.chips(c, ["Random"] + SCREEN_FX + ["Off"],
                   settings.get("screen_fx", "Random"),
                   lambda v: save_setting("screen_fx", v), columns=4).pack(
                       anchor="w")
        row = tk.Frame(c, bg=PANEL_CARD)
        row.pack(anchor="w", pady=(8, 0))
        for name in SCREEN_FX:
            self.button(row, name, lambda n=name: (
                orb_cmds.put(("assemble", n)),
                self.status.set("Playing %s." % n))).pack(
                    side="left", padx=(0, 6))
        self.switch(c, "Play one when Optimus starts", settings.get(
            "startup_fx", False), lambda v: save_setting(
                "startup_fx", v)).pack(anchor="w", pady=(10, 0))


    def preview_waves(self):
        orb_state["demo_until"] = time.time() + 5.0
        self.status.set("Previewing the speaking animation...")

    # ---- page: hero cursor ----
    def build_cursor(self, page):
        c = self.card(page, "Hero pointer", "Inside Optimus your mouse arrow "
                      "becomes a hero pointer carrying the emblem you pick "
                      "below, with a glowing trail and a burst whenever you "
                      "click.")
        self.switch(c, "Use the hero pointer in Optimus", settings.get(
            "hero_pointer", True), self.set_hero_pointer).pack(anchor="w")
        tk.Label(c, text="Effect", bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11)).pack(anchor="w", pady=(10, 6))
        self.chips(c, CURSOR_STYLES, settings.get("cursor_style",
                                                   "Hero Cursor"),
                   lambda v: (save_setting("cursor_style", v),
                              self.status.set("Cursor effect: %s." % v)),
                   columns=5).pack(anchor="w")
        tk.Label(c, text="Hero Cursor: trail and sparks on your real pointer."
                 " Sky Jet and Comet: a little flyer that chases it.",
                 bg=PANEL_CARD, fg=PANEL_DIM, font=(PANEL_FONT, 9)).pack(
                     anchor="w", pady=(4, 0))
        tk.Label(c, text="Where", bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11)).pack(anchor="w", pady=(10, 6))
        self.chips(c, ("Optimus only", "Whole screen"),
                   settings.get("cursor_scope", "Optimus only"),
                   lambda v: save_setting("cursor_scope", v),
                   columns=4).pack(anchor="w")
        tk.Label(c, text="Click effect", bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11)).pack(anchor="w", pady=(10, 6))
        self.chips(c, CLICK_STYLES, settings.get("click_style", "Burst"),
                   lambda v: save_setting("click_style", v),
                   columns=4).pack(anchor="w")
        self.slider(c, "Flyer size", 10, 40, int(settings.get(
            "cursor_size", 22)), lambda v: save_setting(
                "cursor_size", int(v))).pack(anchor="w", pady=(8, 0))
        self.slider(c, "Trail length", 0, 100, int(settings.get(
            "trail_length", 60)), lambda v: save_setting(
                "trail_length", int(v)), step=5, unit="%").pack(anchor="w")

        c = self.card(page, "Pointer emblem", "Pick which hero rides on "
                      "your pointer. \"Same as orb\" follows your orb "
                      "emblem.", accent=PANEL_BLUE)
        self.pointer_grid = tk.Frame(c, bg=PANEL_CARD)
        self.pointer_grid.pack(anchor="w")
        self.pointer_tiles = {}
        self.pointer_thumbs = []
        self.fill_pointer_grid()
        tk.Label(c, text="Move the mouse over this panel to try it. Click "
                 "anything to see the burst.", bg=PANEL_CARD, fg=PANEL_DIM,
                 font=(PANEL_FONT, 9)).pack(anchor="w", pady=(8, 0))
        tk.Label(c, text="Your own flyer: save a picture as "
                 "cursor_sprite.png in the Optimus folder, facing right, "
                 "then pick \"Custom Sprite\".", bg=PANEL_CARD,
                 fg=PANEL_DIM, font=(PANEL_FONT, 9)).pack(anchor="w")

    def fill_pointer_grid(self):
        from PIL import Image, ImageTk
        for child in self.pointer_grid.winfo_children():
            child.destroy()
        self.pointer_thumbs.clear()
        self.pointer_tiles.clear()
        options = [("Same as orb", None)] + list_logos()
        current = settings.get("cursor_emblem")
        for index, (label, rel) in enumerate(options):
            tile = tk.Frame(self.pointer_grid, bg=PANEL_CARD2,
                            cursor=hand_cursor(), highlightthickness=2,
                            highlightbackground=PANEL_RED if rel == current
                            else PANEL_EDGE)
            tile.grid(row=index // 6, column=index % 6, padx=(0, 8),
                      pady=(0, 8))
            try:
                path = (os.path.join(BASE_DIR, rel) if rel
                        else current_logo_path())
                logo = prepare_logo(path).convert("RGBA").resize(
                    (46, 46), Image.LANCZOS)
                photo = ImageTk.PhotoImage(logo)
                self.pointer_thumbs.append(photo)
                picture = tk.Label(tile, image=photo, bg=PANEL_CARD2,
                                   cursor=hand_cursor())
            except Exception:
                picture = tk.Label(tile, text="?", bg=PANEL_CARD2,
                                   fg=PANEL_DIM, cursor=hand_cursor())
            picture.pack(padx=8, pady=(8, 2))
            name = tk.Label(tile, text=(label if len(label) <= 11 else label[:10] + "\u2026"), bg=PANEL_CARD2,
                            fg=PANEL_DIM, font=(PANEL_FONT, 8, "bold"),
                            cursor=hand_cursor())
            name.pack(pady=(0, 6))
            for widget in (tile, picture, name):
                widget.bind("<Button-1>",
                            lambda e, r=rel, l=label: self.pick_pointer(r, l))
            self.pointer_tiles[rel] = tile

    def pick_pointer(self, rel, label):
        save_setting("cursor_emblem", rel)
        for key, tile in self.pointer_tiles.items():
            tile.configure(highlightbackground=PANEL_RED if key == rel
                           else PANEL_EDGE)
        self.rebuild_pointer()
        self.status.set("Pointer emblem: %s." % label)

    def set_hero_pointer(self, value):
        save_setting("hero_pointer", bool(value))
        if value:
            self.rebuild_pointer()
        else:
            try:
                self.win.configure(cursor="arrow")
                self.reset_cursors(self.win, "hand2")
            except tk.TclError:
                pass
        self.status.set("Hero pointer %s." % ("on" if value else "off"))

    def reset_cursors(self, widget, hand):
        try:
            if str(widget.cget("cursor")) in CURSOR_LOOK["old"] | {
                    CURSOR_LOOK["hand"]}:
                widget.configure(cursor=hand)
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            self.reset_cursors(child, hand)

    def rebuild_pointer(self):
        """Rebuild the hero pointer after an emblem or colour change."""
        if refresh_cursor_look():
            apply_cursor_look(self.win)

    # ---- page: loadouts ----
    def build_loadout(self, page):
        c = self.card(page, "Hero loadouts", "One click sets the colours, "
                      "voice, personality, orbit and emblem together. You can "
                      "still tweak everything afterwards.")
        grid = tk.Frame(c, bg=PANEL_CARD)
        grid.pack(anchor="w")
        for i, (name, tagline, emblem, values) in enumerate(LOADOUTS):
            tile = tk.Frame(grid, bg=PANEL_CARD2, cursor=hand_cursor(),
                            highlightthickness=2,
                            highlightbackground=PANEL_EDGE)
            tile.grid(row=i // 2, column=i % 2, padx=(0, 12), pady=(0, 12))
            pa, pb = THEMES[values["theme"]]
            bar = tk.Canvas(tile, width=330, height=6, bg=PANEL_CARD2,
                            highlightthickness=0)
            bar.pack()
            bar.create_rectangle(0, 0, 165, 6, fill=pa, outline="")
            bar.create_rectangle(165, 0, 330, 6, fill=pb, outline="")
            title = tk.Label(tile, text=name.upper(), bg=PANEL_CARD2,
                             fg=PANEL_TEXT, font=(PANEL_FONT, 12, "bold"),
                             anchor="w", padx=14, cursor=hand_cursor())
            title.pack(fill="x", pady=(10, 0))
            note = tk.Label(tile, text=tagline, bg=PANEL_CARD2, fg=PANEL_DIM,
                            font=(PANEL_FONT, 10), anchor="w", padx=14,
                            cursor=hand_cursor())
            note.pack(fill="x", pady=(0, 12))
            for widget in (tile, title, note):
                widget.bind("<Button-1>", lambda e, n=i: self.apply_loadout(n))
                widget.bind("<Enter>", lambda e, t=tile: t.configure(
                    highlightbackground=PANEL_BLUE))
                widget.bind("<Leave>", lambda e, t=tile: t.configure(
                    highlightbackground=PANEL_EDGE))

    def apply_loadout(self, index):
        name, tagline, emblem, values = LOADOUTS[index]
        for key, value in values.items():
            save_setting(key, value)
        rel = find_logo(emblem)
        if rel:
            save_setting("logo_file", rel)
            save_setting("cursor_emblem", rel)
            orb_cmds.put(("logo",))
            threading.Thread(target=refresh_tray_icon, daemon=True).start()
            self.load_badge()
            self.set_window_icon()
        self.rebuild_pointer()
        for key in ("anim", "cursor", "voice"):
            self.refresh_page(key)
        self.fill_logos()
        orb_state["demo_until"] = time.time() + 3.0
        self.flash = 1.0
        self.status.set("%s loadout equipped. %s" % (name, tagline))

    def refresh_page(self, key):
        page = self.pages[key]
        for child in page.winfo_children():
            child.destroy()
        self.builders[key](self.scroll_page(page, key))
        if self.current == key:
            self.active_canvas = self.scrollers.get(key)
        apply_cursor_look(page)

    # ---- page: voice ----
    def build_voice(self, page):
        c = self.card(page, "Voice comms", "Pick the voice on the other end of the "
                      "line. Click one to switch and hear it.")
        grid = tk.Frame(c, bg=PANEL_CARD)
        grid.pack(anchor="w")
        self.voice_cards = {}
        packs = self.available_packs()
        current = current_style()
        for i, name in enumerate(packs):
            pack = VOICE_PACKS[name]
            tile = tk.Frame(grid, bg=PANEL_CARD2, cursor=hand_cursor(),
                            highlightthickness=2,
                            highlightbackground=PANEL_RED if name == current
                            else PANEL_EDGE)
            tile.grid(row=i // 3, column=i % 3, padx=(0, 10), pady=(0, 10))
            title = tk.Label(tile, text=pack[4], bg=PANEL_CARD2,
                             fg=PANEL_TEXT, font=(PANEL_FONT, 12, "bold"),
                             width=17, anchor="w", padx=12)
            title.pack(pady=(10, 0))
            note = tk.Label(tile, text=pack[5], bg=PANEL_CARD2, fg=PANEL_DIM,
                            font=(PANEL_FONT, 9), anchor="w", padx=12)
            note.pack(fill="x", pady=(0, 10))
            for widget in (tile, title, note):
                widget.bind("<Button-1>", lambda e, n=name: self.pick_voice(n))
                widget.bind("<Enter>", lambda e, t=tile, n=name:
                            t.configure(highlightbackground=PANEL_BLUE)
                            if n != current_style() else None)
                widget.bind("<Leave>", lambda e, t=tile, n=name:
                            t.configure(highlightbackground=PANEL_RED
                                        if n == current_style()
                                        else PANEL_EDGE))
            self.voice_cards[name] = tile
        self.slider(c, "Speaking speed", 70, 130, int(float(settings.get(
            "voice_speed", 1.0)) * 100), lambda v: save_setting(
                "voice_speed", int(v) / 100.0), step=5, unit="%").pack(
                    anchor="w", pady=(4, 0))
        self.button(c, "Test this voice", lambda: say(
            "This is how I sound now, %s." % USER_NAME), kind="blue").pack(
                anchor="w", pady=(6, 0))

        c = self.card(page, "Attitude", "How Optimus talks to you.",
                      accent=PANEL_BLUE)
        self.chips(c, list(MODES), settings.get("mode", "normal"),
                   lambda v: (save_setting("mode", v),
                              self.status.set("Personality: %s." % v)),
                   columns=5).pack(anchor="w")

    def available_packs(self):
        names = list(VOICE_PACKS)
        if tts is not None:
            try:
                have = set(tts.get_voices())
                names = [n for n in names if voice_available(VOICE_PACKS[n][0], have)]
            except Exception:
                pass
        return names or ["jarvis"]

    def pick_voice(self, name):
        save_setting("voice_style", name)
        for key, tile in self.voice_cards.items():
            tile.configure(highlightbackground=PANEL_RED if key == name
                           else PANEL_EDGE)
        self.status.set("Voice: %s." % VOICE_PACKS[name][4])
        say("Hi, I'm %s. This is my voice." % VOICE_PACKS[name][4])

    # ---- page: keys and shortcuts ----
    def combo_picker(self, parent, combo, on_change, bg=PANEL_CARD):
        parsed = parse_combo(combo)
        info = {"mods": set(parsed[0]) if parsed else set(),
                "key": next((k for k, v in COMBO_KEYS.items()
                             if parsed and v == parsed[1]), "-")}
        frame = tk.Frame(parent, bg=bg)
        labels = {}

        def paint():
            for name, lab in labels.items():
                on = name in info["mods"]
                lab.configure(bg=PANEL_BLUE if on else PANEL_CARD2,
                              fg=PANEL_INK if on else PANEL_DIM)

        def changed():
            paint()
            on_change(build_combo(info["mods"], info["key"]))

        for name, _ in COMBO_MODS:
            lab = tk.Label(frame, text=name.capitalize(), bg=PANEL_CARD2,
                           fg=PANEL_DIM, cursor=hand_cursor(),
                           font=(PANEL_FONT, 10, "bold"), padx=10, pady=5)
            lab.pack(side="left", padx=(0, 4))

            def flip(event, n=name):
                info["mods"] ^= {n}
                changed()

            lab.bind("<Button-1>", flip)
            labels[name] = lab
        var = tk.StringVar(master=self.win, value=info["key"])

        def pick(value):
            info["key"] = value
            changed()

        self.menu(frame, var, ["-"] + COMBO_KEY_LIST, pick, width=6).pack(
            side="left", padx=(4, 0))
        paint()
        return frame

    def build_keys(self, page):
        c = self.card(page, "Comm key", "Hold this key and speak. Tap it to cut "
                      "Optimus off while it talks.")
        row = tk.Frame(c, bg=PANEL_CARD)
        row.pack(anchor="w")
        current = str(settings.get("ptt_key", PTT_KEY)) or "none"
        var = tk.StringVar(master=self.win, value=current)
        tk.Label(row, text="Talk key", bg=PANEL_CARD, fg=PANEL_TEXT,
                 font=(PANEL_FONT, 11), width=12, anchor="w").pack(
                     side="left")
        self.menu(row, var, ["none"] + PTT_CHOICES, lambda v: (
            save_setting("ptt_key", "" if v == "none" else v),
            self.status.set("Talk key: %s." % v)), width=16).pack(side="left")

        c = self.card(page, "Team hotkeys", "Work in any app. Pick "
                      "Ctrl, Alt or Shift plus a key. Set the key to - to "
                      "turn one off.", accent=PANEL_BLUE)
        saved = get_hotkeys()
        for action, label, default in HOTKEY_ACTIONS:
            row = tk.Frame(c, bg=PANEL_CARD)
            row.pack(anchor="w", pady=3)
            tk.Label(row, text=label, bg=PANEL_CARD, fg=PANEL_TEXT,
                     font=(PANEL_FONT, 11), width=30, anchor="w").pack(
                         side="left")

            def changed(combo, a=action):
                keys = dict(settings.get("hotkeys") or {})
                keys[a] = combo
                save_setting("hotkeys", keys)
                self.status.set("Shortcut saved: %s." % pretty_combo(combo))

            self.combo_picker(row, saved.get(action, default),
                              changed).pack(side="left")

        c = self.card(page, "Custom missions", "A key combination that runs any "
                      "command you like.")
        self.shortcut_list = tk.Frame(c, bg=PANEL_CARD)
        self.shortcut_list.pack(anchor="w", fill="x")
        form = tk.Frame(c, bg=PANEL_CARD)
        form.pack(anchor="w", pady=(8, 0))
        self.new_combo = {"value": ""}
        self.combo_picker(form, "", lambda v: self.new_combo.update(
            value=v)).pack(side="left")
        tk.Label(form, text=" runs ", bg=PANEL_CARD, fg=PANEL_DIM,
                 font=(PANEL_FONT, 10)).pack(side="left")
        self.new_command = self.entry(form, width=26)
        self.new_command.pack(side="left", ipady=5)
        self.button(form, "Add", self.add_shortcut, kind="red",
                    padx=14).pack(side="left", padx=(8, 0))
        self.refresh_shortcuts()

        c = self.card(page, "Battle cries", "Teach Optimus a new phrase. Saying "
                      "\"Optimus work mode\" can run \"open chrome\".",
                      accent=PANEL_BLUE)
        self.phrase_list = tk.Frame(c, bg=PANEL_CARD)
        self.phrase_list.pack(anchor="w", fill="x")
        form = tk.Frame(c, bg=PANEL_CARD)
        form.pack(anchor="w", pady=(8, 0))
        tk.Label(form, text="When I say", bg=PANEL_CARD, fg=PANEL_DIM,
                 font=(PANEL_FONT, 10)).pack(side="left")
        self.new_phrase = self.entry(form, width=18)
        self.new_phrase.pack(side="left", ipady=5, padx=6)
        tk.Label(form, text="do", bg=PANEL_CARD, fg=PANEL_DIM,
                 font=(PANEL_FONT, 10)).pack(side="left")
        self.new_phrase_cmd = self.entry(form, width=24)
        self.new_phrase_cmd.pack(side="left", ipady=5, padx=6)
        self.button(form, "Add", self.add_phrase, kind="red",
                    padx=14).pack(side="left")
        self.refresh_phrases()

    def refresh_shortcuts(self):
        for child in self.shortcut_list.winfo_children():
            child.destroy()
        items = get_shortcuts()
        if not items:
            tk.Label(self.shortcut_list, text="None yet.", bg=PANEL_CARD,
                     fg=PANEL_DIM, font=(PANEL_FONT, 10)).pack(anchor="w")
        for index, item in enumerate(items):
            row = tk.Frame(self.shortcut_list, bg=PANEL_CARD)
            row.pack(anchor="w", pady=2, fill="x")
            tk.Label(row, text="%s   runs   %s" % (
                pretty_combo(item["combo"]), item["command"]),
                bg=PANEL_CARD, fg=PANEL_TEXT, font=(PANEL_FONT, 11)).pack(
                    side="left")
            self.button(row, "Remove", lambda i=index: self.remove_shortcut(i),
                        padx=10).pack(side="left", padx=10)

    def add_shortcut(self):
        combo = self.new_combo["value"]
        command = self.new_command.get().strip()
        if not parse_combo(combo):
            self.status.set("Pick Ctrl, Alt or Shift and a key first.")
            return
        if not command:
            self.status.set("Type the command it should run.")
            return
        items = get_shortcuts() + [{"combo": combo, "command": command}]
        save_setting("shortcuts", items)
        self.new_command.delete(0, "end")
        self.refresh_shortcuts()
        self.status.set("Shortcut added: %s." % pretty_combo(combo))

    def remove_shortcut(self, index):
        items = get_shortcuts()
        if 0 <= index < len(items):
            items.pop(index)
            save_setting("shortcuts", items)
        self.refresh_shortcuts()

    def refresh_phrases(self):
        for child in self.phrase_list.winfo_children():
            child.destroy()
        phrases = get_phrases()
        if not phrases:
            tk.Label(self.phrase_list, text="None yet.", bg=PANEL_CARD,
                     fg=PANEL_DIM, font=(PANEL_FONT, 10)).pack(anchor="w")
        for phrase, command in phrases.items():
            row = tk.Frame(self.phrase_list, bg=PANEL_CARD)
            row.pack(anchor="w", pady=2, fill="x")
            tk.Label(row, text="\"%s\"   does   %s" % (phrase, command),
                     bg=PANEL_CARD, fg=PANEL_TEXT,
                     font=(PANEL_FONT, 11)).pack(side="left")
            self.button(row, "Remove",
                        lambda p=phrase: self.remove_phrase(p),
                        padx=10).pack(side="left", padx=10)

    def add_phrase(self):
        phrase = phrase_key(self.new_phrase.get())
        command = self.new_phrase_cmd.get().strip()
        if not phrase or not command:
            self.status.set("Fill in both boxes.")
            return
        phrases = dict(get_phrases())
        phrases[phrase] = command
        save_setting("phrases", phrases)
        self.new_phrase.delete(0, "end")
        self.new_phrase_cmd.delete(0, "end")
        self.refresh_phrases()
        self.status.set("Phrase added: %s." % phrase)

    def remove_phrase(self, phrase):
        phrases = dict(get_phrases())
        phrases.pop(phrase, None)
        save_setting("phrases", phrases)
        self.refresh_phrases()

    # ---- page: system ----
    def build_appearance(self, page):
        c = self.card(page, "Appearance", "Make the panel yours. The accent "
                      "colour changes the buttons, selections and lines.")
        self.chips(c, list(PANEL_ACCENTS) + ["Custom"], settings.get(
            "panel_accent", "Matte Purple"), self.set_panel_accent,
            columns=4).pack(anchor="w")
        self.switch(c, "Glide between pages", settings.get(
            "page_slide", True), lambda v: save_setting(
                "page_slide", v)).pack(anchor="w", pady=(10, 0))
        self.switch(c, "Header light shimmer", settings.get(
            "header_shimmer", True), lambda v: save_setting(
                "header_shimmer", v)).pack(anchor="w", pady=(6, 0))
        self.switch(c, "Open this panel when Optimus starts", settings.get(
            "open_panel_on_start", False), lambda v: save_setting(
                "open_panel_on_start", v)).pack(anchor="w", pady=(6, 0))

    def set_panel_accent(self, name):
        if name == "Custom":
            from tkinter import colorchooser
            picked = colorchooser.askcolor(color=PANEL_GOLD, parent=self.win,
                                           title="Panel accent")
            if not (picked and picked[1]):
                return
            save_setting("panel_custom", picked[1])
        save_setting("panel_accent", name)
        self.status.set("Applying the new look...")
        self.win.after(200, self.reopen)

    def reopen(self):
        self.close()
        orb_cmds.put(("panel",))

    def set_headphones(self, value):
        save_setting("headphones", bool(value))
        self.status.set("Headphone mode ON: only use it with headphones, or "
                        "Optimus will hear itself and stop mid-sentence."
                        if value else "Headphone mode off.")

    def build_system(self, page):
        self.build_appearance(page)
        c = self.card(page, "Deploy Optimus", "Make Optimus a real app: an icon "
                      "with your emblem on the desktop and in the Start menu. "
                      "Clicking it launches Optimus, or opens this panel if "
                      "it's already running.")
        row = tk.Frame(c, bg=PANEL_CARD)
        row.pack(anchor="w")
        self.button(row, "Add to desktop", lambda: self.make_link(
            "Desktop", "the desktop"), kind="red").pack(side="left")
        self.button(row, "Add to Start menu", lambda: self.make_link(
            "Programs", "the Start menu")).pack(side="left", padx=8)
        self.startup_parent = c
        self.startup_switch = None
        self.put_startup_switch(False)
        threading.Thread(target=self.sync_startup_switch,
                         daemon=True).start()

        c = self.card(page, "Protocols", accent=PANEL_BLUE)
        self.switch(c, "Only answer to my voice (voice lock)", lock_enabled(),
                    lambda v: save_setting("voice_lock", v)).pack(anchor="w")
        self.switch(c, "Mute Optimus", state["muted"], self.set_mute).pack(
            anchor="w", pady=(6, 0))
        self.switch(c, "Headphone mode (talk over Optimus) - headphones only",
                    headphones_on(), self.set_headphones).pack(
                        anchor="w", pady=(6, 0))
        self.switch(c, "Open this panel when Optimus starts",
                    settings.get("open_panel_on_start", False),
                    lambda v: save_setting("open_panel_on_start", v)).pack(
                        anchor="w", pady=(6, 0))

        c = self.card(page, "Base operations")
        row = tk.Frame(c, bg=PANEL_CARD)
        row.pack(anchor="w")
        self.button(row, "Open the Optimus folder", lambda: self.open_path(
            BASE_DIR)).pack(side="left")
        self.button(row, "Quit Optimus", quit_all,
                    kind="red").pack(side="left", padx=8)

    def open_path(self, path):
        try:
            os.startfile(path)
        except Exception as error:
            self.status.set("Couldn't open that: %s" % error)

    def set_mute(self, value):
        state["muted"] = bool(value)
        apply_mute_icon()

    def make_link(self, kind, where):
        self.status.set("Creating the icon...")

        def work():
            try:
                create_shortcut(kind)
                message = "Done. Optimus is now on %s." % where
            except Exception as error:
                message = "Couldn't create the icon: %s" % error
            self.ui_calls.put(lambda: self.status.set(message))

        threading.Thread(target=work, daemon=True).start()

    def set_startup(self, value):
        def work():
            try:
                if value:
                    create_shortcut("Startup")
                    message = "Optimus will start with Windows."
                else:
                    remove_shortcut("Startup")
                    message = "Optimus will no longer start with Windows."
            except Exception as error:
                message = "Couldn't change that: %s" % error
            self.ui_calls.put(lambda: self.status.set(message))

        threading.Thread(target=work, daemon=True).start()

    def put_startup_switch(self, value):
        if self.startup_switch is not None:
            self.startup_switch.destroy()
        self.startup_switch = self.switch(
            self.startup_parent, "Start Optimus when Windows starts", value,
            self.set_startup)
        self.startup_switch.pack(anchor="w", pady=(10, 0))

    def sync_startup_switch(self):
        exists = shortcut_exists("Startup")
        if exists:
            self.ui_calls.put(lambda: self.put_startup_switch(True))


# ======================== cut a sheet of logos into separate logos ========================
SHEET_NAMES = ["S.H.I.E.L.D.", "Hulk", "Captain America", "Spider-Man",
               "Iron Man", "Avengers", "Black Widow", "Captain Marvel",
               "Thor", "Hawkeye", "Doctor Strange"]


def split_logo_sheet(path):
    """Cut a picture that holds many logos on a white background into one
    transparent PNG per logo (saved in the logos folder). Returns the list of
    (label, relative path)."""
    from PIL import Image, ImageDraw, ImageFilter
    sheet = Image.open(path).convert("RGB")
    w, h = sheet.size
    arr = np.asarray(sheet)
    near_white = (arr > 236).all(axis=2)
    # the white that touches the picture's edge is background
    step = 4
    hh, ww = (h // step) * step, (w // step) * step
    blocks = near_white[:hh, :ww].reshape(hh // step, step, ww // step,
                                          step).all(axis=(1, 3))
    reach = np.zeros(blocks.shape, bool)
    todo = collections.deque()
    for sy in range(blocks.shape[0]):
        for sx in (0, blocks.shape[1] - 1):
            if blocks[sy, sx] and not reach[sy, sx]:
                reach[sy, sx] = True
                todo.append((sy, sx))
    for sx in range(blocks.shape[1]):
        for sy in (0, blocks.shape[0] - 1):
            if blocks[sy, sx] and not reach[sy, sx]:
                reach[sy, sx] = True
                todo.append((sy, sx))
    while todo:
        y, x = todo.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if (0 <= ny < blocks.shape[0] and 0 <= nx < blocks.shape[1]
                    and blocks[ny, nx] and not reach[ny, nx]):
                reach[ny, nx] = True
                todo.append((ny, nx))
    outside = np.zeros((h, w), bool)
    outside[:hh, :ww] = np.kron(reach, np.ones((step, step), bool))
    outside &= near_white
    for _ in range(4):          # take in the soft white edge of each logo
        grown = outside.copy()
        grown[1:, :] |= outside[:-1, :]
        grown[:-1, :] |= outside[1:, :]
        grown[:, 1:] |= outside[:, :-1]
        grown[:, :-1] |= outside[:, 1:]
        outside = grown & near_white
    foreground = ~outside
    # find the separate logos on a shrunken map (thin lines stay in)
    small = foreground[:hh, :ww].reshape(hh // step, step, ww // step,
                                         step).any(axis=(1, 3))
    labels = np.zeros(small.shape, np.int32)
    count = 0
    for sy, sx in zip(*np.nonzero(small)):
        if labels[sy, sx]:
            continue
        count += 1
        todo = collections.deque([(sy, sx)])
        labels[sy, sx] = count
        while todo:
            y, x = todo.popleft()
            for ny in (y - 1, y, y + 1):
                for nx in (x - 1, x, x + 1):
                    if (0 <= ny < small.shape[0] and 0 <= nx < small.shape[1]
                            and small[ny, nx] and not labels[ny, nx]):
                        labels[ny, nx] = count
                        todo.append((ny, nx))
    pieces = []
    for number in range(1, count + 1):
        ys, xs = np.nonzero(labels == number)
        if len(ys) < 40:            # specks, not logos
            continue
        pieces.append((int(ys.min()) * step, int(ys.max() + 1) * step,
                       int(xs.min()) * step, int(xs.max() + 1) * step, number))
    # reading order: top to bottom in rows, then left to right
    pieces.sort(key=lambda p: ((p[0] + p[1]) / 2.0, (p[2] + p[3]) / 2.0))
    rows, current = [], []
    for piece in pieces:
        if current and (piece[0] + piece[1]) / 2.0 - (
                current[0][0] + current[0][1]) / 2.0 > 140:
            rows.append(current)
            current = []
        current.append(piece)
    if current:
        rows.append(current)
    ordered = [p for row in rows for p in sorted(row, key=lambda q: q[2])]
    os.makedirs(LOGO_DIR, exist_ok=True)
    result = []
    for index, (y0, y1, x0, x1, number) in enumerate(ordered):
        y1, x1 = min(h, y1), min(w, x1)
        mine = np.kron(labels[y0 // step:y1 // step, x0 // step:x1 // step]
                       == number, np.ones((step, step), bool))
        mine = mine[:y1 - y0, :x1 - x0]
        keep = foreground[y0:y1, x0:x1] & mine
        alpha = Image.fromarray((keep * 255).astype(np.uint8), "L")
        alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))
        tile = sheet.crop((x0, y0, x1, y1)).convert("RGBA")
        tile.putalpha(alpha)
        side = max(tile.size)
        square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        square.paste(tile, ((side - tile.width) // 2,
                            (side - tile.height) // 2))
        square = square.resize((512, 512), Image.LANCZOS)
        label = (SHEET_NAMES[index] if len(ordered) == len(SHEET_NAMES)
                 else "Hero %d" % (index + 1))
        fname = "hero_%02d_%s.png" % (index + 1, re.sub(
            r"[^a-z0-9]+", "_", label.lower()).strip("_"))
        square.save(os.path.join(LOGO_DIR, fname))
        result.append((label, "logos/" + fname))
    return result


# ======================== hero mouse pointer (inside Optimus) ========================
CURSOR_LOOK = {"arrow": "arrow", "hand": "hand2", "key": None, "ok": True,
               "old": {"hand2"}}


def arrow_cursor():
    return CURSOR_LOOK["arrow"]


def hand_cursor():
    return CURSOR_LOOK["hand"]


def write_cur_file(path, image, hotspot):
    """Save an RGBA picture as a Windows .cur mouse pointer file."""
    import struct
    image = image.convert("RGBA")
    w, h = image.size
    pixels = np.asarray(image)[:, :, [2, 1, 0, 3]][::-1]       # BGRA, bottom up
    xor = np.ascontiguousarray(pixels).tobytes()
    mask = bytes(((w + 31) // 32) * 4 * h)
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0,
                         len(xor) + len(mask), 0, 0, 0, 0)
    data = header + xor + mask
    entry = struct.pack("<BBBBHHII", w, h, 0, 0, hotspot[0], hotspot[1],
                        len(data), 22)
    with open(path, "wb") as handle:
        handle.write(struct.pack("<HHH", 0, 2, 1) + entry + data)


def build_cursor_image(emblem_path, hand=False):
    """An arrow with the chosen hero emblem next to it (48 px)."""
    from PIL import Image, ImageDraw
    pa, pb = theme_colors()
    size, scale = 48, 4
    big = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)

    def px(*values):
        return tuple(v * scale for v in values)

    cx, cy, r = 31, 31, 14
    if hand:
        d.ellipse(px(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3),
                  fill=pb)
        for k in range(8):
            a = math.radians(k * 45 + 22)
            d.ellipse(px(cx + math.cos(a) * (r + 6) - 1.5,
                         cy + math.sin(a) * (r + 6) - 1.5,
                         cx + math.cos(a) * (r + 6) + 1.5,
                         cy + math.sin(a) * (r + 6) + 1.5), fill="#ffffff")
    d.ellipse(px(cx - r, cy - r, cx + r, cy + r), fill="#0a1126")
    d.ellipse(px(cx - r, cy - r, cx + r, cy + r), outline=pa,
              width=2 * scale)
    try:
        logo = prepare_logo(emblem_path).convert("RGBA")
        inner = int((r - 2) * 2 * scale)
        logo = logo.resize((inner, inner), Image.LANCZOS)
        big.alpha_composite(logo, (int((cx - r + 2) * scale),
                                   int((cy - r + 2) * scale)))
    except Exception:
        pass
    arrow = [(2, 2), (2, 31), (9, 24), (14, 36), (19, 34), (14, 23),
             (24, 23)]
    d.polygon([px(*p) for p in arrow], fill="#0a1126", outline="#0a1126",
              width=5 * scale // 2)
    d.polygon([px(*p) for p in arrow], fill=pa, outline="#ffffff",
              width=scale + 2)
    return big.resize((size, size), Image.LANCZOS)


def _cursor_works(spec):
    """True if this system accepts the pointer file (checked, never assumed)."""
    try:
        probe = tk.Frame(tk._default_root)
        probe.configure(cursor=spec)
        probe.destroy()
        return True
    except Exception:
        return False


def refresh_cursor_look():
    """Make the .cur files for the chosen emblem and switch the pointer."""
    if not CURSOR_LOOK["ok"] or not settings.get("hero_pointer", True):
        return False
    try:
        import hashlib
        rel = settings.get("cursor_emblem")
        path = os.path.join(BASE_DIR, rel) if rel else current_logo_path()
        if not os.path.exists(path):
            path = current_logo_path()
        pa, pb = theme_colors()
        tag = hashlib.md5(("%s|%s|%s|%s" % (path, os.path.getmtime(path),
                                            pa, pb)).encode()).hexdigest()[:8]
        if tag == CURSOR_LOOK["key"]:
            return False
        folder = os.path.join(BASE_DIR, "cursors")
        os.makedirs(folder, exist_ok=True)
        arrow = os.path.join(folder, "arrow_%s.cur" % tag)
        hand = os.path.join(folder, "hand_%s.cur" % tag)
        if not os.path.exists(arrow):
            write_cur_file(arrow, build_cursor_image(path), (2, 2))
        if not os.path.exists(hand):
            write_cur_file(hand, build_cursor_image(path, True), (2, 2))
        def adopt(files):
            for spec_format in ("@%s", "@{%s}"):
                specs = [spec_format % f.replace("\\", "/") for f in files]
                if all(_cursor_works(sp) for sp in specs):
                    return specs
            return None

        found = adopt((arrow, hand))
        if found is None:      # paths with odd characters: try a plain folder
            plain = os.path.join(os.environ.get("PUBLIC", BASE_DIR),
                                 "OptimusCursors")
            try:
                os.makedirs(plain, exist_ok=True)
                copies = []
                for f in (arrow, hand):
                    target = os.path.join(plain, os.path.basename(f))
                    shutil.copy2(f, target)
                    copies.append(target)
                found = adopt(copies)
            except OSError:
                found = None
        if found is None:
            CURSOR_LOOK["ok"] = False
            print("This system doesn't accept the hero pointer file, so the "
                  "normal pointer stays.")
            return False
        arrow_spec, hand_spec = found
        CURSOR_LOOK["old"] |= {CURSOR_LOOK["arrow"], CURSOR_LOOK["hand"]}
        CURSOR_LOOK["arrow"] = arrow_spec
        CURSOR_LOOK["hand"] = hand_spec
        CURSOR_LOOK["key"] = tag
        return True
    except Exception as error:
        print("Hero pointer unavailable:", error)
        return False


def apply_cursor_look(widget):
    """Give a window and everything in it the hero pointer."""
    if not settings.get("hero_pointer", True) or not CURSOR_LOOK["ok"]:
        return

    def walk(w):
        try:
            current = str(w.cget("cursor"))
        except tk.TclError:
            current = None
        if current is not None and (current in CURSOR_LOOK["old"]):
            w.configure(cursor=CURSOR_LOOK["hand"])
        for child in w.winfo_children():
            walk(child)

    try:
        widget.configure(cursor=CURSOR_LOOK["arrow"])
        walk(widget)
    except tk.TclError as error:
        CURSOR_LOOK["ok"] = False
        CURSOR_LOOK["arrow"], CURSOR_LOOK["hand"] = "arrow", "hand2"
        print("Windows refused the hero pointer, using the normal one:", error)
        try:
            widget.configure(cursor="arrow")
            walk(widget)
        except tk.TclError:
            pass


# ======================== flying cursor and click effects ========================
CURSOR_STYLES = ("Hero Cursor", "Sky Jet", "Comet", "Custom sprite", "Off")
CLICK_STYLES = ("Burst", "Sparks", "Ripple", "Off")
SPRITE_FILE = "cursor_sprite.png"    # your own picture, pointing to the right
JET_BODY = [(1.0, 0), (0.1, 0.16), (-0.6, 0.62), (-0.45, 0.12), (-0.62, 0),
            (-0.45, -0.12), (-0.6, -0.62), (0.1, -0.16)]
JET_WING = [(0.05, 0.2), (-0.45, 0.52), (-0.38, 0.22)]
JET_CANOPY = [(0.6, 0), (0.18, 0.1), (0.02, 0), (0.18, -0.1)]


def make_click_through(win, key=None):
    """Let clicks pass through this window, and make its key colour see-through."""
    try:
        user32 = ctypes.windll.user32
        win.update_idletasks()
        hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
        style = user32.GetWindowLongW(hwnd, -20)
        user32.SetWindowLongW(
            hwnd, -20, style | 0x80000 | 0x20 | 0x80 | 0x08000000)
        if key:
            red, green, blue = (int(key[i:i + 2], 16) for i in (1, 3, 5))
            user32.SetLayeredWindowAttributes(
                hwnd, red | (green << 8) | (blue << 16), 255, 0x1)
    except Exception:
        pass


def _heading_step(current, wanted, amount):
    diff = (wanted - current + math.pi) % (2 * math.pi) - math.pi
    return current + diff * min(1.0, amount)


class CursorFX:
    """A tiny hero that flies after your mouse, plus click effects."""
    HALF = 170

    def __init__(self, root, key):
        self.root = root
        self.key = key
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        for attr, value in (("-topmost", True), ("-transparentcolor", key)):
            try:
                self.win.attributes(attr, value)
            except Exception:
                pass
        self.win.configure(bg=key)
        side = self.HALF * 2
        self.canvas = tk.Canvas(self.win, width=side, height=side, bg=key,
                                highlightthickness=0)
        self.canvas.pack()
        self.win.geometry("%dx%d+0+0" % (side, side))
        make_click_through(self.win, key)
        px, py = root.winfo_pointerxy()
        self.x, self.y = float(px) + 40, float(py) + 40
        self.vx = self.vy = 0.0
        self.heading = 0.0
        self.roll = 0.0
        self.roll_v = 0.0
        self.trail = collections.deque(maxlen=60)
        self.sparks = []
        self.ripples = []
        self.last_cursor = (px, py)
        self.last_move = time.time()
        self.down = (False, False)
        self.orbit = 0.0
        self.shown = True
        self.sprites = {}
        self.sprite_base = None
        self.sprite_checked = False
        self.last_top = 0.0
        self.areas = None       # returns the Optimus windows' rectangles

    def inside_optimus(self, px, py):
        try:
            rects = self.areas() if self.areas else []
        except Exception:
            rects = []
        return any(l <= px <= l + w and t <= py <= t + h
                   for l, t, w, h in rects)

    # ---- input ----
    def clicks(self):
        try:
            left = bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
            right = bool(ctypes.windll.user32.GetAsyncKeyState(0x02) & 0x8000)
        except Exception:
            return False, False, (False, False)
        return left and not self.down[0], right and not self.down[1], \
            (left, right)

    def burst(self, now, px, py, colors):
        style = settings.get("click_style", "Burst")
        if style == "Off":
            return
        pa, pb = colors
        self.ripples.append((now, px, py, style))
        count = {"Burst": 26, "Sparks": 34, "Ripple": 0}.get(style, 20)
        for _ in range(count):
            ang = random.uniform(0, 2 * math.pi)
            speed = random.uniform(90, 330 if style == "Sparks" else 240)
            self.sparks.append({
                "x": px, "y": py, "vx": math.cos(ang) * speed,
                "vy": math.sin(ang) * speed, "t0": now,
                "life": random.uniform(0.35, 0.8),
                "col": random.choice((pa, pb, "#ffffff")),
                "r": random.uniform(1.6, 3.6),
                "star": random.random() < 0.4})

    # ---- one frame ----
    def update(self, now, dt):
        style = settings.get("cursor_style", "Hero Cursor")
        if style == "Off":
            if self.shown:
                self.win.withdraw()
                self.shown = False
            return
        px, py = self.root.winfo_pointerxy()
        if (settings.get("cursor_scope", "Optimus only") != "Whole screen"
                and not self.inside_optimus(px, py)):
            if self.shown:      # outside Optimus: stay completely hidden
                self.win.withdraw()
                self.shown = False
                self.down = (False, False)
            self.x, self.y = float(px) + 26, float(py) + 30
            self.vx = self.vy = 0.0
            self.trail.clear()
            return
        if not self.shown:
            self.win.deiconify()
            make_click_through(self.win, self.key)
            self.shown = True
        colors = theme_colors()
        pa, pb = colors
        lclick, rclick, self.down = self.clicks()
        if lclick or rclick:
            self.burst(now, px, py, colors)
            self.roll_v = 16.0 if style != 'Hero Cursor' else 0.0
            self.vx += random.uniform(-260, 260)
            self.vy += random.uniform(-260, 260)
        if math.hypot(px - self.last_cursor[0], py - self.last_cursor[1]) > 2:
            self.last_move = now
        self.last_cursor = (px, py)

        # where the hero wants to be: beside the pointer, or looping round it
        idle = now - self.last_move
        if idle > 2.2:
            self.orbit += dt * 1.7
            r = 58 + 14 * math.sin(now * 0.9)
            tx = px + math.cos(self.orbit) * r
            ty = py + math.sin(self.orbit * 1.0) * r * 0.72
        else:
            self.orbit = math.atan2(self.y - py, self.x - px)
            tx, ty = px + 26, py + 30
        if style == "Hero Cursor":
            # the pointer itself is the hero: just glow, trail and orbit it
            self.vx, self.vy = (px - self.x) / max(dt, 0.001), (
                py - self.y) / max(dt, 0.001)
            self.x, self.y = float(px), float(py)
            speed = min(2600.0, math.hypot(self.vx, self.vy))
            self.vx = self.vy = 0.0
            self.roll_v = 0.0
        else:
            k, damp = 70.0, 11.0
            self.vx += ((tx - self.x) * k - self.vx * damp) * dt
            self.vy += ((ty - self.y) * k - self.vy * damp) * dt
            speed = math.hypot(self.vx, self.vy)
        if style != "Hero Cursor":
            if speed > 2600:
                self.vx, self.vy = (self.vx * 2600 / speed,
                                    self.vy * 2600 / speed)
                speed = 2600
            self.x += self.vx * dt
            self.y += self.vy * dt
        if speed > 45 and style != "Hero Cursor":
            self.heading = _heading_step(self.heading,
                                         math.atan2(self.vy, self.vx),
                                         14 * dt)
        self.roll += self.roll_v * dt
        self.roll_v *= max(0.0, 1 - 3.5 * dt)
        if abs(self.roll_v) < 0.3:
            self.roll = (self.roll + math.pi) % (2 * math.pi) - math.pi
            self.roll *= max(0.0, 1 - 8 * dt)

        # trail
        self.trail.append((self.x, self.y, now))
        span = 0.12 + 0.7 * float(settings.get("trail_length", 60)) / 100.0
        while self.trail and now - self.trail[0][2] > span:
            self.trail.popleft()

        # window follows the hero (and keeps the pointer in view)
        wx, wy = self.x, self.y
        if math.hypot(self.x - px, self.y - py) < self.HALF - 60:
            wx, wy = (self.x + px) / 2.0, (self.y + py) / 2.0
        left = int(wx - self.HALF)
        top = int(wy - self.HALF)
        self.win.geometry("+%d+%d" % (left, top))
        if now - self.last_top > 3:
            self.last_top = now
            try:
                self.win.attributes("-topmost", True)
            except Exception:
                pass
        self.draw(now, dt, left, top, style, speed, colors)

    # ---- drawing ----
    def draw(self, now, dt, left, top, style, speed, colors):
        c = self.canvas
        key = self.key
        pa, pb = colors
        c.delete("all")

        def local(x, y):
            return x - left, y - top

        # trail
        pts = list(self.trail)
        thick = 2.0 + float(settings.get("cursor_size", 22)) / 7.0
        for i in range(1, len(pts)):
            frac = i / float(len(pts))
            (x0, y0, _), (x1, y1, _) = pts[i - 1], pts[i]
            ax, ay = local(x0, y0)
            bx, by = local(x1, y1)
            col = mix_color(mix_color(pb, pa, frac), key, 1 - frac * 0.9)
            c.create_line(ax, ay, bx, by, fill=col, width=max(1, thick * frac),
                          capstyle="round")

        # click ripples
        self.ripples = [r for r in self.ripples if now - r[0] < 0.7]
        for t0, rx, ry, kind in self.ripples:
            age = (now - t0) / 0.7
            x, y = local(rx, ry)
            for n, col in enumerate((pa, pb)):
                rr = 8 + age * (70 if kind == "Ripple" else 52) * (1 - 0.25 * n)
                c.create_oval(x - rr, y - rr, x + rr, y + rr,
                              outline=mix_color(col, key, age), width=3 - n)

        # sparks
        alive = []
        for s in self.sparks:
            age = now - s["t0"]
            if age >= s["life"]:
                continue
            s["x"] += s["vx"] * dt
            s["y"] += s["vy"] * dt
            s["vx"] *= 1 - 2.2 * dt
            s["vy"] *= 1 - 2.2 * dt
            x, y = local(s["x"], s["y"])
            fade = age / s["life"]
            col = mix_color(s["col"], key, fade)
            r = s["r"] * (1 - 0.5 * fade)
            if s["star"]:
                c.create_polygon(x, y - 2 * r, x + r * 0.6, y - r * 0.6,
                                 x + 2 * r, y, x + r * 0.6, y + r * 0.6, x,
                                 y + 2 * r, x - r * 0.6, y + r * 0.6,
                                 x - 2 * r, y, x - r * 0.6, y - r * 0.6,
                                 fill=col, outline="")
            else:
                c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
            alive.append(s)
        self.sparks = alive[-120:]

        # the hero
        x, y = local(self.x, self.y)
        s = float(settings.get("cursor_size", 22))
        if style == "Hero Cursor":
            spin = now * 3.2
            for n in range(3):
                a = spin + n * 2.0944
                orbit = 22 + 3 * math.sin(now * 2 + n)
                for tail in range(5):
                    b = a - tail * 0.16
                    ox, oy = x + math.cos(b) * orbit, y + math.sin(b) * orbit
                    r = max(0.8, 3.2 - tail * 0.55)
                    col = mix_color(pa if n % 2 == 0 else pb, key,
                                    tail * 0.2)
                    c.create_oval(ox - r, oy - r, ox + r, oy + r, fill=col,
                                  outline="")
        elif style == "Comet":
            for rr, col in ((s * 0.95, mix_color(pb, key, 0.7)),
                            (s * 0.62, mix_color(pa, key, 0.35))):
                c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=col,
                              outline="")
            r = s * 0.34
            c.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff",
                          outline=pa, width=2)
        elif style == "Custom sprite" and self.draw_sprite(c, x, y, s):
            pass
        else:
            self.draw_jet(c, x, y, s, speed, colors)

    def draw_jet(self, c, x, y, s, speed, colors):
        pa, pb = colors
        ca, sa = math.cos(self.heading), math.sin(self.heading)
        flat = math.cos(self.roll)

        def shape(points):
            out = []
            for px, py in points:
                py *= flat
                out.extend((x + (px * ca - py * sa) * s,
                            y + (px * sa + py * ca) * s))
            return out

        flame = s * (0.5 + min(speed, 1500) / 700.0) * (
            0.85 + 0.3 * random.random())
        for side in (-1, 1):
            c.create_polygon(shape([(-0.6, side * 0.2), (-0.6 - flame / s,
                                                         side * 0.1),
                                    (-0.6, side * 0.02)]),
                             fill=pb, outline="")
            c.create_polygon(shape([(-0.6, side * 0.15),
                                    (-0.6 - flame / s * 0.55, side * 0.1),
                                    (-0.6, side * 0.05)]),
                             fill="#ffffff", outline="")
        c.create_polygon(shape(JET_BODY), fill=pa, outline="#ffffff", width=1)
        for side in (-1, 1):
            c.create_polygon(shape([(px, py * side) for px, py in JET_WING]),
                             fill=pb, outline="")
        c.create_polygon(shape(JET_CANOPY), fill="#d8f0ff", outline=pb)

    def draw_sprite(self, c, x, y, s):
        from PIL import Image, ImageTk
        if not self.sprite_checked:
            self.sprite_checked = True
            path = os.path.join(BASE_DIR, SPRITE_FILE)
            try:
                if os.path.exists(path):
                    self.sprite_base = Image.open(path).convert("RGBA")
            except Exception as error:
                print("Cursor sprite unavailable:", error)
        if self.sprite_base is None:
            return False
        degrees = int(round(-math.degrees(self.heading) / 6.0)) * 6
        side = int(s * 3.2)
        cache_key = (degrees, side)
        photo = self.sprites.get(cache_key)
        if photo is None:
            if len(self.sprites) > 150:
                self.sprites.clear()
            img = self.sprite_base.copy()
            img.thumbnail((side, side), Image.LANCZOS)
            img = img.rotate(degrees, resample=Image.BICUBIC, expand=True)
            back = Image.new("RGB", img.size, (1, 2, 3))
            back.paste(img, (0, 0), img)
            photo = ImageTk.PhotoImage(back)
            self.sprites[cache_key] = photo
        c.create_image(x, y, image=photo)
        return True


# ======================== full-screen cinematic effects ========================
SCREEN_FX = ["Vibranium Pulse", "Hex Grid", "Cinema Title", "Orbit Lock",
             "Converge"]
SCREEN_FX_DURATION = {"Vibranium Pulse": 4.6, "Hex Grid": 4.6,
                      "Cinema Title": 4.8, "Orbit Lock": 4.8,
                      "Converge": 4.8}
SCREEN_FX_SCENE = {"Vibranium Pulse": "scene_pulse", "Hex Grid": "scene_hex",
                   "Cinema Title": "scene_cinema", "Orbit Lock": "scene_lock",
                   "Converge": "scene_converge"}


def _ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _spaced(text):
    return "   ".join(" ".join(w) for w in text.split(" "))


class ScreenFX:
    """Quiet, cinematic effects drawn over the screen for a few seconds in
    your orb colours. Click-through, and a click anywhere ends them."""
    BACK = "#000000"

    def __init__(self, root):
        self.root = root
        self.win = None
        self.canvas = None
        self.name = None
        self.start = 0.0
        self.data = {}
        self.photos = []
        self.last_alpha = -1.0

    def busy(self):
        return self.win is not None

    def play(self, name=None):
        if self.win is not None:
            return
        pick = name or settings.get("screen_fx", "Random")
        if pick == "Off":
            return
        if pick not in SCREEN_FX:
            pick = random.choice(SCREEN_FX)
        w = self.root.winfo_screenwidth()
        h = self.root.winfo_screenheight()
        self.w, self.h = w, h
        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)
        self.win.geometry("%dx%d+0+0" % (w, h))
        self.win.configure(bg=self.BACK)
        try:
            self.win.attributes("-topmost", True)
            self.win.attributes("-alpha", 0.0)
        except Exception:
            pass
        self.canvas = tk.Canvas(self.win, width=w, height=h, bg=self.BACK,
                                highlightthickness=0)
        self.canvas.pack()
        self.win.bind("<Button-1>", lambda e: self.stop())
        make_click_through(self.win)
        self.name = pick
        self.start = time.time()
        self.data = {}
        self.photos = []
        self.pa, self.pb = theme_colors()
        self.logo = self.emblem(150)
        self.last_alpha = -1.0
        self.tick()

    def stop(self):
        win, self.win = self.win, None
        self.canvas = None
        self.photos = []
        self.logo = None
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass

    def tick(self):
        if self.win is None:
            return
        try:
            began = time.time()
            t = began - self.start
            total = SCREEN_FX_DURATION[self.name]
            if t >= total:
                self.stop()
                return
            # only touch the window's transparency while it really fades
            alpha = round(min(1.0, t / 0.5, (total - t) / 0.8) * 0.9 / 0.03) * 0.03
            alpha = max(0.0, min(0.9, alpha))
            if alpha != self.last_alpha:
                self.last_alpha = alpha
                self.win.attributes("-alpha", alpha)
            self.canvas.delete("all")
            getattr(self, SCREEN_FX_SCENE[self.name])(t, self.canvas,
                                                       self.w, self.h)
            self.canvas.update_idletasks()
            spent = int((time.time() - began) * 1000)
            self.win.after(max(4, 33 - spent), self.tick)
        except Exception as error:
            print("Screen effect problem:", error)
            self.stop()

    # ---- helpers ----
    def emblem(self, size):
        try:
            from PIL import Image, ImageTk
            img = prepare_logo(current_logo_path()).convert("RGBA")
            photo = ImageTk.PhotoImage(img.resize((size, size),
                                                  Image.LANCZOS))
            self.photos.append(photo)
            return photo
        except Exception:
            return None

    def fade(self, color, k):
        return mix_color(self.BACK, color, max(0.0, min(1.0, k)))

    def text(self, c, text, x, y, k, size=22, color="#f2eef8", style="normal"):
        c.create_text(x, y, text=text, fill=self.fade(color, k),
                      font=(PANEL_FONT, size, style))

    def hair(self, c, x0, x1, y, k, color=None):
        c.create_line(x0, y, x1, y, fill=self.fade(color or self.pa, k),
                      width=1)

    # ---- scenes ----
    def scene_pulse(self, t, c, w, h):
        cx, cy = w / 2.0, h / 2.0
        reach = min(w, h) * 0.55
        for i in range(5):
            age = (t - 0.25 - i * 0.42) / 2.4
            if 0 < age < 1:
                r = _ease(age) * reach
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              outline=self.fade(self.pa if i % 2 == 0
                                                else self.pb, 1 - age),
                              width=2 if i == 0 else 1)
        if self.logo is not None and t > 0.3:
            c.create_image(cx, cy, image=self.logo)
        k = _ease((t - 1.0) / 0.8)
        self.text(c, _spaced("OPTIMUS ONLINE"), cx, cy + 150, k, 20)
        half = 160 * _ease((t - 0.9) / 1.0)
        self.hair(c, cx - half, cx + half, cy + 182, 1)

    def scene_hex(self, t, c, w, h):
        cx, cy = w / 2.0, h / 2.0
        r = 38
        dx, dy = r * 1.5, r * math.sqrt(3) / 2.0
        front = t * 0.30 * max(w, h)
        band = 260.0
        cols = int(w / dx) + 3
        rows = int(h / (2 * dy)) + 3
        for i in range(-1, cols):
            for j in range(-1, rows):
                x = i * dx
                y = j * 2 * dy + (dy if i % 2 else 0)
                d = math.hypot(x - cx, y - cy)
                k = 1 - abs(d - front) / band
                if k <= 0.04:
                    continue
                k *= 0.9 * max(0.0, 1 - max(0, t - 3.4) / 1.2)
                pts = []
                for a in range(6):
                    ang = math.radians(60 * a)
                    pts += [x + (r - 3) * math.cos(ang),
                            y + (r - 3) * math.sin(ang)]
                c.create_polygon(pts, outline=self.fade(
                    self.pa if (i + j) % 3 else self.pb, k), fill="",
                    width=1)
        k = _ease((t - 1.3) / 0.7) * min(1.0, (4.6 - t) / 0.6)
        self.text(c, _spaced("SYSTEMS ONLINE"), cx, cy, k, 24)
        half = 120 * _ease((t - 1.2) / 0.9)
        self.hair(c, cx - half, cx + half, cy + 30, k)

    def scene_cinema(self, t, c, w, h):
        cx, cy = w / 2.0, h / 2.0
        bar = h * 0.15 * _ease(t / 0.9) * (
            1 - _ease((t - 4.0) / 0.7))
        c.create_rectangle(0, 0, w, bar, fill="#000000", outline="")
        c.create_rectangle(0, h - bar, w, h, fill="#000000", outline="")
        c.create_line(0, bar, w, bar, fill=self.fade(self.pa, 0.7))
        c.create_line(0, h - bar, w, h - bar, fill=self.fade(self.pa, 0.7))
        k = _ease((t - 1.0) / 1.0)
        self.text(c, _spaced("ASSEMBLE"), cx, cy, k, 54, "#f2eef8")
        sweep = (t - 1.0) / 1.4
        if 0 < sweep < 1:
            x = cx - 380 + sweep * 760
            c.create_line(x, cy - 50, x, cy + 50, fill=self.fade(
                "#ffffff", 0.8), width=2)
        line = QUOTES[int(self.data.setdefault("q", random.randrange(
            len(QUOTES))))]
        self.text(c, line, cx, cy + 66, _ease((t - 2.0) / 0.8), 14,
                  self.pb, "italic")

    def scene_lock(self, t, c, w, h):
        cx, cy = w / 2.0, h / 2.0
        grow = _ease(t / 1.0)
        for i, (rad, speed, count) in enumerate(((95, 70, 3), (135, -45, 4),
                                                  (178, 28, 6))):
            r = rad * grow
            col = self.fade(self.pa if i != 1 else self.pb, 0.9)
            span = 360.0 / count
            for s in range(count):
                c.create_arc(cx - r, cy - r, cx + r, cy + r,
                             start=(t * speed + s * span) % 360,
                             extent=span * 0.62, style="arc", outline=col,
                             width=2 if i != 1 else 1)
        r = 205 * grow
        for deg in range(0, 360, 6):
            a = math.radians(deg + t * 6)
            ln = 12 if deg % 30 == 0 else 5
            c.create_line(cx + math.cos(a) * r, cy + math.sin(a) * r,
                          cx + math.cos(a) * (r + ln),
                          cy + math.sin(a) * (r + ln),
                          fill=self.fade(self.pa, 0.55))
        if self.logo is not None:
            c.create_image(cx, cy, image=self.logo)
        k = _ease((t - 1.4) / 0.7)
        self.text(c, _spaced("IDENTITY CONFIRMED"), cx, cy + 250, k, 18)
        self.text(c, "Optimus is ready.", cx, cy + 284, k, 12, self.pb)

    def scene_converge(self, t, c, w, h):
        cx, cy = w / 2.0, h / 2.0
        d = self.data
        if "dots" not in d:
            d["dots"] = []
            for i in range(180):
                ang = random.uniform(0, 6.2832)
                far = max(w, h) * random.uniform(0.7, 1.0)
                d["dots"].append((cx + math.cos(ang) * far,
                                  cy + math.sin(ang) * far,
                                  ang, random.uniform(0.0, 0.7),
                                  random.choice((self.pa, self.pb))))
        ring = 150
        for sx, sy, ang, delay, col in d["dots"]:
            k = _ease((t - delay) / 2.0)
            tx = cx + math.cos(ang) * ring
            ty = cy + math.sin(ang) * ring
            x, y = sx + (tx - sx) * k, sy + (ty - sy) * k
            if t > 3.0:
                spread = (t - 3.0) * 38
                x += math.cos(ang) * spread
                y += math.sin(ang) * spread
            size = 2 if k < 1 else 1.5
            c.create_oval(x - size, y - size, x + size, y + size,
                          fill=self.fade(col, 0.5 + 0.5 * k), outline="")
        if t > 2.0:
            kk = _ease((t - 2.0) / 1.0) * max(0.0, 1 - (t - 3.8) / 0.8)
            c.create_oval(cx - ring, cy - ring, cx + ring, cy + ring,
                          outline=self.fade(self.pa, kk * 0.8), width=1)
        k = _ease((t - 2.2) / 0.8) * min(1.0, (4.8 - t) / 0.6)
        self.text(c, _spaced("ALL SYSTEMS NOMINAL"), cx, cy, k, 20)


# ======================== your Marvel logo sheet, built in ========================
HERO_LOGO_DATA = {}   # Marvel artwork is not included in the public version


def install_hero_logos():
    """Put the Marvel logos from your sheet into the logos folder (once)."""
    try:
        import base64 as _b64
        os.makedirs(LOGO_DIR, exist_ok=True)
        for name, data in HERO_LOGO_DATA.items():
            path = os.path.join(LOGO_DIR, name)
            if not os.path.exists(path):
                raw = _b64.b64decode("".join(data))
                with open(path, "wb") as f:
                    f.write(raw)
        if not settings.get("logo_file") and not settings.get("hero_set"):
            settings["hero_set"] = True
            save_setting("logo_file", "logos/hero_06_avengers.png")
    except Exception as error:
        print("Couldn't install the hero logos:", error)


# ======================== keys, shortcuts and phrases ========================
# Every key you can pick as the push-to-talk key (or in a shortcut).
KEY_CODES = {"rightctrl": 0xA3, "leftctrl": 0xA2, "rightalt": 0xA5,
             "leftalt": 0xA4, "rightshift": 0xA1, "capslock": 0x14,
             "scrolllock": 0x91, "numlock": 0x90, "pause": 0x13,
             "insert": 0x2D, "home": 0x24, "end": 0x23, "pageup": 0x21,
             "pagedown": 0x22, "middlemouse": 0x04, "mousebutton4": 0x05,
             "mousebutton5": 0x06}
for _n in range(1, 13):
    KEY_CODES["f%d" % _n] = 0x6F + _n
PTT_CHOICES = ["rightctrl", "leftctrl", "rightalt", "leftalt", "rightshift",
               "capslock", "scrolllock", "pause", "insert", "home", "end",
               "pageup", "pagedown", "middlemouse", "mousebutton4",
               "mousebutton5"] + ["f%d" % n for n in range(1, 13)]

# keys that can go into a shortcut like Ctrl+Alt+O
COMBO_KEYS = {"space": 0x20, "insert": 0x2D, "delete": 0x2E, "home": 0x24,
              "end": 0x23, "pageup": 0x21, "pagedown": 0x22, "up": 0x26,
              "down": 0x28, "left": 0x25, "right": 0x27}
for _c in "abcdefghijklmnopqrstuvwxyz0123456789":
    COMBO_KEYS[_c] = ord(_c.upper())
for _n in range(1, 13):
    COMBO_KEYS["f%d" % _n] = 0x6F + _n
COMBO_MODS = (("ctrl", 0x11), ("alt", 0x12), ("shift", 0x10))
COMBO_KEY_LIST = (list("abcdefghijklmnopqrstuvwxyz0123456789")
                  + ["f%d" % n for n in range(1, 13)]
                  + ["space", "insert", "delete", "home", "end", "pageup",
                     "pagedown", "up", "down", "left", "right"])

HOTKEY_ACTIONS = [   # (id, label, default shortcut)
    ("panel", "Open the control panel", "ctrl+alt+o"),
    ("wake", "Wake Optimus", "ctrl+alt+w"),
    ("stop", "Stop speaking", "ctrl+alt+s"),
    ("mute", "Mute / unmute", "ctrl+alt+m"),
    ("shot", "Take a screenshot", "ctrl+alt+p"),
    ("flier", "Show / hide the flying cursor", "ctrl+alt+f"),
    ("lock", "Voice lock on / off", "ctrl+alt+l"),
    ("assemble", "Avengers, assemble! (screen animation)", "ctrl+alt+a"),
    ("hud", "Open / close the dashboard", "ctrl+alt+d"),
]


def ptt_vk():
    """The push-to-talk key code right now (0 = turned off)."""
    return KEY_CODES.get(str(settings.get("ptt_key", PTT_KEY)).lower(), 0)


def headphones_on():
    return bool(settings.get("headphones", HEADPHONES_MODE))


def parse_combo(text):
    """'ctrl+alt+o' -> (frozenset({'ctrl','alt'}), 0x4F). None if not valid."""
    parts = [p.strip().lower() for p in str(text or "").split("+") if p.strip()]
    if not parts or parts[-1] not in COMBO_KEYS:
        return None
    mods = frozenset(p for p in parts[:-1] if p in ("ctrl", "alt", "shift"))
    if not mods:
        return None     # always needs Ctrl, Alt or Shift so typing is safe
    return mods, COMBO_KEYS[parts[-1]]


def build_combo(mods, key):
    names = [m for m, _ in COMBO_MODS if m in mods]
    return "+".join(names + [key]) if key and names else ""


def pretty_combo(text):
    return " + ".join(p.capitalize() if len(p) > 1 else p.upper()
                      for p in str(text).split("+")) if text else "Off"


def get_hotkeys():
    """{action id: shortcut text} with your changes on top of the defaults."""
    keys = {name: combo for name, label, combo in HOTKEY_ACTIONS}
    keys.update(settings.get("hotkeys") or {})
    return keys


def get_shortcuts():
    items = settings.get("shortcuts") or []
    return [s for s in items if isinstance(s, dict)
            and s.get("combo") and s.get("command")]


def get_phrases():
    items = settings.get("phrases") or {}
    return items if isinstance(items, dict) else {}


def phrase_key(text):
    return " ".join(re.sub(r"[^\w\s]", " ", str(text).lower()).split())


def expand_phrase(command):
    """If you set up 'work mode' -> 'open chrome', turn one into the other."""
    target = get_phrases().get(phrase_key(command))
    return phrase_key(target) if target else command


def combo_down(mods, vk):
    if not key_down(vk):
        return False
    for name, code in COMBO_MODS:
        if (name in mods) != key_down(code):
            return False
    return True


def toggle_flier():
    current = settings.get("cursor_style", "Hero Cursor")
    if current == "Off":
        save_setting("cursor_style", settings.get("cursor_style_last")
                     or "Hero Cursor")
    else:
        save_setting("cursor_style_last", current)
        save_setting("cursor_style", "Off")


def apply_mute_icon():
    icon = tray_ref.get("icon")
    if icon is not None and tray_ref.get("on") is not None:
        try:
            icon.icon = tray_ref["off"] if state["muted"] else tray_ref["on"]
        except Exception:
            pass


def run_hotkey_action(name):
    if name == "panel":
        orb_cmds.put(("panel",))
    elif name == "wake":
        wake_queue.put("wake")
    elif name == "stop":
        stop_speaking()
    elif name == "mute":
        toggle_mute_state()
        apply_mute_icon()
    elif name == "shot":
        typed_queue.put(("take a screenshot", True))
    elif name == "flier":
        toggle_flier()
    elif name == "lock":
        toggle_lock_state()
    elif name == "assemble":
        choice = settings.get("screen_fx", "Random")
        orb_cmds.put(("assemble", None if choice == "Random" else choice))
    elif name == "hud":
        orb_cmds.put(("hud", "toggle", None))


def hotkey_loop():
    """Watches for your shortcuts, in any app."""
    held = set()
    while True:
        try:
            bindings = []
            for name, combo in get_hotkeys().items():
                parsed = parse_combo(combo)
                if parsed:
                    bindings.append(("a:" + name, parsed))
            for index, item in enumerate(get_shortcuts()):
                parsed = parse_combo(item["combo"])
                if parsed:
                    bindings.append(("s:%d" % index, parsed))
            for ident, (mods, vk) in bindings:
                down = combo_down(mods, vk)
                if down and ident not in held:
                    held.add(ident)
                    kind, _, ref = ident.partition(":")
                    if kind == "a":
                        run_hotkey_action(ref)
                    else:
                        item = get_shortcuts()[int(ref)]
                        typed_queue.put((item["command"], True))
                elif not down:
                    held.discard(ident)
        except Exception as error:
            print("Shortcut watcher problem:", error)
            time.sleep(2)
        time.sleep(0.05)


# ======================== desktop app (shortcuts) ========================
APP_NAME = "Optimus"


def make_icon_file():
    """optimus.ico, drawn from the logo you picked."""
    from PIL import Image
    path = os.path.join(BASE_DIR, "optimus.ico")
    logo = prepare_logo(current_logo_path()).convert("RGBA")
    logo = logo.resize((256, 256), Image.LANCZOS)
    logo.save(path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64),
                                         (48, 48), (32, 32), (16, 16)])
    return path


def launcher_exe():
    """pythonw.exe runs Optimus without a black window."""
    folder = os.path.dirname(sys.executable)
    pythonw = os.path.join(folder, "pythonw.exe")
    return pythonw if os.path.exists(pythonw) else sys.executable


def _ps_quote(text):
    return "'" + str(text).replace("'", "''") + "'"


def shortcut_folder(kind):
    """kind: Desktop, Programs (Start menu) or Startup."""
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Environment]::GetFolderPath(%s)" % _ps_quote(kind)],
        capture_output=True, text=True, timeout=25)
    return result.stdout.strip()


def shortcut_exists(kind):
    try:
        folder = shortcut_folder(kind)
        return bool(folder) and os.path.exists(
            os.path.join(folder, APP_NAME + ".lnk"))
    except Exception:
        return False


def create_shortcut(kind):
    """Put an Optimus icon on the desktop, Start menu or Startup folder."""
    folder = shortcut_folder(kind)
    if not folder:
        raise RuntimeError("couldn't find the %s folder" % kind)
    icon = make_icon_file()
    script = os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0].endswith(
        ".py") else __file__)
    args = '"%s"' % script
    if kind != "Startup":
        args += " --panel"          # opens the control panel when you click it
    link = os.path.join(folder, APP_NAME + ".lnk")
    command = (
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut(%s); "
        "$s.TargetPath = %s; $s.Arguments = %s; $s.WorkingDirectory = %s; "
        "$s.IconLocation = %s; $s.Description = 'Optimus voice assistant'; "
        "$s.Save()" % (_ps_quote(link), _ps_quote(launcher_exe()),
                       _ps_quote(args), _ps_quote(BASE_DIR),
                       _ps_quote(icon)))
    result = subprocess.run(["powershell", "-NoProfile", "-Command", command],
                            capture_output=True, text=True, timeout=40)
    if result.returncode != 0 or not os.path.exists(link):
        raise RuntimeError((result.stderr or "shortcut was not created")
                           .strip()[:200])
    return link


def remove_shortcut(kind):
    folder = shortcut_folder(kind)
    link = os.path.join(folder, APP_NAME + ".lnk")
    if folder and os.path.exists(link):
        os.remove(link)


# ======================== older copies and old shortcuts ========================
APP_VERSION = "29"


def _is_optimus_script(path, cwd=None):
    try:
        if not os.path.isabs(path) and cwd:
            path = os.path.join(cwd, path)
        with open(path, "rb") as f:
            return b"Optimus" in f.read(8000)
    except Exception:
        return False


def stop_other_copies():
    """Close any older Optimus still running, so only this version is alive."""
    me = os.getpid()
    family = {me}
    try:
        family.update(p.pid for p in psutil.Process(me).parents())
    except Exception:
        pass
    victims = []
    for proc in psutil.process_iter(["pid", "name", "cmdline", "cwd"]):
        try:
            if proc.info["pid"] in family:
                continue
            name = (proc.info["name"] or "").lower()
            if not name.startswith(("python", "pythonw")):
                continue
            for arg in (proc.info["cmdline"] or [])[1:]:
                if arg.lower().endswith(".py"):
                    base = os.path.basename(arg).lower()
                    if base.startswith(("assistant", "optimus")) and \
                            _is_optimus_script(arg, proc.info.get("cwd")):
                        victims.append(proc)
                    break
        except Exception:
            continue
    for proc in victims:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        psutil.wait_procs(victims, timeout=4)
    except Exception:
        pass
    return len(victims)


def refresh_shortcuts():
    """Point every Optimus shortcut (desktop, Start menu, startup) at this file."""
    script = os.path.abspath(__file__)
    command = (
        "$sh = New-Object -ComObject WScript.Shell; "
        "$dirs = @([Environment]::GetFolderPath('Desktop'), "
        "[Environment]::GetFolderPath('Programs'), "
        "[Environment]::GetFolderPath('Startup'), "
        "[Environment]::GetFolderPath('CommonDesktopDirectory')); "
        "foreach ($d in $dirs) { if (-not $d -or -not (Test-Path $d)) "
        "{ continue }; Get-ChildItem -Path $d -Filter *.lnk -Recurse "
        "-ErrorAction SilentlyContinue | ForEach-Object { try { "
        "$l = $sh.CreateShortcut($_.FullName); "
        "if ($l.Arguments -match '(?i)(assistant|optimus)[^\"\\\\/]*\\.py') { "
        "$l.Arguments = [regex]::Replace($l.Arguments, '\"[^\"]*\\.py\"', "
        "'\"' + %s + '\"'); $l.WorkingDirectory = %s; $l.Save() } } "
        "catch {} } }" % (_ps_quote(script), _ps_quote(BASE_DIR)))
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", command],
                       capture_output=True, text=True, timeout=60)
    except Exception:
        log_problem("refreshing shortcuts")


# ======================== talking to a copy that is already running ========================
IPC_PORT_FILE = os.path.join(BASE_DIR, "ipc_port.txt")
_instance_handle = None
_lock_socket = None
PANEL_LOOK_KEYS = ("panel_accent", "panel_custom", "page_slide",
                   "header_shimmer", "cursor_look", "cursor_style",
                   "mode_colors", "custom_a", "custom_b", "theme")


def log_problem(where, exc_info=None):
    """Write the full error to optimus.log so a silent failure can be read."""
    try:
        import traceback
        text = "".join(traceback.format_exception(*(exc_info or sys.exc_info())))
        with open(os.path.join(BASE_DIR, "optimus.log"), "a",
                  encoding="utf-8") as f:
            f.write("\n[%s] Problem in %s\n%s\n" % (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"), where, text))
    except Exception:
        pass


def show_message(text, title="Optimus"):
    """A real message box, so you still see it when Optimus has no console."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x40 | 0x40000)
    except Exception:
        print(text)


def already_running():
    """True when another Optimus is running.

    Uses a Windows mutex, which nothing else can block. (The old fixed network
    port could be reserved by Windows after a restart, which made Optimus
    think a copy was already running and quietly quit.)"""
    global _instance_handle, _lock_socket
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.CreateMutexW.restype = ctypes.c_void_p
        _instance_handle = kernel.CreateMutexW(
            None, False, "Local\\OptimusAssistantSingleton29")
        if kernel.GetLastError() == 183:        # ERROR_ALREADY_EXISTS
            return True
    except Exception:
        pass
    try:                       # a free port, remembered in a file
        _lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _lock_socket.bind(("127.0.0.1", 0))
        _lock_socket.listen(4)
        with open(IPC_PORT_FILE, "w") as f:
            f.write(str(_lock_socket.getsockname()[1]))
    except Exception:
        log_problem("starting the panel link")
        _lock_socket = None
    return False


def ipc_server():
    """Lets a second click on the desktop icon open the running Optimus."""
    if _lock_socket is None:
        return
    while True:
        try:
            conn, _ = _lock_socket.accept()
        except Exception:
            time.sleep(1)
            continue
        try:
            conn.settimeout(1.0)
            if conn.recv(64).strip().lower().startswith(b"panel"):
                orb_cmds.put(("hud", "open", None))
                conn.sendall(b"ok")
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass


def tell_running_copy(message=b"panel\n"):
    """Ask the running Optimus to open its panel. True if it answered."""
    try:
        with open(IPC_PORT_FILE) as f:
            port = int(f.read().strip())
        with socket.create_connection(("127.0.0.1", port), timeout=3) as c:
            c.sendall(message)
            c.settimeout(3)
            return c.recv(8) == b"ok"
    except Exception:
        return False


def overlay_loop():
    try:
        key = "#010203"
        width, height = 1100, 170
        root = tk.Tk()  # this small window is the orb
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()

        def style_window(win):
            win.overrideredirect(True)
            for attr, value in (("-topmost", True),
                                ("-transparentcolor", key)):
                try:
                    win.attributes(attr, value)
                except Exception:
                    pass
            win.configure(bg=key)

        style_window(root)
        fx = OrbFX()
        try:
            cursor_fx = CursorFX(root, key)
        except Exception as error:
            print("Flying cursor unavailable:", error)
            cursor_fx = None
        screen_fx = ScreenFX(root)
        hud = DeckHud(root, HudScreen)
        if settings.get("hud_on_start", True):
            root.after(1200, lambda: hud.open(reason="start"))
        ui = {"size": max(90, min(300, int(settings.get("orb_size",
                                                         ORB_SIZE)))),
              "style": settings.get("orb_style", ORB_STYLE),
              "visible": SHOW_ORB, "drag": None, "moved": False,
              "hover": 0.0, "angle": 0.0, "inside": False, "ripples": [],
              "level": 0.0, "last": time.time(), "frames": 0,
              "error_shown": False, "x": 0, "y": 0, "snap": None,
              "impulse": 0.0, "burst": False}
        if ui["style"] not in ORB_STYLES:
            ui["style"] = "logo"
        if ui["style"] == "logo" and not os.path.exists(current_logo_path()):
            print("No %s found, so the orb uses the reactor look." % ORB_IMAGE)
            ui["style"] = "reactor"
        orb = tk.Canvas(root, width=ui["size"], height=ui["size"], bg=key,
                        highlightthickness=0, cursor="hand2")
        orb.pack()

        def area():
            return work_area() or (0, 0, sw, sh)

        def clamp_pos(x, y):
            s = ui["size"]
            return (max(0, min(sw - s, int(x))), max(0, min(sh - s, int(y))))

        def apply_geometry():
            s = ui["size"] if (ui["visible"] and not ui.get("qt")) else 2
            orb.config(width=s, height=s)
            root.geometry("%dx%d+%d+%d" % (s, s, ui["x"], ui["y"]))

        def default_pos():
            left, top, right, bottom = area()
            return clamp_pos(right - ui["size"] - 8, bottom - ui["size"] - 8)

        def save_pos():
            save_setting("orb_x", ui["x"])
            save_setting("orb_y", ui["y"])

        def reset_pos():
            ui["x"], ui["y"] = default_pos()
            save_pos()
            apply_geometry()

        saved_x, saved_y = settings.get("orb_x"), settings.get("orb_y")
        if saved_x is None or saved_y is None:
            ui["x"], ui["y"] = default_pos()
        else:
            ui["x"], ui["y"] = clamp_pos(saved_x, saved_y)
        apply_geometry()

        def set_style(name):
            ui["style"] = name
            save_setting("orb_style", name)

        def resize(new_size):
            ui["size"] = max(90, min(300, int(new_size)))
            ui["x"], ui["y"] = clamp_pos(ui["x"], ui["y"])
            save_setting("orb_size", ui["size"])
            apply_geometry()

        def on_press(e):
            ui["drag"] = (e.x_root - ui["x"], e.y_root - ui["y"])
            ui["moved"] = False
            ui["snap"] = None

        def on_drag(e):
            if ui["drag"] is None:
                return
            nx, ny = clamp_pos(e.x_root - ui["drag"][0],
                               e.y_root - ui["drag"][1])
            ui["impulse"] -= (nx - ui["x"]) * 0.6
            ui["x"], ui["y"] = nx, ny
            ui["moved"] = True
            root.geometry("+%d+%d" % (ui["x"], ui["y"]))

        def on_release(e):
            if ui["moved"]:
                target = snap_target(ui["x"], ui["y"], ui["size"], area())
                if target != (ui["x"], ui["y"]):
                    ui["snap"] = target
                else:
                    save_pos()
            else:
                ui["burst"] = True
            ui["drag"] = None

        def on_wheel(e):
            resize(ui["size"] + (10 if e.delta > 0 else -10))

        menu = tk.Menu(root, tearoff=0)
        panel = {"obj": None}

        def play_intro(name=None):
            pick = name or settings.get("screen_fx", "Random")
            if pick == "Off":
                return
            if pick == "Diagnostics" and not (orb_pub["ready"] and hud.sub_ready()):
                pick = "Converge"        # the old window cannot draw the scan
            if pick != "Diagnostics" and pick not in SCREEN_FX:
                pick = random.choice(SCREEN_FX)
            if orb_pub["ready"] and hud.sub_ready():
                pa, pb = theme_colors()
                msg = {"t": "intro", "name": pick, "a": pa, "b": pb,
                       "logo": current_logo_path()}
                if pick == "Diagnostics":
                    try:
                        msg["rows"] = diag_rows()
                    except Exception:
                        log_problem("the start-up scan")
                        msg["name"], msg["rows"] = "Converge", []
                hud.send(msg)
                if pick == "Diagnostics" and msg.get("rows"):
                    diag_follow(hud, msg["rows"])
            else:
                screen_fx.play(pick)

        def startup_intro(tries=0):
            scene = settings.get("startup_scene", "Diagnostics")
            if orb_pub["ready"] and hud.sub_ready():
                if scene == "Diagnostics" and STARTUP["tts"] is None \
                        and tries < 60:
                    root.after(400, startup_intro, tries + 1)   # let the voice load
                    return
                play_intro("Diagnostics" if scene == "Diagnostics" else None)
            elif tries < 30 and not hud.use_fb:
                root.after(400, startup_intro, tries + 1)
            else:
                screen_fx.play(None)

        def open_panel():
            """Open the control panel, or bring it to the front."""
            try:
                if panel["obj"] is not None and panel["obj"].alive():
                    panel["obj"].raise_window()
                else:
                    panel["obj"] = ControlPanel(root)
            except Exception:
                log_problem("the control panel")
                try:
                    import shutil as _sh
                    _sh.copyfile(SETTINGS_FILE, SETTINGS_FILE + ".backup")
                except Exception:
                    pass
                for _k in PANEL_LOOK_KEYS:
                    settings.pop(_k, None)
                try:
                    save_setting("_reset_look", time.time())
                    panel["obj"] = ControlPanel(root)
                except Exception:
                    log_problem("the control panel (second try)")
                    show_message("The control panel could not open.\n\n"
                                 "The details were saved in optimus.log next "
                                 "to the program. Please send that file.")

        def on_right(e):
            menu.delete(0, "end")
            menu.add_command(label="Wake Optimus",
                             command=lambda: wake_queue.put("wake"))
            menu.add_command(label="Control panel...", command=open_panel)
            menu.add_command(label="Dashboard...",
                             command=lambda: orb_cmds.put(("hud", "open",
                                                           None)))
            menu.add_command(label="Stop speaking", command=stop_speaking)
            menu.add_command(
                label="Flying cursor "
                + ("on" if settings.get("cursor_style", "Hero Cursor") == "Off"
                   else "off"), command=toggle_flier)
            menu.add_command(label="Unmute" if state["muted"] else "Mute",
                             command=toggle_mute_state)
            menu.add_command(
                label="Voice lock " + ("off" if lock_enabled() else "on"),
                command=toggle_lock_state)
            styles = tk.Menu(menu, tearoff=0)
            for name in ORB_STYLES:
                styles.add_command(label=name.title(),
                                   command=lambda n=name: set_style(n))
            menu.add_cascade(label="Orb style", menu=styles)
            menu.add_command(label="Reset orb position", command=reset_pos)
            menu.add_separator()
            menu.add_command(label="Quit Optimus", command=quit_all)
            try:
                root.focus_force()
                menu.tk_popup(e.x_root, e.y_root)
            finally:
                menu.grab_release()

        orb.bind("<ButtonPress-1>", on_press)
        orb.bind("<B1-Motion>", on_drag)
        orb.bind("<ButtonRelease-1>", on_release)
        orb.bind("<Double-Button-1>", lambda e: wake_queue.put("wake"))
        orb.bind("<Button-3>", on_right)
        orb.bind("<MouseWheel>", on_wheel)

        sub = tk.Toplevel(root)  # this one shows the subtitles
        style_window(sub)
        canvas = tk.Canvas(sub, width=width, height=height, bg=key,
                           highlightthickness=0)
        canvas.pack()
        font = (SUBTITLE_FONT, SUBTITLE_SIZE)
        shadow = canvas.create_text(width // 2 + 2, height - 8, text="",
                                    anchor="s", width=width - 80,
                                    justify="center", font=font,
                                    fill="#00080c")
        main = canvas.create_text(width // 2, height - 10, text="",
                                  anchor="s", width=width - 80,
                                  justify="center", font=font,
                                  fill=SUBTITLE_COLOR)
        sub.withdraw()
        st = {"type": None, "hide": None, "full": ""}

        def cancel(name):
            if st[name]:
                try:
                    root.after_cancel(st[name])
                except Exception:
                    pass
                st[name] = None

        def set_text(t):
            canvas.itemconfig(shadow, text=t)
            canvas.itemconfig(main, text=t)

        def place():
            left, top, right, bottom = area()
            x = (left + right - width) // 2
            y = bottom - height - 12
            sub.geometry("%dx%d+%d+%d" % (width, height, x, y))

        def type_out(i, per_tick):
            full = st["full"]
            i = min(len(full), i + per_tick)
            set_text(full[:i])
            if i < len(full):
                st["type"] = root.after(40, type_out, i, per_tick)
            else:
                st["type"] = None

        def process_orb_commands():
            while True:
                try:
                    cmd = orb_cmds.get_nowait()
                except queue.Empty:
                    break
                if cmd[0] == "style":
                    set_style(cmd[1])
                elif cmd[0] == "size":
                    resize(ui["size"] + cmd[1])
                elif cmd[0] == "reset":
                    reset_pos()
                elif cmd[0] == "visible":
                    ui["visible"] = bool(cmd[1])
                    apply_geometry()
                elif cmd[0] == "logo":
                    fx.base = None          # reload the newly chosen logo
                    fx.base_failed = False
                    fx.cache.clear()
                    set_style("logo")
                elif cmd[0] == "size_to":
                    resize(cmd[1])
                elif cmd[0] == "pos":
                    ui["x"], ui["y"] = clamp_pos(cmd[1], cmd[2])
                    ui["snap"] = None
                    save_pos()
                    apply_geometry()
                elif cmd[0] == "panel":
                    open_panel()
                elif cmd[0] == "assemble":
                    play_intro(cmd[1])
                elif cmd[0] == "hud":
                    action = cmd[1]
                    if action == "open":
                        hud.open(cmd[2] if len(cmd) > 2 else None)
                    elif action == "close":
                        hud.close()
                    elif action == "toggle":
                        hud.toggle()
                    elif (action == "unlock"
                          and settings.get("hud_on_unlock", True)
                          and not hud.busy()
                          and time.time() - hud.last_close > 45):
                        hud.open(reason="unlock")
                elif cmd[0] == "alpha":
                    try:
                        root.attributes("-alpha", max(0.3, min(1.0, cmd[1])))
                    except Exception:
                        pass

        def draw_frame(now, dt):
            size = ui["size"]
            mode = orb_state["mode"]
            px, py = root.winfo_pointerxy()
            cx = ui["x"] + size / 2.0
            cy = ui["y"] + size / 2.0
            dx, dy = px - cx, py - cy
            dist = math.hypot(dx, dy)
            near = max(0.0, 1.0 - dist / (size * 1.6))
            ui["hover"] += (near - ui["hover"]) * 0.18
            entered = dist < size * 0.5 and not ui["inside"]
            if entered:
                ui["inside"] = True
            elif dist > size * 0.75:
                ui["inside"] = False
            level = orb_state.get("level", 0.0)
            if now < orb_state.get("demo_until", 0.0):
                mode = "speaking"
                level = 0.05 + 0.13 * abs(math.sin(now * 5.3)) * (
                    0.6 + 0.4 * math.sin(now * 2.1))
            if mode == "listening":
                target = min(1.0, level * 6.0)
            elif mode == "speaking":
                target = min(1.0, level * 3.0)
            else:
                target = 0.0
            ui["level"] += (target - ui["level"]) * 0.35
            style = ui["style"]
            if style == "logo":
                if fx.base is None and not fx.base_failed:
                    try:
                        fx.base = prepare_logo(current_logo_path())
                    except Exception as error:
                        print("Orb logo unavailable:", error)
                        fx.base_failed = True
                if fx.base is not None:
                    if entered:
                        fx.rings.append((now, 0.6))
                        fx.wobble_v += random.choice((-1, 1)) * 35
                    if ui["burst"]:
                        ui["burst"] = False
                        fx_burst(fx, size, now)
                    if ui["impulse"]:
                        fx.wobble_v += ui["impulse"] * 15
                        ui["impulse"] = 0.0
                    orb.delete("all")
                    draw_logo_orb(orb, fx, size, now, dt, mode, ui["hover"],
                                  ui["level"], dx, dy, dist, px - ui["x"],
                                  py - ui["y"], key)
                    return
                style = "reactor"
            base_color = ORB_COLORS.get(mode, ORB_COLORS["idle"])
            if entered:
                ui["ripples"].append(now)
            ui["ripples"] = [t0 for t0 in ui["ripples"] if now - t0 < 0.9]
            speed = {"idle": 25, "listening": 80, "thinking": 220,
                     "speaking": 120, "muted": 0}.get(mode, 25)
            ui["angle"] = (ui["angle"]
                           + (speed + ui["hover"] * 140) * dt) % 360
            rate = {"speaking": 7.0, "listening": 4.0,
                    "thinking": 5.0}.get(mode, 1.3)
            pulse = (math.sin(now * rate) + 1) / 2
            if mode in ("listening", "speaking"):
                pulse = max(pulse * 0.4, ui["level"])
            if mode == "muted":
                pulse = 0.0
            color = mix_color(base_color, "#ffffff", ui["hover"] * 0.3)
            look = (0.0, 0.0)
            if dist > 1 and ui["hover"] > 0.02:
                k = min(size * 0.06, dist / 25.0) * ui["hover"]
                look = (dx / dist * k, dy / dist * k)
            orb.delete("all")
            if style == "hud":
                draw_hud(orb, size, color, ui["hover"], ui["angle"], pulse,
                         look)
            elif style == "pulse":
                draw_pulse(orb, size, color, ui["hover"], ui["angle"],
                           pulse, look)
            else:
                draw_reactor(orb, size, color, ui["hover"], ui["angle"],
                             pulse, look)
            for t0 in ui["ripples"]:
                age = now - t0
                r = size * 0.30 + age * size * 0.55
                orb.create_oval(size / 2.0 - r, size / 2.0 - r,
                                size / 2.0 + r, size / 2.0 + r,
                                outline=mix_color(color, key, age / 0.9),
                                width=2)

        def animate():
            began = time.time()
            try:
                now = time.time()
                dt = min(0.1, now - ui["last"])
                ui["last"] = now
                process_orb_commands()
                ui["frames"] += 1
                if ui["frames"] % 150 == 0:
                    root.attributes("-topmost", True)
                if ui["snap"] is not None:
                    tx, ty = ui["snap"]
                    nx = ui["x"] + (tx - ui["x"]) * 0.3
                    ny = ui["y"] + (ty - ui["y"]) * 0.3
                    if abs(tx - nx) < 1.5 and abs(ty - ny) < 1.5:
                        nx, ny = tx, ty
                        ui["snap"] = None
                        fx.scale_v += 2.0
                    ui["x"], ui["y"] = int(round(nx)), int(round(ny))
                    root.geometry("+%d+%d" % (ui["x"], ui["y"]))
                    if ui["snap"] is None:
                        save_pos()
                qt = bool(orb_pub["ready"] and hud.sub_ready())
                if qt != bool(ui.get("qt")):
                    ui["qt"] = qt
                    orb.delete("all")
                    apply_geometry()
                orb_pub.update(vis=ui["visible"], size=ui["size"], x=ui["x"],
                               y=ui["y"], style=ui["style"])
                if ui["visible"] and not qt and not screen_fx.busy():
                    draw_frame(now, dt)
            except Exception as error:
                if not ui["error_shown"]:
                    ui["error_shown"] = True
                    print("Orb problem:", error)
            root.after(max(4, 33 - int((time.time() - began) * 1000)), animate)

        def poll():
            try:
                while True:
                    kind, value, seconds = subtitle_queue.get_nowait()
                    if kind == "show":
                        cancel("hide")
                        cancel("type")
                        st["full"] = value
                        sub.deiconify()
                        place()
                        if seconds and len(value) > 3:
                            ticks = max(1, int(seconds * 1000 / 40))
                            per_tick = max(1, -(-len(value) // ticks))
                            set_text("")
                            type_out(0, per_tick)
                        else:
                            set_text(value)
                    elif not st["hide"]:
                        cancel("type")
                        set_text(st["full"])

                        def _gone():
                            st["hide"] = None
                            sub.withdraw()
                        st["hide"] = root.after(value, _gone)
            except queue.Empty:
                pass
            root.after(60, poll)

        def optimus_areas():
            rects = []
            for win in (root, panel["obj"].win if panel["obj"] is not None
                        and panel["obj"].alive() else None):
                try:
                    if win is not None and win.winfo_viewable():
                        rects.append((win.winfo_rootx(), win.winfo_rooty(),
                                      win.winfo_width(), win.winfo_height()))
                except Exception:
                    pass
            return rects

        if cursor_fx is not None:
            cursor_fx.areas = optimus_areas
        fly = {"last": time.time(), "error": False}

        def fly_tick():
            try:
                now = time.time()
                dt = min(0.06, now - fly["last"])
                fly["last"] = now
                if cursor_fx is not None and not screen_fx.busy():
                    cursor_fx.update(now, dt)
            except Exception as error:
                if not fly["error"]:
                    fly["error"] = True
                    print("Flying cursor problem:", error)
            root.after(22, fly_tick)

        animate()
        poll()
        fly_tick()
        try:
            root.attributes("-alpha", max(0.3, min(1.0, float(
                settings.get("orb_opacity", 1.0)))))
        except Exception:
            pass
        if settings.get("startup_fx"):
            root.after(1200, startup_intro)
        if "--panel" in sys.argv or settings.get("open_panel_on_start"):
            if hud.use_fb:
                root.after(1200, open_panel)       # no new interface: old panel
            elif not settings.get("hud_on_start", True):
                root.after(1200, lambda: hud.open(reason="start"))
        root.mainloop()
    except Exception as error:
        print("Subtitles unavailable:", error)


# ======================== voice out (pipelined) ========================
def key_down(vk):
    try:
        return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
    except Exception:
        return False


def ptt_pressed():
    vk = ptt_vk()
    return bool(vk) and key_down(vk)


def chat_event(kind, text):
    """Tell any open control panel about a new line in the conversation."""
    item = (kind, text)
    chat_history.append(item)
    for listener in list(chat_listeners):
        try:
            listener.put_nowait(item)
        except Exception:
            pass


def log_event(kind, text):
    chat_event(kind, text)
    try:
        if (os.path.exists(HISTORY_LOG)
                and os.path.getsize(HISTORY_LOG) > 1000000):
            os.replace(HISTORY_LOG, HISTORY_LOG + ".old")
        with open(HISTORY_LOG, "a", encoding="utf-8") as f:
            f.write("[%s] %s: %s\n" % (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"), kind, text))
    except Exception:
        pass


def say(text):
    """Queue a sentence to be spoken. Returns immediately."""
    text = clean(text)
    if text:
        print("Optimus:", text)
        log_event("Optimus", text)
        if not state.get("quiet"):      # quiet = a typed command, text only
            speech_queue.put((speak_gen["n"], text))


def stop_speaking():
    """Cut off whatever Optimus is saying right now."""
    speak_gen["n"] += 1
    stop_epoch["n"] += 1   # also tells any answer still being written to stop
    try:
        player.stop()
        sd.stop()
    except Exception:
        pass
    for q in (speech_queue, audio_queue):
        while True:
            try:
                q.get_nowait()
                q.task_done()
            except queue.Empty:
                break
    hide_subtitle(300)


def wait_speech():
    """Wait until everything queued has been spoken."""
    speech_queue.join()
    audio_queue.join()
    player.wait_idle()
    time.sleep(0.45)   # let the speaker's echo die before the mic opens


def interrupted():
    """True if the user cut Optimus off since the current command began."""
    return stop_epoch["n"] != reply_epoch["n"]


def say_stream(sentences):
    """Speak an answer as it is written, and stop writing it if interrupted.

    The first sentence is spoken straight away. After that, short sentences
    are joined so the voice keeps one natural flow instead of many tiny,
    choppy clips."""
    pending = ""
    first = True
    for sentence in sentences:
        if interrupted():
            break
        sentence = clean(sentence)
        if not sentence:
            continue
        if first:
            say(sentence)
            first = False
            continue
        pending = (pending + " " + sentence).strip()
        if len(pending) >= 90:
            say(pending)
            pending = ""
    else:
        if pending and not interrupted():
            say(pending)
    try:
        sentences.close()   # closes the connection so the AI stops generating
    except Exception:
        pass


def speech_busy():
    return (working["on"] or speech_queue.unfinished_tasks > 0
            or audio_queue.unfinished_tasks > 0 or player.busy())


def interrupt_watcher():
    """Tap the push-to-talk key at ANY moment to cut Optimus off."""
    was_down = False
    while True:
        down = ptt_pressed()
        if down and not was_down and speech_busy():
            stop_speaking()
        was_down = down
        time.sleep(0.03)


def current_style():
    style = settings.get("voice_style", VOICE_STYLE)
    if style not in VOICE_STYLES:
        style = "jarvis"
    try:     # a voice your voice file doesn't have would sound random
        have = set(tts.get_voices()) if tts is not None else None
        if have and not voice_available(VOICE_STYLES[style][0], have):
            for name, spec in VOICE_STYLES.items():
                if voice_available(spec[0], have):
                    return name
    except Exception:
        pass
    return style


def apply_voice_effects(samples, rate, style):
    """Voice effects: overlord (villain), droid (robot), radio, deep."""
    effect = style
    if effect not in ("overlord", "droid", "radio", "deep"):
        return samples
    samples = np.asarray(samples, dtype=np.float32)
    if effect == "deep":
        n = int(len(samples) / 0.86)
        low = np.interp(np.linspace(0, len(samples) - 1, n),
                        np.arange(len(samples)), samples).astype(np.float32)
        return low
    if effect == "droid":
        t = np.arange(len(samples), dtype=np.float32) / float(rate)
        ring = samples * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 70 * t)))
        crushed = np.round(ring * 24.0) / 24.0
        peak = float(np.max(np.abs(crushed))) or 1.0
        return (crushed / peak * 0.9).astype(np.float32)
    if effect == "radio":
        spectrum = np.fft.rfft(samples)
        freqs = np.fft.rfftfreq(len(samples), 1.0 / rate)
        spectrum[(freqs < 350) | (freqs > 3300)] = 0
        band = np.fft.irfft(spectrum, len(samples)).astype(np.float32)
        band = np.tanh(band * 3.0) / np.tanh(3.0)
        noise = np.random.normal(0, 0.012, len(band)).astype(np.float32)
        peak = float(np.max(np.abs(band))) or 1.0
        return (band / peak * 0.9 + noise).astype(np.float32)
    factor = 0.80   # overlord
    n = int(len(samples) / factor)
    low = np.interp(np.linspace(0, len(samples) - 1, n),
                    np.arange(len(samples)), samples).astype(np.float32)
    delay = max(1, int(rate * 0.012))
    ring = low.copy()
    ring[delay:] += 0.35 * low[:-delay]
    grit = np.tanh(ring * 2.2) / np.tanh(2.2)
    echo = int(rate * 0.09)
    out = np.zeros(len(grit) + echo, dtype=np.float32)
    out[:len(grit)] += grit
    out[echo:] += 0.25 * grit
    peak = float(np.max(np.abs(out))) or 1.0
    return (out / peak * 0.92).astype(np.float32)


_blend_cache = {}


def voice_parts(spec):
    """'bm_george:0.5+bm_lewis:0.5' -> [('bm_george', 0.5), ('bm_lewis', 0.5)]"""
    parts = []
    for piece in str(spec).split("+"):
        name, _, weight = piece.partition(":")
        try:
            w = float(weight) if weight else 1.0
        except ValueError:
            w = 1.0
        parts.append((name.strip(), w))
    return parts


def voice_available(spec, have):
    return all(name in have for name, _ in voice_parts(spec))


def resolve_voice(spec):
    """A plain voice name, or a blend of voices mixed into one new voice."""
    if "+" not in str(spec):
        return spec
    if spec in _blend_cache:
        return _blend_cache[spec]
    parts = voice_parts(spec)
    try:
        total = sum(w for _, w in parts) or 1.0
        mix = None
        for name, w in parts:
            style = np.asarray(tts.get_voice_style(name),
                               dtype=np.float32) * (w / total)
            mix = style if mix is None else mix + style
        _blend_cache[spec] = mix
        return mix
    except Exception as error:
        print("Voice blend failed (%s), using %s" % (error, parts[0][0]))
        return parts[0][0]


def voice_chunks(text, limit=200):
    """Cut text into natural spoken pieces: one sentence each, long ones at
    a comma. Short pieces mean the first words arrive sooner, and the model
    never has to rush or truncate a very long sentence."""
    out = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        sentence = sentence.strip()
        while len(sentence) > limit:
            cut = max(sentence.rfind(", ", 0, limit),
                      sentence.rfind("; ", 0, limit),
                      sentence.rfind(": ", 0, limit))
            if cut < 60:
                cut = sentence.rfind(" ", 0, limit)
            if cut < 30:
                cut = limit
            out.append(sentence[:cut + 1].strip())
            sentence = sentence[cut + 1:].strip()
        if sentence:
            out.append(sentence)
    return out or [text]


def tidy_clip(samples, rate):
    """Trim the silence the model puts at both ends and soften the edges,
    so consecutive sentences join without clicks or dead air."""
    x = np.array(samples, dtype=np.float32).reshape(-1)
    if len(x) < int(rate * 0.05):
        return x
    loud = np.flatnonzero(np.abs(x) > 0.010)
    if len(loud):
        start = max(0, int(loud[0]) - int(rate * 0.03))
        end = min(len(x), int(loud[-1]) + int(rate * 0.06))
        x = x[start:end].copy()
    fade = min(len(x) // 2, int(rate * 0.008))
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        x[:fade] *= ramp
        x[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(x))) or 1.0
    if peak < 0.55:          # keep every voice at a similar loudness
        x = x * min(1.8, 0.7 / peak)
    return x


def pause_after(chunk):
    end = chunk.rstrip()[-1:]
    if end in ".!":
        return 0.17
    if end == "?":
        return 0.21
    if end in ",;:":
        return 0.09
    return 0.14


def synth_chunk(chunk, voice, speed, lang):
    try:
        return tts.create(chunk, voice=resolve_voice(voice), speed=speed,
                          lang=lang), False
    except Exception as error:
        print("Voice %s failed (%s), trying a backup voice" % (voice, error))
        return tts.create(chunk, voice=VOICE, speed=VOICE_SPEED,
                          lang="en-gb"), True


def load_kokoro():
    """Load the voice model, leaving CPU room for the audio and the dashboard."""
    from kokoro_onnx import Kokoro
    try:
        import onnxruntime as ort
        opts = ort.SessionOptions()
        threads = int(settings.get("voice_threads", 0)) or max(
            2, min(4, (os.cpu_count() or 4) // 3))
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.graph_optimization_level = (
            ort.GraphOptimizationLevel.ORT_ENABLE_ALL)
        try:       # idle worker threads must not spin and eat the CPU
            opts.add_session_config_entry(
                "session.intra_op.allow_spinning", "0")
        except Exception:
            pass
        session = ort.InferenceSession(
            MODEL_PATH, sess_options=opts, providers=["CPUExecutionProvider"])
        if hasattr(Kokoro, "from_session"):
            return Kokoro.from_session(session, VOICES_PATH)
    except Exception as error:
        print("Voice tuning skipped:", error)
    return Kokoro(MODEL_PATH, VOICES_PATH)


def synth_worker():
    if tts is not None:
        try:
            tts.create("Ready.", voice=VOICE, speed=VOICE_SPEED,
                       lang="en-gb")
            style = current_style()
            v, lang, spd = VOICE_STYLES[style]
            tts.create("Systems online.", voice=resolve_voice(v), speed=spd,
                       lang=lang)
        except Exception:
            pass
    while True:
        gen, text = speech_queue.get()
        try:
            if gen != speak_gen["n"]:
                continue
            if tts is None:
                audio_queue.put((gen, text, None, 0))
                continue
            style = current_style()
            voice, lang, speed = VOICE_STYLES[style]
            effect = VOICE_PACKS[style][3]
            speed = speed * float(settings.get("voice_speed", 1.0))
            spoken = speakable(text) or text
            for chunk in voice_chunks(spoken):
                if gen != speak_gen["n"]:
                    break
                (samples, rate), backup = synth_chunk(chunk, voice, speed,
                                                      lang)
                samples = tidy_clip(samples, rate)
                samples = apply_voice_effects(samples, rate,
                                              "" if backup else effect)
                samples = np.concatenate([
                    np.asarray(samples, dtype=np.float32),
                    np.zeros(int(rate * pause_after(chunk)),
                             dtype=np.float32)])
                audio_queue.put((gen, chunk, samples, rate))
        except Exception as error:
            print("Voice error:", error)
            audio_queue.put((gen, text, None, 0))
        finally:
            speech_queue.task_done()


def start_barge_monitor():
    """Headphone mode: watch the mic while Optimus talks."""
    if not headphones_on():
        return None
    holder = {"level": 0.0}

    def callback(indata, frames, time_info, status):
        holder["level"] = float(np.sqrt(np.mean(indata ** 2)))

    try:
        stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                                dtype="float32", callback=callback)
        stream.start()
        holder["stream"] = stream
        return holder
    except Exception:
        return None


def stop_barge_monitor(holder):
    if holder and holder.get("stream"):
        try:
            holder["stream"].stop()
            holder["stream"].close()
        except Exception:
            pass


class SpeechPlayer:
    """Steady speech output.

    One audio stream stays open and a small helper thread keeps its buffer
    topped up (about a third of a second ahead). The sound card reads that
    buffer by itself, so a busy moment in Python or on the CPU cannot make the
    voice crackle or flicker, which is what happens when Python has to hand
    over every tiny piece of audio on time. Clips are joined end to end, so
    there is no gap or click between sentences."""

    BLOCK = 1200

    def __init__(self):
        self.lock = threading.Lock()
        self.clips = []
        self.stream = None
        self.thread = None
        self.rate = 0
        self.api = ""
        self.latency = 0.35
        self.flush = False
        self.levels = []
        self.idle = threading.Event()
        self.idle.set()
        self.idle_since = time.time()

    @property
    def level(self):
        now = time.time()
        with self.lock:
            while len(self.levels) > 1 and self.levels[1][0] <= now:
                self.levels.pop(0)
            return self.levels[0][1] if self.levels else 0.0

    @staticmethod
    def wasapi():
        """Windows' modern audio path: steadier than the old default."""
        if os.name != "nt" or settings.get("voice_api", "auto") == "default":
            return None
        try:
            for host in sd.query_hostapis():
                if "WASAPI" in host["name"] and host["default_output_device"] >= 0:
                    return {"device": host["default_output_device"],
                            "extra_settings": sd.WasapiSettings(
                                auto_convert=True)}
        except Exception:
            pass
        return None

    def healthy(self, rate):
        try:
            return (self.stream is not None and self.stream.active
                    and self.thread is not None and self.thread.is_alive()
                    and self.rate == rate)
        except Exception:
            return False

    def open(self, rate):
        if self.healthy(rate):
            return
        self.close()
        latency = min(1.5, max(0.1, float(settings.get("voice_buffer", 0.35))))
        tries = []
        extra = self.wasapi()
        if extra:
            tries.append(("WASAPI", extra))
        tries.append(("default", {}))
        stream, last, used = None, None, ""
        for name, kwargs in tries:
            try:
                stream = sd.OutputStream(
                    samplerate=rate, channels=1, dtype="float32",
                    latency=latency, blocksize=self.BLOCK, **kwargs)
                stream.start()
                used = name
                break
            except Exception as error:
                last, stream = error, None
        if stream is None:
            raise last
        self.stream, self.rate, self.api = stream, rate, used
        try:
            self.latency = max(0.05, float(stream.latency))
        except Exception:
            self.latency = latency
        self.flush = False
        self.thread = threading.Thread(target=self.pump, args=(stream,),
                                       daemon=True)
        self.thread.start()
        print("Audio output: %s, %d Hz, buffer %.2f s" % (
            used, rate, self.latency))

    def close(self):
        stream, self.stream = self.stream, None
        if stream is not None:
            try:
                stream.abort()
                stream.close()
            except Exception:
                pass

    def pump(self, stream):
        n = self.BLOCK
        while self.stream is stream:
            if self.flush:        # speech was cut off: drop what is buffered
                self.flush = False
                try:
                    stream.abort()
                    stream.start()
                except Exception:
                    break
            buf = np.zeros(n, dtype=np.float32)
            filled = 0
            with self.lock:
                while filled < n and self.clips:
                    clip = self.clips[0]
                    data, pos = clip[0], clip[1]
                    k = min(n - filled, len(data) - pos)
                    buf[filled:filled + k] = data[pos:pos + k]
                    clip[1] = pos + k
                    filled += k
                    if clip[1] >= len(data):
                        self.clips.pop(0)
                empty = not self.clips
                loud = (float(np.sqrt(np.mean(buf[:filled] ** 2)))
                        if filled else 0.0)
                self.levels.append((time.time() + self.latency, loud))
                if len(self.levels) > 400:
                    del self.levels[:200]
            if empty and not self.idle.is_set():
                last_spoken_at["t"] = time.time()
                self.idle_since = time.time()
                self.idle.set()
            try:
                stream.write(buf.reshape(-1, 1))
            except Exception:
                break
        if self.stream is stream:      # the stream died (device change?)
            self.stream = None
            self.idle.set()

    def add(self, samples, rate):
        if self.rate and rate != self.rate:
            self.idle.wait(20)
        self.open(rate)
        lat_first_sound()
        data = np.ascontiguousarray(samples, dtype=np.float32).reshape(-1)
        with self.lock:
            self.clips.append([data, 0])
            self.idle.clear()

    def remaining(self):
        with self.lock:
            left = sum(len(c[0]) - c[1] for c in self.clips)
        return left / float(self.rate or 24000)

    def busy(self):
        return not self.idle.is_set()

    def wait_idle(self, timeout=90):
        self.idle.wait(timeout)

    def stop(self):
        with self.lock:
            self.clips.clear()
            self.levels = []
        self.flush = True
        self.idle.set()

    def maybe_close(self):
        if (self.stream is not None and self.idle.is_set()
                and time.time() - self.idle_since > 25):
            self.close()


player = SpeechPlayer()

lat = {"t0": None, "stt": None}
LATENCY_FILE = os.path.join(BASE_DIR, "latency_log.csv")


def lat_first_sound():
    """Called when the first audio of a spoken reply is queued."""
    t0 = lat["t0"]
    if t0 is None:
        return
    lat["t0"] = None
    try:
        total = time.time() - t0
        new = not os.path.exists(LATENCY_FILE)
        with open(LATENCY_FILE, "a", encoding="utf-8") as f:
            if new:
                f.write("time,speech_to_text_s,mic_to_first_word_s,"
                        "gpu_voice\n")
            f.write("%s,%.2f,%.2f,%s\n" % (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                lat["stt"] or 0.0, total,
                "yes" if "CUDAExecutionProvider" in str(
                    settings.get("voice_api", "")) else "no"))
    except Exception:
        pass


def latency_report():
    import statistics
    if not os.path.exists(LATENCY_FILE):
        print("No timings yet. Talk to Optimus a few times, then run this again.")
        return
    rows = []
    with open(LATENCY_FILE, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            p = line.strip().split(",")
            if len(p) >= 3:
                try:
                    rows.append((float(p[1]), float(p[2])))
                except ValueError:
                    pass
    if not rows:
        print("The timing file is empty.")
        return
    def pct(vals, q):
        vals = sorted(vals)
        return vals[min(len(vals) - 1, int(round(q * (len(vals) - 1))))]
    stt = [r[0] for r in rows]
    tot = [r[1] for r in rows]
    print("")
    print("Latency over %d replies (seconds)" % len(rows))
    print("-" * 52)
    print("%-26s %8s %8s %8s" % ("", "median", "p90", "best"))
    print("%-26s %8.2f %8.2f %8.2f" % ("speech -> text", statistics.median(stt), pct(stt, 0.9), min(stt)))
    print("%-26s %8.2f %8.2f %8.2f" % ("mic -> first word", statistics.median(tot), pct(tot, 0.9), min(tot)))
    print("")
    print("Paste the 'mic -> first word' line into the README latency table.")


def play_worker():
    try:
        import comtypes
        comtypes.CoInitialize()
    except Exception:
        pass
    monitor = None
    run_started = 0.0
    loud_count = 0
    key_count = 0
    while True:
        try:
            gen, text, samples, rate = audio_queue.get(timeout=0.25)
        except queue.Empty:
            orb_state["level"] = player.level
            if not player.busy():
                if monitor is not None:
                    stop_barge_monitor(monitor)
                    monitor = None
                hide_subtitle()
                player.maybe_close()
            continue
        try:
            if gen != speak_gen["n"]:
                continue
            set_orb("speaking")
            if samples is None:
                player.wait_idle()
                show_subtitle(text)
                engine = pyttsx3.init()
                engine.setProperty("rate", 150)
                engine.say(text)
                engine.runAndWait()
                engine.stop()
                hide_subtitle()
                last_spoken_at["t"] = time.time()
                continue
            try:
                player.add(samples, rate)
            except Exception as error:
                print("Audio stream problem (%s), using the basic player"
                      % error)
                sd.play(samples, rate)
                sd.wait()
                continue
            show_subtitle(text, len(samples) / rate * 0.85)
            if monitor is None:
                monitor = start_barge_monitor()
                run_started = time.time()
                loud_count = 0
            key_count = 0
            while True:
                if gen != speak_gen["n"]:
                    break
                left = player.remaining()
                # hand over to the next sentence a moment before this one
                # ends, so the queue never runs dry
                if left <= 0.12:
                    break
                orb_state["level"] = player.level
                key_count = key_count + 1 if ptt_pressed() else 0
                if key_count >= 3:
                    print("Speech stopped: the talk key was pressed.")
                    stop_speaking()
                    break
                if (monitor is not None and monitor["level"]
                        > max(THRESHOLD * 2.0, 0.05)):
                    loud_count += 1
                    if loud_count >= 8:
                        print("Speech stopped: headphone mode heard a "
                              "voice.")
                        if time.time() - run_started < 3.0:
                            save_setting("headphones", False)
                            print("Headphone mode turned off (it only "
                                  "works with headphones).")
                        stop_speaking()
                        break
                else:
                    loud_count = 0
                time.sleep(0.03)
        except Exception as error:
            print("Playback error:", error)
        finally:
            audio_queue.task_done()


def farewell():
    hour = datetime.now().hour
    pool = FAREWELLS_NIGHT if (hour >= 21 or hour < 5) else FAREWELLS_DAY
    return random.choice(pool).format(n=USER_NAME)


def greeting():
    hour = datetime.now().hour
    part = ("morning" if 5 <= hour < 12
            else "afternoon" if 12 <= hour < 17 else "evening")
    options = [
        "Good %s, %s! Welcome back. How is your day going?"
        % (part, USER_NAME),
        "Welcome back, %s! Optimus is online and ready. How is your day "
        "going so far?" % USER_NAME,
        "Hello %s, welcome back! It's so good to see you. How are you doing "
        "today?" % USER_NAME,
    ]
    return random.choice(options)


# ======================== voice in ========================
# ======================== accuracy helpers ========================
def normalize_audio(audio):
    """Lift quiet recordings to a healthy level before recognising them."""
    audio = np.asarray(audio, dtype=np.float32)
    if len(audio) == 0:
        return audio
    peak = float(np.max(np.abs(audio)))
    if peak < 1e-4:
        return audio
    gain = min(0.85 / peak, 6.0)   # 12x used to blow background noise up
    return audio * gain if gain > 1.0 else audio


def read_vocab():
    try:
        with open(VOCAB_FILE, encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip()][:60]
    except Exception:
        return []


def vocab_prompt():
    words = read_vocab()
    if not words:
        return PROMPT
    return PROMPT + " " + ", ".join(words) + "."


def vocab_command(t, words):
    m = (re.match(r"^add\s+(.+?)\s+to\s+(?:your |my |the )?vocabulary$", t)
         or re.match(r"^(?:learn|remember)(?: the)? (?:word|name|term)\s+(.+)$",
                     t))
    if m:
        word = m.group(1).strip()
        with open(VOCAB_FILE, "a", encoding="utf-8") as f:
            f.write(word + "\n")
        return "Added %s to my vocabulary." % word
    if t in ("clear your vocabulary", "clear my vocabulary"):
        try:
            os.remove(VOCAB_FILE)
        except Exception:
            pass
        return "Vocabulary cleared."
    return None


def select_microphone():
    """Use a specific microphone if MIC_DEVICE_NAME is set."""
    if not MIC_DEVICE_NAME:
        return
    try:
        for index, device in enumerate(sd.query_devices()):
            if (device["max_input_channels"] > 0
                    and MIC_DEVICE_NAME.lower() in device["name"].lower()):
                sd.default.device = (index, sd.default.device[1])
                print("Using microphone:", device["name"])
                return
        print("Microphone '%s' not found, using the default."
              % MIC_DEVICE_NAME)
    except Exception as error:
        print("Could not select the microphone:", error)


def mic_check():
    say("Microphone check. Please speak normally for three seconds.")
    wait_speech()
    set_orb("listening")
    audio = sd.rec(int(3 * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1,
                   dtype="float32")
    sd.wait()
    audio = audio.flatten()
    rms = float(np.sqrt(np.mean(audio ** 2)))
    peak = float(np.max(np.abs(audio)))
    try:
        name = sd.query_devices(kind="input")["name"]
    except Exception:
        name = "your microphone"
    print("Mic check: device=%s rms=%.4f peak=%.3f threshold=%.4f"
          % (name, rms, peak, THRESHOLD))
    if peak < 0.05:
        advice = ("I can barely hear you. Raise the microphone volume in "
                  "Windows sound settings, or move closer.")
    elif peak > 0.98:
        advice = ("That's clipping. Lower the microphone volume a little.")
    elif rms < THRESHOLD * 1.5:
        advice = ("You're quiet compared with the room noise. Move closer or "
                  "speak up a little.")
    else:
        advice = "I hear you loud and clear."
    return "I'm listening through %s. %s" % (name, advice)


# ======================== start-up diagnostic ========================
def _diag_gpu():
    exe = nvidia_exe()
    if exe:
        text = hidden_run([exe, "--query-gpu=name", "--format=csv,noheader"], 6)
        names = [n.strip() for n in (text or "").splitlines() if n.strip()]
        if names:
            return names[0]
    names = read_gpu_names()
    return names[-1] if names else ""


def _diag_online():
    for host in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        try:
            socket.create_connection(host, 2.0).close()
            return True
        except Exception:
            continue
    return False


def diag_rows():
    """First, instant readings for the start-up scan (slow ones say 'loading')."""
    rows = []

    def add(key, name, detail, status, wait=5.5):
        rows.append({"key": key, "name": name, "detail": detail,
                     "status": status, "wait": wait})
    try:
        load = psutil.cpu_percent(interval=0.12)
        add("cpu", "Processor", "%d cores  \u00b7  %d%% load" % (
            psutil.cpu_count(logical=True) or 0, round(load)),
            "warn" if load > 92 else "ok")
    except Exception:
        add("cpu", "Processor", "Not readable", "warn")
    try:
        vm = psutil.virtual_memory()
        add("ram", "Memory", "%.1f of %.1f GB used" % (
            vm.used / 1024 ** 3, vm.total / 1024 ** 3),
            "warn" if vm.percent > 93 else "ok")
    except Exception:
        add("ram", "Memory", "Not readable", "warn")
    add("gpu", "Graphics", "", "loading", 8.0)
    try:
        free = shutil.disk_usage(BASE_DIR).free / 1024 ** 3
        add("disk", "Storage", "%.0f GB free" % free, "warn" if free < 3 else "ok")
    except Exception:
        add("disk", "Storage", "Not readable", "warn")
    add("net", "Network", "", "loading", 6.0)
    try:
        sd.query_devices(kind="input")
        sd.query_devices(kind="output")
        add("audio", "Audio", "Microphone and speakers ready", "ok")
    except Exception as error:
        text = str(error).lower()
        add("audio", "Audio", "No microphone found" if "input" in text
            else "Audio device problem", "warn")
    add("voice", "Voice engine", "", "loading", 25.0)
    add("brain", "Brain", "", "loading", 10.0)
    return rows


def diag_follow(hud, rows):
    """Finish the slow checks in the background and tell the scan about each."""
    def push(key, status, detail):
        hud.send({"t": "intro_status", "rows": {
            key: {"status": status, "detail": detail}}})

    def gpu():
        try:
            name = _diag_gpu()
            push("gpu", "ok", name[:34] if name else "Integrated graphics")
        except Exception:
            push("gpu", "ok", "Integrated graphics")

    def net():
        try:
            up = _diag_online()
        except Exception:
            up = False
        push("net", "ok" if up else "warn",
             "Online" if up else "Offline  \u2014  local mode")

    def voice():
        end = time.time() + 60
        while time.time() < end:
            if STARTUP["tts"] is not None and STARTUP["stt"] is not None:
                break
            time.sleep(0.25)
        tts, stt = STARTUP["tts"], STARTUP["stt"]
        if tts and stt:
            push("voice", "ok", "Kokoro  \u00b7  Whisper")
        elif stt:
            push("voice", "warn", "Basic voice  \u00b7  Whisper")
        else:
            push("voice", "warn", "Speech engine not ready")

    def brain():
        try:
            has_key = bool((key_text() or "").strip())
        except Exception:
            has_key = False
        local = False
        for _ in range(8):
            local = ollama_up()
            if local:
                break
            time.sleep(1.0)
        if has_key and local:
            push("brain", "ok", "Claude  \u00b7  local model")
        elif has_key:
            push("brain", "ok", "Claude online")
        elif local:
            push("brain", "ok", "Local model ready")
        else:
            push("brain", "warn", "No model available")

    for fn in (gpu, net, voice, brain):
        threading.Thread(target=fn, daemon=True).start()


# ======================== keeping the offline brain alive ========================
def ollama_up():
    try:
        http_get("http://localhost:11434/", timeout=2)
        return True
    except Exception:
        return False


def find_ollama():
    candidates = [shutil.which("ollama"),
                  os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs",
                               "Ollama", "ollama.exe")]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def ensure_ollama(wait=25):
    """Make sure the offline brain is running, starting it if it isn't."""
    with ollama_lock:
        if ollama_up():
            return True
        exe = find_ollama()
        if not exe:
            return False
        try:
            subprocess.Popen([exe, "serve"], creationflags=0x08000000,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        except Exception as error:
            print("Could not start Ollama:", error)
            return False
        deadline = time.time() + wait
        while time.time() < deadline:
            if ollama_up():
                return True
            time.sleep(1)
        return False


def open_ollama(request, timeout):
    """Open a request to Ollama, waking it up once if it is not running."""
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError:
        raise
    except urllib.error.URLError:
        if ensure_ollama():
            return urllib.request.urlopen(request, timeout=timeout)
        raise


def brain_status():
    if ollama_up():
        return "My offline brain is running fine, %s." % USER_NAME
    say("My offline brain is asleep. Let me wake it.")
    if ensure_ollama():
        return "It's awake again."
    return ("I couldn't start it. Please open the Ollama app from the Start "
            "menu.")


def ollama_watchdog():
    while True:
        time.sleep(60)
        try:
            if not ollama_up():
                print("Offline brain is down, restarting it")
                ensure_ollama()
        except Exception as error:
            print("Brain watchdog problem:", error)


def wait_for_microphone(max_wait=90):
    """At start-up Windows can take a while to bring the microphone online."""
    start = time.time()
    while time.time() - start < max_wait:
        try:
            sd._terminate()
            sd._initialize()
            if any(d["max_input_channels"] > 0 for d in sd.query_devices()):
                return True
        except Exception as error:
            print("Waiting for the microphone:", error)
        time.sleep(3)
    return False


def calibrate(seconds=2.0):
    time.sleep(0.6)   # let the speaker's echo and any click die away first
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=1, dtype="float32")
    sd.wait()
    audio = audio.flatten()
    block = int(0.1 * SAMPLE_RATE)
    levels = sorted(float(np.sqrt(np.mean(audio[i:i + block] ** 2)))
                    for i in range(0, len(audio) - block, block))
    # Judge the room by its quietest half, so one loud moment (fan spinning
    # up, a click, the tail of Optimus's own voice) cannot wreck the setting.
    quiet = levels[:max(1, len(levels) // 2)]
    noise = float(np.mean(quiet)) if quiet else 0.01
    return min(max(noise * 2.5, 0.012), 0.05)


def record_until_silence(max_seconds=12, silence_seconds=None,
                         wait_seconds=None, interrupt=None):
    if silence_seconds is None:
        silence_seconds = END_SILENCE
    block = int(0.1 * SAMPLE_RATE)
    pre = collections.deque(maxlen=5)
    audio = []
    started = False
    quiet = 0
    waited = 0
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                        dtype="float32") as stream:
        while True:
            data, _ = stream.read(block)
            data = data.flatten()
            rms = float(np.sqrt(np.mean(data ** 2)))
            orb_state["level"] = rms
            loud = rms > THRESHOLD
            if not started:
                pre.append(data)
                if loud:
                    started = True
                    set_orb("listening")
                    audio = list(pre)
                else:
                    waited += 1
                    if interrupt and interrupt():
                        return None
                    if wait_seconds and waited >= int(wait_seconds / 0.1):
                        return None
                continue
            audio.append(data)
            quiet = 0 if loud else quiet + 1
            if (quiet >= int(silence_seconds / 0.1)
                    or len(audio) >= int(max_seconds / 0.1)):
                break
    audio = np.concatenate(audio)
    return audio if len(audio) > 0.4 * SAMPLE_RATE else None


def record_while_key(vk, max_seconds=30):
    """Push-to-talk: record for as long as the key is held down."""
    block = int(0.1 * SAMPLE_RATE)
    audio = []
    set_orb("listening")
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                        dtype="float32") as stream:
        while key_down(vk) and len(audio) < int(max_seconds / 0.1):
            data, _ = stream.read(block)
            audio.append(data.flatten())
    if not audio:
        return None
    audio = np.concatenate(audio)
    return audio if len(audio) > 0.4 * SAMPLE_RATE else None


def transcribe(m, audio, prompt=None, beam=None, strict=True):
    """Returns (clean lowercase text, original text with punctuation).

    strict=True throws away speech Whisper itself is unsure about, so
    Optimus says nothing instead of acting on a wrong guess.
    """
    if prompt is None:
        prompt = vocab_prompt()
    voiced = 1.0
    try:
        raw_audio = np.asarray(audio, dtype=np.float32)
        step = int(0.1 * SAMPLE_RATE)
        count = len(raw_audio) // step
        if count:
            levels = np.sqrt(np.mean(
                raw_audio[:count * step].reshape(count, step) ** 2, axis=1))
            voiced = float(np.mean(levels > THRESHOLD * 0.8))
    except Exception:
        pass
    if strict and voiced < 0.2:
        print("(ignored a noise, not speech)")
        return "", ""
    scores = []
    segments, _ = m.transcribe(
        normalize_audio(audio), language=SPEECH_LANGUAGE,
        beam_size=beam or BEAM,
        vad_filter=True, temperature=0.0, condition_on_previous_text=False,
        without_timestamps=True, initial_prompt=prompt)
    kept = []
    for s in segments:
        score = getattr(s, "avg_logprob", 0.0)
        if strict and (score < MIN_CONFIDENCE
                       or (getattr(s, "no_speech_prob", 0.0) > 0.6
                           and score < -0.8)):
            print("(ignored unclear speech: %r, confidence %.2f)"
                  % (s.text.strip(), score))
            continue
        kept.append(s.text.strip())
        scores.append(score)
    raw = " ".join(kept).strip()
    text = re.sub(r"[^\w\s]", " ", raw.lower())
    text = " ".join(text.split())
    if text in HALLUCINATIONS:
        return "", ""
    if strict and text in SOCIAL_PHRASES:
        recent = time.time() - last_spoken_at["t"] < 25
        best = max(scores) if scores else -9.0
        if not (recent and voiced >= 0.35 and best > -0.7):
            print("(ignored %r: probably not really said)" % text)
            return "", ""
    if strict:
        # Whisper sometimes just parrots its prompt back on noisy audio.
        prompt_words = set(re.sub(r"[^\w\s]", " ", prompt.lower()).split())
        heard = text.split()
        if len(heard) >= 3 and all(w in prompt_words for w in heard):
            return "", ""
    return text, raw


def load_whisper():
    """Use the graphics card if it works, otherwise the CPU."""
    global BEAM
    if USE_GPU and not os.path.exists(GPU_FLAG):
        open(GPU_FLAG, "w").close()
        try:
            m = WhisperModel(WHISPER_MODEL, device="cuda",
                             compute_type="int8_float16")
            segments, _ = m.transcribe(np.zeros(SAMPLE_RATE, dtype="float32"),
                                       language="en")
            list(segments)
            os.remove(GPU_FLAG)
            BEAM = 4   # the GPU is fast enough to double-check its hearing
            print("Speech recognition running on the GPU")
            return m
        except Exception as error:
            print("GPU not available, using the CPU:", error)
            try:
                os.remove(GPU_FLAG)
            except Exception:
                pass
    elif USE_GPU:
        print("The GPU failed last time, so using the CPU. "
              "Delete gpu_loading.flag to try the GPU again.")
    BEAM = 1
    print("Speech recognition running on the CPU")
    return WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")


# ======================== apps, folders, files ========================
def ps_json(command):
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + command],
            capture_output=True, text=True, encoding="utf-8")
        out = result.stdout.strip()
        if not out:
            return []
        data = json.loads(out)
        return data if isinstance(data, list) else [data]
    except Exception:
        return []


def load_apps():
    apps = {}
    for item in ps_json("Get-StartApps | ConvertTo-Json"):
        apps[norm(item["Name"])] = (item["Name"], item["AppID"])
    apps.pop("", None)
    return apps


def build_index():
    roots = [HOME] + [c + ":\\" for c in "DEFGH"
                      if os.path.exists(c + ":\\")]
    folders, files = {}, {}
    count = 0
    for root in roots:
        top = root.rstrip("\\")
        for dirpath, dirnames, filenames in os.walk(root):
            rel = dirpath[len(top):].strip("\\")
            depth = 0 if rel == "" else rel.count("\\") + 1
            dirnames[:] = [d for d in dirnames
                           if not d.startswith(".")
                           and d.lower() not in SKIP_FOLDERS]
            if depth >= MAX_DEPTH:
                dirnames[:] = []
            for d in dirnames:
                folders[norm(d)] = os.path.join(dirpath, d)
            for f in filenames:
                files[norm(os.path.splitext(f)[0])] = os.path.join(dirpath, f)
            count += len(dirnames) + len(filenames)
            if count > MAX_INDEX:
                break
        if count > MAX_INDEX:
            break
    folders.pop("", None)
    files.pop("", None)
    return folders, files


def load_cache():
    global FOLDERS, FILES
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        FOLDERS, FILES = data["folders"], data["files"]
    except Exception:
        pass


def refresh_index():
    global FOLDERS, FILES
    folders, files = build_index()
    FOLDERS, FILES = folders, files
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"folders": folders, "files": files}, f)
    except Exception:
        pass
    print("Index ready:", len(folders), "folders,", len(files), "files")


def find_best(name, table):
    key = norm(name)
    if len(key) < 2 or not table:
        return None
    if key in table:
        return table[key]
    contains = [k for k in table if key in k]
    if contains:
        return table[min(contains, key=len)]
    if fuzz_process is not None:
        found = fuzz_process.extractOne(key, list(table), scorer=fuzz.ratio,
                                        score_cutoff=70)
        return table[found[0]] if found else None
    if len(table) <= 20000:
        close = difflib.get_close_matches(key, list(table), n=1, cutoff=0.7)
        return table[close[0]] if close else None
    return None


# Real words that look a lot like "optimus" but are not the wake word.
NOT_WAKE = {"optimum", "optimums", "optimal", "optimally", "optimism",
            "optimist", "optimists", "optimistic", "optimize", "optimise",
            "optimized", "optimised", "optimizing", "optimising",
            "optimizer", "optimization", "optimisation"}


def find_wake_word(words):
    for i, w in enumerate(words):
        if w in NOT_WAKE:
            continue
        if (w == WAKE_WORD
                or difflib.SequenceMatcher(None, w, WAKE_WORD).ratio() >= 0.8):
            return i
    return -1


def open_drive(words):
    i = words.index("drive")
    spoken = words[i - 1] if i > 0 else ""
    letter = LETTERS.get(spoken)
    if not letter:
        return "Which drive?"
    path = letter.upper() + ":\\"
    if not os.path.exists(path):
        return "I can't find drive " + letter.upper()
    os.startfile(path)
    return "Opening drive " + letter.upper()


def open_target(words):
    if not words:
        return "Open what?"
    if "drive" in words:
        return open_drive(words)
    kind = None
    if words[0] in ("folder", "file"):
        kind, words = words[0], words[1:]
    elif words[-1] in ("folder", "file"):
        kind, words = words[-1], words[:-1]
    name = " ".join(words)
    key = norm(name)
    if not key:
        return "Open what?"
    if kind != "file" and key in SPECIAL_FOLDERS:
        os.startfile(SPECIAL_FOLDERS[key])
        return "Opening " + name
    if kind is None:
        app = find_best(name, APPS)
        if app:
            subprocess.Popen(["explorer.exe",
                              "shell:AppsFolder\\" + app[1]])
            return "Opening " + app[0]
        if key in WEBSITES:
            webbrowser.open(WEBSITES[key])
            return "Opening " + name
    path = None
    if kind != "file":
        path = find_best(name, FOLDERS)
    if not path and kind != "folder":
        path = find_best(name, FILES)
    if path:
        os.startfile(path)
        return "Opening " + name
    if not FOLDERS and not FILES:
        return "I'm still learning where your files are. Try again in a minute."
    return "I could not find " + name


def close_app(words):
    name = " ".join(words)
    key = norm(name)
    if not key:
        return "Close what?"
    procs = ps_json("Get-Process | Where-Object "
                    "{$_.MainWindowTitle -ne ''} | Select-Object "
                    "Id,ProcessName,MainWindowTitle | ConvertTo-Json")
    me = os.getpid()
    matches = [p for p in procs if p["Id"] != me and
               (key in norm(p["ProcessName"]) or
                key in norm(p["MainWindowTitle"]))]
    if not matches:
        names = {norm(p["ProcessName"]): p for p in procs}
        close = difflib.get_close_matches(key, list(names), n=1,
                                          cutoff=0.7)
        matches = [names[close[0]]] if close else []
    if not matches:
        return "I can't find " + name + " running"
    matches = [p for p in matches
               if p["ProcessName"].lower() not in PROTECTED]
    if not matches:
        return "I can't close that one"
    for p in matches:
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Process -Id %d).CloseMainWindow()" % p["Id"]],
                       capture_output=True)
    return "Closing " + name


# ======================== window control ========================
# Minimize and close work on real window handles, and CHECK the result, so
# Optimus only says "closed" when the window really went away.
WINDOW_FILLER = {"the", "this", "that", "current", "active", "window",
                 "windows", "application", "app", "program", "properly",
                 "please", "it", "one", "now", "completely", "fully",
                 "my", "screen"}
APP_NICE_NAMES = {"msedge": "Edge", "code": "VS Code", "winword": "Word",
                  "excel": "Excel", "powerpnt": "PowerPoint",
                  "explorer": "File Explorer", "whatsapp": "WhatsApp",
                  "chrome": "Chrome", "spotify": "Spotify"}
_u32 = {}


def user32_api():
    """A private, carefully typed handle to the Windows window functions."""
    if not _u32:
        import ctypes.wintypes as wt
        u = ctypes.WinDLL("user32", use_last_error=True)
        u.IsWindowVisible.argtypes = [wt.HWND]
        u.IsWindow.argtypes = [wt.HWND]
        u.IsIconic.argtypes = [wt.HWND]
        u.GetWindowTextLengthW.argtypes = [wt.HWND]
        u.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
        u.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
        u.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [wt.HWND,
                                               ctypes.POINTER(wt.DWORD)]
        u.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
        u.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u.GetForegroundWindow.restype = wt.HWND
        _u32["u"] = u
    return _u32["u"]


def base_name(proc):
    p = (proc or "").lower()
    return p[:-4] if p.endswith(".exe") else p


def friendly_app_name(proc, title):
    base = base_name(proc)
    if base in APP_NICE_NAMES:
        return APP_NICE_NAMES[base]
    if base in ("applicationframehost", ""):
        return title or "that window"
    return base.replace("_", " ").title()


def top_windows():
    """Visible app windows, front-most first: [(hwnd, pid, process, title)]."""
    import ctypes.wintypes as wt
    import psutil
    u = user32_api()
    found = []
    skip_classes = {"Progman", "WorkerW", "Shell_TrayWnd",
                    "Shell_SecondaryTrayWnd"}

    def visit(hwnd, _):
        try:
            if not u.IsWindowVisible(hwnd):
                return True
            length = u.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            if u.GetWindowLongW(hwnd, -20) & 0x80:     # tool window
                return True
            cloaked = ctypes.c_int(0)                   # hidden UWP windows
            ctypes.windll.dwmapi.DwmGetWindowAttribute(
                wt.HWND(hwnd), 14, ctypes.byref(cloaked), 4)
            if cloaked.value:
                return True
            title = ctypes.create_unicode_buffer(length + 1)
            u.GetWindowTextW(hwnd, title, length + 1)
            klass = ctypes.create_unicode_buffer(256)
            u.GetClassNameW(hwnd, klass, 256)
            if klass.value in skip_classes:
                return True
            pid = wt.DWORD(0)
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                proc = psutil.Process(pid.value).name()
            except Exception:
                proc = ""
            found.append((hwnd, pid.value, proc, title.value))
        except Exception:
            pass
        return True

    callback = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)(visit)
    u.EnumWindows(callback, 0)
    return found


def front_window():
    """The window the user is working in (never Optimus itself)."""
    me = os.getpid()
    wins = [w for w in top_windows() if w[1] != me]
    if not wins:
        return None
    front = user32_api().GetForegroundWindow()
    for w in wins:
        if w[0] == front:
            return w
    return wins[0]


def pick_windows(words):
    """Which windows does the user mean? -> (windows, spoken name)."""
    me = os.getpid()
    wins = [w for w in top_windows() if w[1] != me]
    name_words = [w for w in words if w not in WINDOW_FILLER]
    if not name_words:                      # "the current window"
        front = front_window()
        if not front:
            return [], ""
        return [front], friendly_app_name(front[2], front[3])
    key = norm("".join(name_words))
    hits = [w for w in wins if key in norm(base_name(w[2]))
            or key in norm(w[3])]
    if not hits:
        by_app = {}
        for w in wins:
            by_app.setdefault(norm(base_name(w[2])), []).append(w)
        close = difflib.get_close_matches(key, list(by_app), n=1, cutoff=0.7)
        if close:
            hits = by_app[close[0]]
    if not hits:
        return [], " ".join(name_words)
    return hits, friendly_app_name(hits[0][2], hits[0][3])


def minimize_command(words):
    u = user32_api()
    if set(words) & {"all", "everything"}:
        for vk, flags in ((0x5B, 0), (0x44, 0), (0x44, 2), (0x5B, 2)):
            ctypes.windll.user32.keybd_event(vk, 0, flags, 0)   # Win + D
        return "Minimized everything."
    windows, name = pick_windows(words)
    if not windows:
        return ("I can't find %s open." % name) if name else \
            "I can't see a window to minimize."
    for w in windows:
        u.ShowWindow(w[0], 6)                                   # SW_MINIMIZE
    time.sleep(0.4)
    if not any(u.IsIconic(w[0]) for w in windows):
        return "I couldn't minimize %s." % name
    return "Minimized %s." % name


def close_window_command(words, force=False):
    u = user32_api()
    windows, name = pick_windows(words)
    if not windows:
        return ("I can't find %s open." % name) if name else \
            "I can't see a window to close."
    blocked = PROTECTED if force else (PROTECTED - {"explorer"})
    windows = [w for w in windows if base_name(w[2]) not in blocked]
    if not windows:
        return "I can't close that one, %s." % USER_NAME
    if force:
        for pid in sorted({w[1] for w in windows}):
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, creationflags=0x08000000)
        time.sleep(0.7)
        if any(u.IsWindow(w[0]) for w in windows):
            return "I couldn't force %s to close." % name
        return "Force closed %s." % name
    for w in windows:
        u.PostMessageW(w[0], 0x0010, 0, 0)                      # WM_CLOSE
    deadline = time.time() + 3.0
    while time.time() < deadline:
        if not any(u.IsWindow(w[0]) and u.IsWindowVisible(w[0])
                   for w in windows):
            break
        time.sleep(0.15)
    if any(u.IsWindow(w[0]) and u.IsWindowVisible(w[0]) for w in windows):
        return ("%s didn't close. It's probably asking whether to save "
                "something, so take a look. Or say force close %s and I'll "
                "shut it down." % (name, name.lower()))
    time.sleep(0.8)
    import psutil
    stays = [w for w in windows
             if base_name(w[2]) not in ("explorer", "applicationframehost")
             and psutil.pid_exists(w[1])]
    if stays:
        return ("Closed the %s window, but it's still running in the "
                "background. Say force close %s to shut it down completely."
                % (name, name.lower()))
    return "Closed %s." % name


# ======================== laptop powers ========================
def press_key(vk, times=1):
    try:
        for _ in range(times):
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
            time.sleep(0.01)
    except Exception as error:
        print("Key press failed:", error)


def volume_control(t, words):
    numbers = re.findall(r"\d+", t)
    if "mute" in words or "unmute" in words:
        press_key(VK["mute"])
        return "Toggling mute."
    if numbers:
        pct = max(0, min(100, int(numbers[0])))
        press_key(VK["down"], 50)
        if pct:
            press_key(VK["up"], pct // 2)
        return "Volume set to %d percent." % pct
    if any(w in words for w in ("max", "maximum", "full")):
        press_key(VK["up"], 50)
        return "Volume at maximum."
    if any(w in words for w in ("up", "increase", "raise", "louder",
                                "higher")):
        press_key(VK["up"], 5)
        return "Turning it up."
    if any(w in words for w in ("down", "decrease", "lower", "quieter",
                                "reduce")):
        press_key(VK["down"], 5)
        return "Turning it down."
    return None


def get_brightness():
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance -Namespace root/WMI -ClassName "
             "WmiMonitorBrightness).CurrentBrightness"],
            capture_output=True, text=True)
        return int(result.stdout.strip().splitlines()[0])
    except Exception:
        return None


def set_brightness(pct):
    pct = max(0, min(100, pct))
    subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance -Namespace root/WMI -ClassName "
         "WmiMonitorBrightnessMethods | Invoke-CimMethod -MethodName "
         "WmiSetBrightness -Arguments @{Timeout=1; Brightness=%d} "
         "| Out-Null" % pct], capture_output=True)
    return pct


def brightness_command(t, words):
    numbers = re.findall(r"\d+", t)
    if numbers:
        return "Brightness set to %d percent." % set_brightness(
            int(numbers[0]))
    current = get_brightness()
    if current is None:
        return "I can't control the brightness on this display."
    if any(w in words for w in ("up", "increase", "raise", "brighter",
                                "higher")):
        return "Brightness at %d percent." % set_brightness(current + 20)
    if any(w in words for w in ("down", "decrease", "lower", "dim",
                                "darker", "reduce")):
        return "Brightness at %d percent." % set_brightness(current - 20)
    return "Brightness is at %d percent." % current


def media_command(t, words):
    verb, rest = words[0], words[1:]
    only_nouns = all(w in MEDIA_NOUNS for w in rest)
    has_song = any(w in words for w in ("song", "track", "music"))
    if verb in ("pause", "resume") and only_nouns:
        press_key(VK["playpause"])
        return "Done."
    if verb == "play" and only_nouns:
        press_key(VK["playpause"])
        return "Done."
    if ((verb in ("next", "skip") and only_nouns)
            or (("next" in words or "skip" in words) and has_song)):
        press_key(VK["next"])
        return "Skipping to the next track."
    if ((verb in ("previous", "rewind") and only_nouns)
            or ("previous" in words and has_song)):
        press_key(VK["prev"])
        return "Going back to the previous track."
    if verb == "stop" and rest and only_nouns:
        press_key(VK["stop"])
        return "Stopped."
    if verb == "play" and rest:
        return play_query(" ".join(rest))
    if "brightness" in words and len(words) <= 7:
        return brightness_command(t, words)
    if len(words) <= 7 and any(w in words for w in (
            "volume", "mute", "unmute", "louder", "quieter")):
        return volume_control(t, words)
    return None


def play_query(query):
    query = re.sub(r"\s+(on|in|using)\s+(youtube|spotify)$", "", query)
    use_spotify = "spotify" in query
    query = query.replace("spotify", "").strip()
    if not query:
        return "What should I play?"
    if use_spotify:
        os.startfile("spotify:search:" + urllib.parse.quote(query))
        return "Searching Spotify for " + query + "."
    try:
        html = http_get("https://www.youtube.com/results?search_query="
                        + urllib.parse.quote_plus(query))
        match = re.search(r'"videoId":"([\w-]{11})"', html)
        if match:
            webbrowser.open("https://www.youtube.com/watch?v="
                            + match.group(1))
            return "Playing " + query + " on YouTube."
    except Exception as error:
        print("YouTube lookup failed:", error)
    webbrowser.open("https://www.youtube.com/results?search_query="
                    + urllib.parse.quote_plus(query))
    return "Here are the YouTube results for " + query + "."


def battery_status():
    battery = psutil.sensors_battery()
    if battery is None:
        return "I can't read a battery on this machine."
    status = "and charging" if battery.power_plugged else "and not charging"
    return "Battery is at %d percent, %s." % (battery.percent, status)


def system_status():
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory().percent
    text = "Processor is at %d percent and memory is at %d percent." % (
        cpu, ram)
    battery = psutil.sensors_battery()
    if battery is not None:
        text += " Battery is at %d percent." % battery.percent
    return text


# ======================== timers and reminders ========================
def save_alarms():
    with alarm_lock:
        try:
            with open(ALARMS_FILE, "w", encoding="utf-8") as f:
                json.dump(alarms, f)
        except Exception:
            pass


def load_alarms():
    try:
        with open(ALARMS_FILE, encoding="utf-8") as f:
            alarms.extend(json.load(f))
    except Exception:
        pass


def add_alarm(due, kind, spoken, label):
    with alarm_lock:
        alarms.append({"due": due, "kind": kind, "say": spoken,
                       "label": label})
    save_alarms()


def scheduler_loop():
    while True:
        time.sleep(1)
        now = time.time()
        fired = []
        with alarm_lock:
            for a in list(alarms):
                if a["due"] <= now:
                    fired.append(a)
                    alarms.remove(a)
        if fired:
            save_alarms()
            for a in fired:
                announce_queue.put(a["say"])


def process_announcements():
    spoke = False
    while True:
        try:
            message = announce_queue.get_nowait()
        except queue.Empty:
            break
        try:
            import winsound
            winsound.Beep(880, 180)
            winsound.Beep(1175, 250)
        except Exception:
            pass
        say(message)
        spoke = True
    if spoke:
        wait_speech()


def describe_alarms(kind=None):
    with alarm_lock:
        items = [a for a in alarms if kind is None or a["kind"] == kind]
    if not items:
        noun = {"timer": "timers", "reminder": "reminders"}.get(
            kind, "timers or reminders")
        return "You have no active %s." % noun
    parts = []
    for a in sorted(items, key=lambda x: x["due"]):
        if a["kind"] == "timer":
            parts.append("a timer with %s left"
                         % format_duration(a["due"] - time.time()))
        else:
            what = ("to " + a["label"] + " ") if a["label"] else ""
            parts.append("a reminder %sat %s" % (what, format_clock(a["due"])))
    return "You have " + ", and ".join(parts) + "."


def alarms_command(t):
    tt = numberize(t)
    words = tt.split()
    timer = "timer" in words or "timers" in words
    remind = (any(w in words for w in ("remind", "reminder", "reminders",
                                       "alarm", "alarms"))
              or ("wake" in words and "me" in words))
    if not (timer or remind):
        return None
    kind = "timer" if timer else "reminder"
    if any(w in words for w in ("cancel", "clear", "delete", "remove",
                                "stop")):
        with alarm_lock:
            before = len(alarms)
            alarms[:] = [a for a in alarms if a["kind"] != kind]
            removed = before - len(alarms)
        save_alarms()
        if not removed:
            return "There was nothing to cancel."
        return "All %s cleared." % ("timers" if timer else "reminders")
    duration = parse_duration(tt)
    clock = None if (duration or timer) else parse_clock(tt)
    if not duration and not clock:
        if any(w in words for w in ("what", "list", "show", "how", "any",
                                    "check", "left", "have")):
            return describe_alarms(kind)
        if timer:
            return "For how long, " + USER_NAME + "?"
        return ("Tell me when, for example: remind me to call mom in "
                "ten minutes.")
    if timer:
        add_alarm(time.time() + duration, "timer",
                  "Your %s timer is done, %s." % (format_duration(duration),
                                                  USER_NAME), "")
        return "Timer set for %s." % format_duration(duration)
    is_alarm = "alarm" in words or "alarms" in words or "wake" in words
    label = "" if is_alarm else reminder_label(tt)
    if duration:
        due = time.time() + duration
        when = "in " + format_duration(duration)
    else:
        due = clock
        when = "at " + format_clock(clock)
    if is_alarm:
        spoken = "Your alarm is going off, %s." % USER_NAME
    elif label:
        spoken = "Reminder, %s: %s." % (USER_NAME, label)
    else:
        spoken = "Reminder, %s. This is the reminder you asked for." % USER_NAME
    add_alarm(due, "reminder", spoken, label)
    if is_alarm:
        return "Alarm set %s." % when
    return "I'll remind you %s%s." % (("to " + label + " ") if label else "",
                                      when)


# ======================== screenshots ========================
def foreground_title():
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value
    except Exception:
        return ""


def save_shots():
    try:
        with open(SHOTS_FILE, "w", encoding="utf-8") as f:
            json.dump(shots, f)
    except Exception:
        pass


def load_shots():
    try:
        with open(SHOTS_FILE, encoding="utf-8") as f:
            shots.extend(json.load(f))
    except Exception:
        pass


def ocr_entry(entry):
    """Optional: read the text inside a screenshot so it can be searched."""
    try:
        if _ocr["engine"] is None:
            try:
                from rapidocr_onnxruntime import RapidOCR
                _ocr["engine"] = RapidOCR()
            except Exception:
                _ocr["engine"] = False
        if not _ocr["engine"]:
            return
        result, _ = _ocr["engine"](entry["path"])
        entry["text"] = " ".join(r[1] for r in (result or []))
        save_shots()
    except Exception as error:
        print("Screenshot reading failed:", error)


def take_screenshot():
    from PIL import ImageGrab
    os.makedirs(SHOT_DIR, exist_ok=True)
    title = foreground_title()
    now = datetime.now()
    path = os.path.join(SHOT_DIR, now.strftime("screenshot_%Y-%m-%d_%H-%M-%S.png"))
    ImageGrab.grab(all_screens=True).save(path)
    entry = {"path": path, "time": now.timestamp(), "title": title,
             "text": ""}
    shots.append(entry)
    save_shots()
    threading.Thread(target=ocr_entry, args=(entry,), daemon=True).start()
    return path


def screenshot_files():
    files = []
    for folder in (SHOT_DIR, WIN_SHOT_DIR):
        if os.path.isdir(folder):
            for name in os.listdir(folder):
                if name.lower().endswith((".png", ".jpg", ".jpeg")):
                    path = os.path.join(folder, name)
                    try:
                        files.append((os.path.getmtime(path), path))
                    except OSError:
                        pass
    return sorted(files, reverse=True)


SHOT_STOP = {"find", "search", "show", "open", "where", "look", "for", "of",
             "the", "a", "an", "with", "about", "that", "has", "have",
             "showing", "i", "took", "my", "screenshot", "screenshots",
             "from", "in", "on", "me", "latest", "last", "recent",
             "newest", "taken", "and", "it", "was", "is", "to"}


def search_screenshots(t, words):
    day = None
    today = datetime.now().date()
    if "today" in words:
        day = today
    elif "yesterday" in words:
        day = today - timedelta(days=1)
    terms = [w for w in words if w not in SHOT_STOP
             and w not in ("today", "yesterday")]
    best, best_score = None, 0
    for e in shots:
        haystack = (e.get("title", "") + " " + e.get("text", "")).lower()
        score = sum(1 for w in terms if w in haystack)
        if not terms:
            score = 0
        if day and datetime.fromtimestamp(e["time"]).date() == day:
            score += 1 if terms else 2
        if score > best_score and os.path.exists(e["path"]):
            best, best_score = e["path"], score
    if best:
        return best
    if day:
        for mtime, path in screenshot_files():
            if datetime.fromtimestamp(mtime).date() == day:
                return path
    return None


def screenshot_command(t, words):
    if "screenshot" not in words and "screenshots" not in words:
        if not ("screen" in words and any(
                w in words for w in ("capture", "grab", "snap"))):
            return None
    if "folder" in words:
        os.makedirs(SHOT_DIR, exist_ok=True)
        os.startfile(SHOT_DIR)
        return "Opening your screenshots folder."
    if any(w in words for w in ("take", "capture", "grab", "snap", "make")) \
            or words in (["screenshot"], ["screen", "capture"]):
        take_screenshot()
        return "Screenshot saved in your Pictures folder."
    if any(w in words for w in ("latest", "last", "recent", "newest")):
        files = screenshot_files()
        if not files:
            return "I can't find any screenshots yet."
        os.startfile(files[0][1])
        return "Opening your latest screenshot."
    path = search_screenshots(t, words)
    if path:
        os.startfile(path)
        return "Opening that screenshot."
    return ("I couldn't find a matching screenshot. I can search by the "
            "window name, the date, or the text inside it.")


# ======================== weather, news, web search ========================
def ip_location():
    providers = [
        ("https://ipwho.is/", "latitude", "longitude"),
        ("https://ipapi.co/json/", "latitude", "longitude"),
        ("http://ip-api.com/json/?fields=status,city,lat,lon", "lat", "lon"),
    ]
    for url, lat_key, lon_key in providers:
        try:
            data = json.loads(http_get(url, timeout=5))
            if (data.get(lat_key) is not None and data.get("success", True)
                    and data.get("status", "success") == "success"):
                return (data.get("city") or "your area", data[lat_key],
                        data[lon_key])
        except Exception as error:
            print("Location lookup failed:", url, error)
    return (None, None, None)


def get_location(city):
    key = (city or my_city() or "").strip().lower()
    if key in _loc_cache:
        return _loc_cache[key]
    if key:
        data = json.loads(http_get(
            "https://geocoding-api.open-meteo.com/v1/search?name=%s"
            "&count=1&language=en&format=json" % urllib.parse.quote(key)))
        res = (data.get("results") or [None])[0]
        loc = ((res["name"], res["latitude"], res["longitude"])
               if res else (None, None, None))
    else:
        loc = ip_location()
    if loc[1] is not None:
        _loc_cache[key] = loc
    return loc


def weather_fallback(name, lat, lon):
    place = ("%s,%s" % (lat, lon)) if lat is not None else \
        urllib.parse.quote(name)
    text = http_get("https://wttr.in/%s?format=%%C,+%%t,+feels+like+%%f"
                    % place, timeout=8).strip()
    if not text or "<" in text or "Unknown" in text:
        raise ValueError("bad reply from wttr.in")
    return "In %s it's %s." % (name, text.replace("+", ""))


def weather_report(city, tomorrow):
    try:
        name, lat, lon = get_location(city)
    except Exception as error:
        print("Location error:", error)
        return "I can't reach the internet right now, " + USER_NAME + "."
    if lat is None:
        if city or my_city():
            return "I couldn't find that place."
        return ("I couldn't work out where you are, %s. Say: my city is, "
                "and then the name of your city." % USER_NAME)
    try:
        data = json.loads(http_get(
            "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
            "&current=temperature_2m,apparent_temperature,weather_code"
            "&daily=temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,weather_code"
            "&timezone=auto&forecast_days=2" % (lat, lon)))
        cur, day = data["current"], data["daily"]
        i = 1 if tomorrow else 0
        high = round(day["temperature_2m_max"][i])
        low = round(day["temperature_2m_min"][i])
        rain = day["precipitation_probability_max"][i]
        rain_text = (" There is a %d percent chance of rain." % rain
                     if rain is not None and rain >= 20 else "")
        if tomorrow:
            sky = WEATHER_WORDS.get(day["weather_code"][1], "changeable")
            return ("Tomorrow in %s will be %s, with a high of %d and a low "
                    "of %d degrees.%s" % (name, sky, high, low, rain_text))
        sky = WEATHER_WORDS.get(cur["weather_code"], "changeable")
        return ("In %s it's %d degrees and %s, feeling like %d. Today's high "
                "is %d and the low is %d.%s"
                % (name, round(cur["temperature_2m"]), sky,
                   round(cur["apparent_temperature"]), high, low, rain_text))
    except Exception as error:
        print("Weather error:", error)
        try:
            return weather_fallback(name, lat, lon)
        except Exception as error2:
            print("Weather fallback error:", error2)
            return ("I can't reach the weather service right now, "
                    + USER_NAME + ".")


def weather_command(t, words):
    m = re.search(r"\b(?:in|at|for)\s+([a-z][a-z ]*?)"
                  r"(?:\s+(?:today|tomorrow|tonight|now|please))?\s*$", t)
    city = m.group(1).strip() if m else ""
    if city in ("today", "tomorrow", "tonight", "now") or \
            city.startswith("the "):
        city = ""
    return weather_report(city, "tomorrow" in words)


def fetch_headlines(url, count=5, with_source=False):
    root = ET.fromstring(http_get(url, timeout=10))
    out = []
    for item in root.iter("item"):
        raw = (item.findtext("title") or "").strip()
        title, _, source = raw.rpartition(" - ")
        if not title:
            title, source = raw, ""
        title = title.strip().rstrip(".")
        if title:
            out.append("%s (%s)" % (title, source)
                       if with_source and source else title)
        if len(out) >= count:
            break
    return out


def news_loop():
    while True:
        try:
            news_cache["titles"] = fetch_headlines(
                "https://news.google.com/rss?%s" % NEWS_REGION, 6)
        except Exception as error:
            print("News refresh failed:", error)
        time.sleep(1800)


def news_report(words):
    try:
        topic = next((NEWS_TOPICS[w] for w in words if w in NEWS_TOPICS),
                     None)
        if topic:
            url = ("https://news.google.com/rss/headlines/section/topic/%s?%s"
                   % (topic, NEWS_REGION))
        else:
            url = "https://news.google.com/rss?%s" % NEWS_REGION
        titles = fetch_headlines(url, 5)
        if not titles:
            return "I couldn't find any headlines."
        ordinals = ["First", "Second", "Third", "Fourth", "Fifth"]
        return (["Here are the top headlines, " + USER_NAME + "."]
                + ["%s, %s." % (ordinals[i], t) for i, t in enumerate(titles)])
    except Exception as error:
        print("News error:", error)
        return "I can't reach the news service right now, " + USER_NAME + "."


def research_query(t):
    for pattern in RESEARCH_RES:
        m = re.match(pattern, t)
        if m:
            return m.group(1).strip()
    return None


def search_news(query):
    url = "https://news.google.com/rss/search?q=%s&%s" % (
        urllib.parse.quote_plus(query), NEWS_REGION)
    return fetch_headlines(url, 5, with_source=True)


def wiki_summary(query):
    found = json.loads(http_get(
        "https://en.wikipedia.org/w/rest.php/v1/search/page?q=%s&limit=1"
        % urllib.parse.quote(query)))
    pages = found.get("pages") or []
    if not pages:
        return ""
    summary = json.loads(http_get(
        "https://en.wikipedia.org/api/rest_v1/page/summary/%s"
        % urllib.parse.quote(pages[0]["key"], safe="")))
    return first_sentences(summary.get("extract", ""), 3, 500)


def ddg_results(query):
    page = http_get("https://html.duckduckgo.com/html/?q="
                    + urllib.parse.quote_plus(query), timeout=8)
    titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', page,
                          re.S)
    out = []
    for title, snippet in zip(titles, snippets):
        t = html_lib.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        sn = html_lib.unescape(re.sub(r"<[^>]+>", "", snippet)).strip()
        out.append("%s: %s" % (t, sn[:220]))
        if len(out) >= 3:
            break
    return out


def gather_sources(query):
    """Collect fresh facts from news, an encyclopedia and the web."""
    found = {}

    def run(name, fn):
        try:
            found[name] = fn(query)
        except Exception as error:
            print("%s lookup failed: %s" % (name, error))

    jobs = [("news", search_news), ("wiki", wiki_summary),
            ("web", ddg_results)]
    threads = [threading.Thread(target=run, args=job, daemon=True)
               for job in jobs]
    for th in threads:
        th.start()
    deadline = time.time() + 12
    for th in threads:
        th.join(max(0.1, deadline - time.time()))
    parts = []
    if found.get("news"):
        parts.append("Recent news: " + " | ".join(found["news"]) + ".")
    if found.get("wiki"):
        parts.append("Encyclopedia: " + found["wiki"])
    if found.get("web"):
        parts.append("Web results: " + " | ".join(found["web"]))
    return " ".join(parts)[:2400]


GOOGLE_HINTS = {"best", "price", "prices", "buy", "cheap", "near", "review",
                "reviews", "vs", "versus", "deal", "deals", "download",
                "tutorial"}


def web_search(query):
    query = query.strip()
    if not query:
        return "What should I search for?"
    results_url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(
        query)
    if any(w in GOOGLE_HINTS for w in query.split()):
        webbrowser.open(results_url)
        return "Here are the search results for " + query + "."
    try:
        found = json.loads(http_get(
            "https://en.wikipedia.org/w/rest.php/v1/search/page?q=%s&limit=1"
            % urllib.parse.quote(query)))
        pages = found.get("pages") or []
        if pages:
            summary = json.loads(http_get(
                "https://en.wikipedia.org/api/rest_v1/page/summary/%s"
                % urllib.parse.quote(pages[0]["key"], safe="")))
            extract = summary.get("extract", "")
            if extract:
                return first_sentences(extract)
    except Exception as error:
        print("Search error:", error)
    webbrowser.open(results_url)
    return "I've opened the search results for you."


# ======================== voice lock (only your voice) ========================
def load_speaker():
    try:
        import sherpa_onnx
        if not os.path.exists(SPEAKER_MODEL_PATH):
            print("Voice lock model not found, so the voice lock is off.")
            return
        config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=SPEAKER_MODEL_PATH, num_threads=2, debug=False,
            provider="cpu")
        speaker["extractor"] = sherpa_onnx.SpeakerEmbeddingExtractor(config)
        if os.path.exists(VOICEPRINT_FILE):
            speaker["print"] = np.load(VOICEPRINT_FILE)
            try:      # a print made with a different model can't be compared
                size = int(getattr(speaker["extractor"], "dim", 0)) or len(
                    embed(np.random.randn(SAMPLE_RATE * 2).astype(
                        np.float32) * 0.05))
                if speaker["print"].reshape(-1).shape[0] != size:
                    print("Your saved voiceprint (%d numbers) was made with a "
                          "different voice-lock model (%d). It cannot be "
                          "used, so the voice lock is waiting for you to say: "
                          "learn my voice." % (
                              speaker["print"].reshape(-1).shape[0], size))
                    speaker["print"] = None
            except Exception as error:
                print("Could not check the voiceprint:", error)
        print("Voice lock ready" + (
            "" if speaker["print"] is not None
            else " (not trained yet - say: learn my voice)"))
    except Exception as error:
        print("Voice lock unavailable:", error)


def lock_enabled():
    return bool(settings.get("voice_lock", VOICE_LOCK))


def voice_lock_active():
    return (lock_enabled() and speaker["extractor"] is not None
            and speaker["print"] is not None)


def embed(audio):
    extractor = speaker["extractor"]
    stream = extractor.create_stream()
    stream.accept_waveform(sample_rate=SAMPLE_RATE,
                           waveform=np.asarray(audio, dtype=np.float32))
    stream.input_finished()
    vec = np.asarray(extractor.compute(stream), dtype=np.float32)
    return vec / (np.linalg.norm(vec) + 1e-9)


def speaker_ok(audio, strict=False):
    """True if this sounds like the enrolled owner (or the lock is off)."""
    if not voice_lock_active():
        return True
    try:
        score = float(np.dot(embed(audio), speaker["print"]))
    except Exception as error:
        print("Voice check failed:", error)
        return not strict
    need = float(settings.get("lock_threshold", VOICE_LOCK_THRESHOLD))
    if not strict and len(audio) < SAMPLE_RATE:
        need -= 0.08
    ok = score >= need
    print("Voice match: %.2f (needs %.2f) -> %s"
          % (score, need, "ok" if ok else "REJECTED"))
    if not ok:
        log_event("rejected voice", "score %.2f" % score)
    return ok


def enroll_voice():
    if speaker["extractor"] is None:
        say("The voice lock model isn't installed yet, %s." % USER_NAME)
        return
    say("Voice training. I'll say a sentence, and you repeat it after me. "
        "We'll do six.")
    wait_speech()
    vectors = []
    for number, sentence in enumerate(ENROLL_PROMPTS, 1):
        for attempt in range(2):
            say(sentence)
            wait_speech()
            set_orb("listening")
            audio = record_until_silence(max_seconds=10, wait_seconds=8)
            if audio is not None and len(audio) >= 1.0 * SAMPLE_RATE:
                vectors.append(embed(audio))
                break
            say("I didn't catch that. Once more.")
            wait_speech()
    if len(vectors) < 4:
        say("I couldn't get enough clear samples. Please try again in a "
            "quieter place.")
        return
    mean = np.mean(vectors, axis=0)
    mean = mean / (np.linalg.norm(mean) + 1e-9)
    np.save(VOICEPRINT_FILE, mean)
    speaker["print"] = mean
    scores = [float(np.dot(v, mean)) for v in vectors]
    average = sum(scores) / len(scores)
    threshold = round(max(0.35, min(0.5, average - 0.3)), 2)
    save_setting("lock_threshold", threshold)
    save_setting("voice_lock", True)
    print("Voice training scores:", [round(s, 2) for s in scores],
          "threshold set to", threshold)
    say("Done, %s. From now on I'll answer only to your voice." % USER_NAME)


def voice_lock_command(t, words):
    if "voice" not in words or "lock" not in words:
        return None
    if "off" in words or "disable" in words:
        save_setting("voice_lock", False)
        return "Voice lock off. I'll answer to anyone now."
    if "on" in words or "enable" in words:
        save_setting("voice_lock", True)
        if speaker["print"] is None:
            return ("Voice lock is on, but I haven't learned your voice yet. "
                    "Say: learn my voice.")
        return "Voice lock on. I'll answer only to you."
    if voice_lock_active():
        return "Voice lock is on and working."
    if speaker["extractor"] is None:
        return "The voice lock model isn't installed yet."
    if speaker["print"] is None:
        return "I haven't learned your voice yet. Say: learn my voice."
    return "Voice lock is off."


VOICE_VERBS = {"change", "switch", "use", "set", "make", "speak", "talk",
               "sound", "go", "put", "turn", "back", "become", "give",
               "choose", "pick", "select", "swap"}


def voice_style_command(t, words):
    if "voice" not in words or not (VOICE_VERBS & set(words)):
        return None
    for name, pack in VOICE_PACKS.items():
        if name in words and name not in ("jarvis", "friendly", "overlord"):
            save_setting("voice_style", name)
            return "Switching to the %s voice." % pack[4]
    if any(w in words for w in ("megatron", "overlord", "villain", "deep",
                                "menacing")):
        save_setting("voice_style", "overlord")
        return "As you command. The overlord voice is online."
    if any(w in words for w in ("jarvis", "butler", "british", "male",
                                "man")):
        save_setting("voice_style", "jarvis")
        return "Back to the butler voice, %s." % USER_NAME
    if any(w in words for w in ("friendly", "soft", "female", "woman",
                                "girl", "lady", "normal", "default")):
        save_setting("voice_style", "friendly")
        return "Hi! I'll use my friendly voice from now on."
    return None


# ======================== confirmations, code red, power ========================
YES_WORDS = {"yes", "execute", "confirm", "confirmed", "affirmative",
             "proceed", "sure"}
NO_WORDS = {"no", "abort", "cancel", "stop", "negative", "nope"}


def confirm(prompt_text, timeout=10):
    """Ask out loud, then wait for a spoken yes in the owner's voice."""
    say(prompt_text)
    wait_speech()
    set_orb("listening")
    audio = record_until_silence(max_seconds=6, silence_seconds=0.8,
                                 wait_seconds=timeout)
    if audio is None:
        return False
    if not speaker_ok(audio, strict=True):
        say("Voice not recognised. Standing down.")
        wait_speech()
        return False
    text, _ = transcribe(model, audio, prompt="yes execute, abort, confirm")
    heard = set(text.split())
    print("Confirmation heard:", text)
    return bool(heard & YES_WORDS) and not (heard & NO_WORDS)


def close_all_apps():
    procs = ps_json("Get-Process | Where-Object "
                    "{$_.MainWindowTitle -ne ''} | Select-Object "
                    "Id,ProcessName,MainWindowTitle | ConvertTo-Json")
    me = os.getpid()
    skip = PROTECTED | {"searchhost", "shellexperiencehost",
                        "startmenuexperiencehost", "textinputhost",
                        "lockapp", "widgets"}
    closed = 0
    for p in procs:
        if p["Id"] == me or p["ProcessName"].lower() in skip:
            continue
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Process -Id %d).CloseMainWindow()" % p["Id"]],
                       capture_output=True)
        closed += 1
    return closed


def code_red():
    ok = confirm("Code red acknowledged. This will close every open "
                 "application and shut the system down. Are you absolutely "
                 "sure? Say yes, execute, to proceed, or abort to stand "
                 "down.", timeout=12)
    if not ok:
        say("Code red cancelled. Standing down.")
        return
    say("Confirmed. Closing all applications. System shutdown in thirty "
        "seconds. Say abort to cancel.")
    wait_speech()
    close_all_apps()
    subprocess.run(["shutdown", "/s", "/t", "30", "/c", "Optimus code red"],
                   capture_output=True)
    for _ in range(6):
        audio = record_until_silence(max_seconds=4, silence_seconds=0.7,
                                     wait_seconds=5)
        if audio is None or not speaker_ok(audio, strict=True):
            continue
        text, _ = transcribe(model, audio, prompt="abort, cancel")
        if set(text.split()) & {"abort", "cancel", "stop"}:
            subprocess.run(["shutdown", "/a"], capture_output=True)
            say("Shutdown aborted. Standing down.")
            return


def run_action(name):
    if name == "shutdown":
        subprocess.run(["shutdown", "/s", "/t", "20"], capture_output=True)
        say("Shutting down in twenty seconds. Right-click my tray icon and "
            "choose Abort shutdown to cancel.")
    elif name == "restart":
        subprocess.run(["shutdown", "/r", "/t", "20"], capture_output=True)
        say("Restarting in twenty seconds. Right-click my tray icon and "
            "choose Abort shutdown to cancel.")
    elif name == "sleep":
        say("Going to sleep. Good night, %s." % USER_NAME)
        wait_speech()
        subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState",
                          "0,1,0"])
    elif name == "recycle":
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Clear-RecycleBin -Force -ErrorAction "
                        "SilentlyContinue"], capture_output=True)
        say("Recycle bin emptied.")


PC_WORDS = ("laptop", "computer", "pc", "system", "windows", "machine")


def power_command(t, words):
    pc = any(w in words for w in PC_WORDS)
    if ("recycle" in words and "bin" in words
            and any(w in words for w in ("empty", "clear"))):
        return ("confirm", "recycle",
                "Permanently empty the recycle bin? Say yes, execute, to "
                "confirm.")
    if pc and (("shut" in words and "down" in words) or "shutdown" in words
               or ("power" in words and "off" in words)):
        return ("confirm", "shutdown",
                "Shut the computer down? Say yes, execute, to confirm.")
    if (pc or len(words) <= 3) and any(w in words for w in
                                       ("restart", "reboot")):
        return ("confirm", "restart",
                "Restart the computer? Say yes, execute, to confirm.")
    if pc and "sleep" in words:
        return ("confirm", "sleep",
                "Put the computer to sleep? Say yes, execute, to confirm.")
    return None


# ======================== memory, notes, to-do ========================
def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def memory_text():
    items = load_json(MEMORY_FILE, [])
    return " | ".join(items)[-1200:]


def memory_command(t):
    m = re.match(r"^remember(?: that)?\s+(.+)$", t)
    if m:
        items = load_json(MEMORY_FILE, [])
        items.append(m.group(1).strip())
        save_json(MEMORY_FILE, items[-60:])
        return "Noted. I'll remember that."
    if any(p in t for p in ("what do you remember", "what do you know about me",
                            "what did i tell you")):
        items = load_json(MEMORY_FILE, [])
        if not items:
            return "You haven't asked me to remember anything yet."
        return ["Here's what I remember."] + [i + "." for i in items[-8:]]
    if t in ("forget everything", "clear your memory", "clear my memory",
             "wipe your memory"):
        save_json(MEMORY_FILE, [])
        return "Memory cleared."
    m = re.match(r"^forget(?: that| about)?\s+(.+)$", t)
    if m:
        key = re.sub(r"^(?:the|my|about)\s+", "", m.group(1).strip())
        items = load_json(MEMORY_FILE, [])
        keep = [i for i in items if key not in i.lower()]
        save_json(MEMORY_FILE, keep)
        return ("Forgotten." if len(keep) < len(items)
                else "I didn't have anything about that.")
    return None


# ======================== long-term memory (v13) ========================
# Optimus now keeps every chat on disk, learns lasting facts about you, and
# feeds the right bits back into its brain, so "what I told you yesterday"
# survives restarts, shutdowns and new days.
CONVO_FILE = os.path.join(BASE_DIR, "conversation_log.json")
FACTS_FILE = os.path.join(BASE_DIR, "facts.json")
mem_lock = threading.RLock()
mem_state = {"turns": None, "facts": None, "pending": [], "last_extract": 0.0}
MAX_TURNS = 800
MAX_FACTS = 160
KEEP_DAYS = 120
STOP_WORDS = set((
    "about above after again also always am an and any are as at be been "
    "before being below between both but by can could did do does doing "
    "down during each few for from further had has have having he her here "
    "hers him his how i if in into is it its just me more most my no nor "
    "not now of off on once only or other our out over own same she should "
    "so some such than that the their them then there these they this "
    "those through to too under until up very was we were what when where "
    "which while who whom why will with would you your yours yesterday "
    "today tell told said remember please optimus sir hey okay yes yeah "
    "know think want need like get got going let make made say talk "
    "something anything everything thing things really actually").split())
FACT_RE = re.compile(
    r"^(?:i(?: am|m|'m| m)|i have|i(?:'ve| ve|ve)|i like|i love|i hate|"
    r"i prefer|i enjoy|i study|i work|i live|i was born|i play|i use|"
    r"i want to|i need to|i plan to|i(?:'m| m|m| am) planning|"
    r"i(?:'m| m|m| am) (?:going to|learning|studying|working|building|"
    r"making|preparing)|i(?:'ll| ll|ll| will)|"
    r"my (?:name|birthday|exam|exams|test|tests|interview|class|classes|"
    r"project|projects|college|university|friend|friends|brother|sister|"
    r"mom|dad|mother|father|girlfriend|boyfriend|favourite|favorite|goal|"
    r"dream|hobby|hobbies|job|internship|semester|timetable|schedule|"
    r"assignment|deadline|results?|laptop|phone|car|bike|dog|cat|pet|"
    r"city|hometown|home|room|roommate|teacher|professor|sir|mam|"
    r"birthday|age|number|email|plan|plans)\b|"
    r"call me|you can call me|remember i|note that i)\b")
FACT_SKIP = re.compile(
    r"\b(tired|hungry|bored|sleepy|fine|okay|ok|good|great|back|here|done|"
    r"ready|sorry|sure|not sure|going to sleep|going to bed|so tired|"
    r"thirsty|late|busy right now|in a hurry|listening|talking to you|"
    r"asking you|saying|just testing|testing)\b")
RECALL_CUES = ("told", "tell you", "said", "say ", "talk", "discuss",
               "remember", "ask", "mention", "conversation", "chat",
               "we did", "did we", "did i", "was i")
QUESTION_WORDS = ("what", "how", "can", "do", "does", "did", "is", "are",
                  "why", "when", "where", "who", "will", "could", "would",
                  "should", "tell", "give", "show", "open", "play", "set")


def _atomic_save(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as error:
        print("Memory save problem:", error)


def _load_list(path):
    data = load_json(path, [])
    return data if isinstance(data, list) else []


def load_turns():
    with mem_lock:
        if mem_state["turns"] is None:
            turns = [x for x in _load_list(CONVO_FILE)
                     if isinstance(x, dict) and "u" in x and "t" in x]
            cut = time.time() - KEEP_DAYS * 86400
            mem_state["turns"] = [x for x in turns if x["t"] >= cut][-MAX_TURNS:]
        return mem_state["turns"]


def load_facts():
    with mem_lock:
        if mem_state["facts"] is None:
            facts = [x for x in _load_list(FACTS_FILE)
                     if isinstance(x, dict) and "f" in x and "t" in x]
            mem_state["facts"] = facts[-MAX_FACTS:]
        return mem_state["facts"]


def _norm(text):
    return re.sub(r"[^a-z0-9 ]+", "", text.lower()).strip()


def add_fact(text, source="rule"):
    """Remember one lasting fact. Returns True if it was new."""
    text = re.sub(r"\s+", " ", (text or "")).strip(" .")
    if len(text) < 6 or len(text) > 220:
        return False
    key = _norm(text)
    with mem_lock:
        facts = load_facts()
        for old in facts:
            other = _norm(old["f"])
            if key == other or (
                    len(key) > 12 and difflib.SequenceMatcher(
                        None, key, other).ratio() > 0.86):
                old["t"] = time.time()          # seen again: refresh
                _atomic_save(FACTS_FILE, facts)
                return False
        facts.append({"t": time.time(), "f": text, "s": source})
        del facts[:-MAX_FACTS]
        _atomic_save(FACTS_FILE, facts)
    return True


def rule_fact(text):
    """A quick, no-AI check: did the user just tell us something lasting?"""
    t = re.sub(r"\s+", " ", (text or "").lower()).strip(" .!")
    words = t.split()
    if not 4 <= len(words) <= 28 or "?" in text:
        return None
    if words[0] in QUESTION_WORDS or not FACT_RE.match(t):
        return None
    if FACT_SKIP.search(t) and len(words) <= 6:
        return None
    return t[0].upper() + t[1:]


def memory_observe(command):
    """Called for everything you say or type, before it is run."""
    fact = rule_fact(command)
    if fact:
        add_fact(fact, "said")
    mem_state["last_user"] = command


def log_turn(user, said):
    user = (user or "").strip()
    said = (said or "").strip()
    if not user:
        return
    with mem_lock:
        turns = load_turns()
        turns.append({"t": time.time(), "u": user[:400], "a": said[:600]})
        del turns[:-MAX_TURNS]
        _atomic_save(CONVO_FILE, turns)
        mem_state["pending"].append((user[:300], said[:300]))
    set_ = settings.get("smart_memory", True)
    if set_:
        extract_wake.set()


def day_label(t):
    then = datetime.fromtimestamp(t)
    days = (datetime.now().date() - then.date()).days
    clock = then.strftime("%I:%M %p").lstrip("0").lower()
    if days == 0:
        return "today " + clock
    if days == 1:
        return "yesterday " + clock
    if days < 7:
        return "%s %s" % (then.strftime("%A"), clock)
    return then.strftime("%d %b")


def _keywords(text):
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())
            if w not in STOP_WORDS}


def day_in_question(question):
    """The calendar day the user is asking about, if any."""
    q = " " + (question or "").lower() + " "
    today = datetime.now().date()
    if " yesterday" in q or "last night" in q:
        return today - timedelta(days=1)
    if "day before yesterday" in q:
        return today - timedelta(days=2)
    m = re.search(r"\b(\d+|two|three|four|five|six) days ago\b", q)
    if m:
        n = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}.get(
            m.group(1)) or int(m.group(1))
        return today - timedelta(days=n)
    for i, name in enumerate(("monday", "tuesday", "wednesday", "thursday",
                              "friday", "saturday", "sunday")):
        if "last " + name in q:
            back = (today.weekday() - i) % 7 or 7
            return today - timedelta(days=back)
    if " today" in q or " this morning" in q or "earlier" in q:
        return today
    return None


def memory_context(question=""):
    """Text for the brain's system prompt: what it has learned and said."""
    out = []
    facts = load_facts()
    if facts:
        picked, used = [], 0
        q_words = _keywords(question)
        ranked = sorted(facts, key=lambda x: (
            len(q_words & _keywords(x["f"])) * 3 + x["t"] / 1e9),
            reverse=True)
        best = [facts[r] for k, r in memory_rank(question)
                if k == "fact" and r < len(facts)]
        ranked = best + [x for x in ranked if x not in best]
        for fact in ranked:
            line = "%s (%s)" % (fact["f"], datetime.fromtimestamp(
                fact["t"]).strftime("%d %b"))
            if used + len(line) > 1100:
                break
            picked.append(line)
            used += len(line) + 3
        out.append("You have a real long-term memory that survives restarts. "
                   "Lasting things the user has told you: "
                   + " | ".join(picked) + ".")
    turns = load_turns()
    if turns:
        now = time.time()
        cue = any(c in (question or "").lower() for c in RECALL_CUES)
        day = day_in_question(question) if cue else None
        chosen = []
        if day is not None:
            chosen = [x for x in turns
                      if datetime.fromtimestamp(x["t"]).date() == day][-9:]
        else:
            older = [x for x in turns if now - x["t"] > 1500]
            chosen = older[-3:]
            q_words = _keywords(question)
            if q_words:
                scored = []
                for x in older[:-3]:
                    score = len(q_words & _keywords(x["u"] + " " + x["a"]))
                    if score >= 2 or (score == 1 and len(q_words) <= 2):
                        scored.append((score, x["t"], x))
                for k, r in memory_rank(question):
                    if k == "turn" and r < len(turns) and turns[r] in older[:-3]:
                        scored.append((3, turns[r]["t"], turns[r]))
                scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
                for _, _, x in scored[:3]:
                    if x not in chosen:
                        chosen.append(x)
                chosen.sort(key=lambda x: x["t"])
        if chosen:
            lines = ["[%s] user: %s / you: %s" % (
                day_label(x["t"]), x["u"][:150], x["a"][:110])
                for x in chosen]
            out.append("Earlier conversations from your saved memory "
                       "(never claim you can't remember past days; answer "
                       "from these): " + " || ".join(lines) + ".")
        elif day is not None:
            out.append("Your saved memory has no conversation from that "
                       "day, so say honestly that nothing was saved then.")
    return " ".join(out)


# ---- asking the brain itself to pick out the lasting facts ----
extract_wake = threading.Event()
EXTRACT_PROMPT = (
    "Below is a short chat between a user and their assistant. List only "
    "LASTING facts about the user (their studies, plans, deadlines, "
    "preferences, people, projects, habits, goals). Skip chit-chat, "
    "questions, jokes and anything temporary. Write each fact on its own "
    "line starting with '- ', as a short plain sentence starting with "
    "'The user'. At most 4 lines. If there is nothing lasting, write NONE.")


def _ask_once(system, user_text):
    """One non-streaming question to whichever brain is available."""
    messages = [{"role": "user", "content": user_text}]
    if online_ready():
        try:
            return "".join(online_chunks(system, messages, False))
        except Exception as error:
            print("Memory (online) skipped:", error)
    return "".join(local_chunks(system, messages))


def parse_fact_lines(reply):
    found = []
    for line in (reply or "").splitlines():
        line = line.strip()
        if not line.startswith(("-", "*", "•")):
            continue
        line = line.lstrip("-*• ").strip()
        if line.lower().startswith("the user") and 10 <= len(line) <= 200:
            found.append(line)
    return found[:4]


def extract_facts_now(pairs):
    text = "\n".join("User: %s\nAssistant: %s" % p for p in pairs)
    reply = _ask_once(EXTRACT_PROMPT, text)
    added = 0
    for line in parse_fact_lines(reply):
        if add_fact(line, "ai"):
            added += 1
    return added


def extractor_loop():
    while True:
        extract_wake.wait(60)
        extract_wake.clear()
        try:
            if not settings.get("smart_memory", True):
                continue
            with mem_lock:
                pending = list(mem_state["pending"])
            idle = (not working["on"]
                    and time.time() - last_spoken_at["t"] > 20)
            if not pending or not idle:
                continue
            enough = len(pending) >= 4 or (
                time.time() - mem_state["last_extract"] > 900)
            if not enough:
                continue
            with mem_lock:
                mem_state["pending"] = []
            mem_state["last_extract"] = time.time()
            extract_facts_now(pending[-6:])
        except Exception as error:
            print("Memory learning skipped:", error)


# ---- voice commands about memory ----
_memory_command_v12 = memory_command


def _fact_list(limit=6):
    facts = sorted(load_facts(), key=lambda x: x["t"], reverse=True)[:limit]
    return [f["f"].rstrip(".") + "." for f in facts]


def memory_command(t):
    day_words = ("yesterday", "today", "last night", "earlier", "days ago",
                 "last monday", "last tuesday", "last wednesday",
                 "last thursday", "last friday", "last saturday",
                 "last sunday")
    asks_past = (any(p in t for p in ("what did i tell you",
                                      "what did i say", "what did we talk",
                                      "what did we discuss",
                                      "what have i told you",
                                      "do you remember what i",
                                      "do you remember yesterday",
                                      "what did i ask you",
                                      "what was i saying"))
                 or t.startswith("do you remember"))
    if asks_past and any(w in t for w in day_words):
        day = day_in_question(t)
        turns = [x for x in load_turns()
                 if day and datetime.fromtimestamp(x["t"]).date() == day]
        facts = [f for f in load_facts() if day and datetime.fromtimestamp(
            f["t"]).date() == day]
        name = "yesterday" if day == datetime.now().date() - timedelta(
            days=1) else ("today" if day == datetime.now().date()
                          else day.strftime("%A the %d of %B"))
        if not turns and not facts:
            return "I don't have anything saved from %s." % name
        lines = ["Here's what we covered %s." % name]
        seen = set()
        for f in facts[:4]:
            lines.append("You told me: " + f["f"].rstrip(".") + ".")
            seen.add(_norm(f["f"]))
        for x in turns:
            if len(lines) >= 7:
                break
            if _norm(x["u"]) in seen:
                continue
            lines.append("You said: " + x["u"].rstrip(".") + ".")
        return lines
    if any(p in t for p in ("what do you remember about me",
                            "what do you know about me",
                            "what have you learned about me")):
        items = load_json(MEMORY_FILE, [])
        facts = _fact_list(6)
        if not items and not facts:
            return ("I haven't learned much yet. Just talk to me normally "
                    "and I'll pick things up.")
        return (["Here's what I know."] + [i + "." for i in items[-4:]]
                + facts)
    if t in ("forget everything", "clear your memory", "clear my memory",
             "wipe your memory", "forget everything about me"):
        with mem_lock:
            mem_state["turns"], mem_state["facts"] = [], []
            mem_state["pending"] = []
            _atomic_save(CONVO_FILE, [])
            _atomic_save(FACTS_FILE, [])
        save_json(MEMORY_FILE, [])
        return "Everything is wiped. Memory, facts and past chats."
    if t in ("forget our conversations", "clear conversation history",
             "forget our chats", "clear our chat history"):
        with mem_lock:
            mem_state["turns"] = []
            _atomic_save(CONVO_FILE, [])
        return "Past conversations cleared."
    m = re.match(r"^forget(?: that| about)?\s+(.+)$", t)
    if m:
        key = re.sub(r"^(?:the|my|about)\s+", "", m.group(1).strip())
        with mem_lock:
            facts = load_facts()
            keep = [f for f in facts if key not in f["f"].lower()]
            if len(keep) < len(facts):
                mem_state["facts"] = keep
                _atomic_save(FACTS_FILE, keep)
                removed = True
            else:
                removed = False
        reply = _memory_command_v12(t)
        if removed and (reply is None or "didn't have" in str(reply)):
            return "Forgotten."
        return reply
    return _memory_command_v12(t)


def memory_stats():
    turns, facts = load_turns(), load_facts()
    latest = sorted(facts, key=lambda x: x["t"], reverse=True)[:5]
    days = {datetime.fromtimestamp(x["t"]).date() for x in turns}
    return {"turns": len(turns), "facts": len(facts), "days": len(days),
            "latest": [f["f"] for f in latest]}


def start_memory():
    load_turns()
    load_facts()
    threading.Thread(target=extractor_loop, daemon=True).start()


def notes_command(t):
    m = re.match(r"^(?:take a note|make a note|note down|write down)"
                 r"(?: that)?\s+(.+)$", t)
    if m:
        with open(NOTES_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (datetime.now().strftime("%d %b %H:%M"),
                                   m.group(1).strip()))
        return "Noted."
    if t in ("read my notes", "read notes", "show my notes", "what are my notes"):
        try:
            with open(NOTES_FILE, encoding="utf-8") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
        except Exception:
            lines = []
        if not lines:
            return "You have no notes yet."
        return ["Your latest notes."] + [re.sub(r"^\[[^\]]*\]\s*", "", ln)
                                         + "." for ln in lines[-5:]]
    if t in ("open my notes", "open notes"):
        if os.path.exists(NOTES_FILE):
            os.startfile(NOTES_FILE)
            return "Opening your notes."
        return "You have no notes yet."
    if t in ("clear my notes", "delete my notes"):
        try:
            os.remove(NOTES_FILE)
        except Exception:
            pass
        return "Notes cleared."
    return None


LIST_WORDS = r"(?:my |the )?(?:to do |todo |shopping |task )?list"


def todo_command(t):
    items = load_json(TODO_FILE, [])
    m = (re.match(r"^add\s+(.+?)\s+(?:to|on)\s+" + LIST_WORDS + "$", t)
         or re.match(r"^put\s+(.+?)\s+on\s+" + LIST_WORDS + "$", t))
    if m:
        items.append(m.group(1).strip())
        save_json(TODO_FILE, items)
        return "Added. You now have %d item%s on your list." % (
            len(items), "" if len(items) == 1 else "s")
    if any(p in t for p in ("what s on my list", "what is on my list",
                            "read my list", "show my list",
                            "my to do list", "my todo list")):
        if not items:
            return "Your list is empty."
        return ["You have %d item%s." % (len(items),
                                        "" if len(items) == 1 else "s")] \
            + [i + "." for i in items[:10]]
    if t in ("clear my list", "clear my to do list", "empty my list"):
        save_json(TODO_FILE, [])
        return "List cleared."
    m = (re.match(r"^(?:remove|delete)\s+(.+?)\s+from\s+" + LIST_WORDS + "$", t)
         or re.match(r"^(?:i finished|i completed|mark|tick off|cross off)\s+"
                     r"(.+?)(?:\s+as done|\s+done)?$", t))
    if m and items:
        key = m.group(1).strip()
        keep = [i for i in items if key not in i.lower()]
        if len(keep) < len(items):
            save_json(TODO_FILE, keep)
            return "Done. Removed it from your list."
        return "I couldn't find that on your list."
    return None


# ======================== modes, quiz, focus, gaming ========================
def mode_command(t, words):
    if "sarcasm" in words:
        if any(w in words for w in ("high", "max", "more", "up")):
            save_setting("mode", "sarcastic")
            return "Sarcasm turned up. Try to keep up."
        if any(w in words for w in ("low", "off", "less", "zero", "down")):
            save_setting("mode", "friendly")
            return "Sarcasm off. I'll be nice."
        save_setting("mode", "normal")
        return "Sarcasm back to normal."
    if "mode" in words:
        for name in MODES:
            if name in words:
                save_setting("mode", name)
                return "%s mode on." % name.title()
    m = re.match(r"^(?:quiz me|test me|give me a quiz)(?: on| about)?\s*(.*)$",
                 t)
    if m:
        quiz["topic"] = m.group(1).strip() or "general knowledge"
        return ("ask", "Start the quiz now with your first question.", "",
                "none")
    if t in ("stop quiz", "end quiz", "stop the quiz", "quiz over"):
        quiz["topic"] = None
        return "Quiz ended. Nicely done."
    return None


def focus_command(t, words):
    focus = ("focus" in words or "pomodoro" in words
             or ("study" in words and "session" in words))
    if not focus:
        return None
    if any(w in words for w in ("stop", "end", "cancel")):
        with alarm_lock:
            had = any(a["kind"] == "focus" for a in alarms)
            alarms[:] = [a for a in alarms if a["kind"] != "focus"]
        save_alarms()
        return "Focus mode ended." if had else "Focus mode wasn't running."
    minutes = FOCUS_MINUTES
    seconds = parse_duration(numberize(t))
    if seconds:
        minutes = max(1, seconds // 60)
    closed = 0
    for app in DISTRACTION_APPS:
        if close_app([app]).startswith("Closing"):
            closed += 1
    now = time.time()
    add_alarm(now + minutes * 60, "focus",
              "Focus session complete, %s. Take a %d minute break."
              % (USER_NAME, BREAK_MINUTES), "")
    add_alarm(now + (minutes + BREAK_MINUTES) * 60, "focus",
              "Break's over, %s. Ready for another round?" % USER_NAME, "")
    extra = (" I closed %d distracting apps." % closed) if closed else ""
    return "Focus mode on for %d minutes.%s" % (minutes, extra)


def gaming_command(t, words):
    if not ("gaming" in words or ("game" in words and "mode" in words)):
        return None
    if any(w in words for w in ("off", "stop", "end")):
        return "Game mode off. Hope you won."
    closed = sum(1 for a in GAMING_CLOSE_APPS
                 if close_app([a]).startswith("Closing"))
    try:
        set_brightness(100)
    except Exception:
        pass
    launched = open_target([GAMING_APP])
    return "Game mode on. I closed %d background apps. %s" % (closed, launched)


# ======================== browser, typing, keyboard ========================
BROWSER_TITLES = ("chrome", "edge", "firefox", "brave", "opera", "vivaldi")
KNOWN_SITES = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com",
    "gmail": "https://mail.google.com", "github": "https://github.com",
    "amazon": "https://www.amazon.in", "flipkart": "https://www.flipkart.com",
    "wikipedia": "https://www.wikipedia.org",
    "maps": "https://www.google.com/maps",
    "drive": "https://drive.google.com", "linkedin": "https://www.linkedin.com",
    "reddit": "https://www.reddit.com", "netflix": "https://www.netflix.com",
    "instagram": "https://www.instagram.com",
    "whatsapp": "https://web.whatsapp.com",
    "chatgpt": "https://chatgpt.com", "claude": "https://claude.ai",
}
SEARCH_SITES = {
    "youtube": "https://www.youtube.com/results?search_query=%s",
    "google": "https://www.google.com/search?q=%s",
    "amazon": "https://www.amazon.in/s?k=%s",
    "flipkart": "https://www.flipkart.com/search?q=%s",
    "wikipedia": "https://en.wikipedia.org/w/index.php?search=%s",
    "maps": "https://www.google.com/maps/search/%s",
    "google maps": "https://www.google.com/maps/search/%s",
    "github": "https://github.com/search?q=%s",
    "reddit": "https://www.reddit.com/search/?q=%s",
    "linkedin": "https://www.linkedin.com/search/results/all/?keywords=%s",
}
BROWSER_ACTIONS = [
    (("new tab", "open new tab"), ("ctrl", "t")),
    (("close tab", "close this tab"), ("ctrl", "w")),
    (("next tab",), ("ctrl", "tab")),
    (("previous tab", "last tab"), ("ctrl", "shift", "tab")),
    (("reopen tab", "reopen closed tab"), ("ctrl", "shift", "t")),
    (("go back", "back page", "previous page"), ("alt", "left")),
    (("go forward", "forward page"), ("alt", "right")),
    (("refresh", "reload", "refresh page", "reload page"), ("f5",)),
    (("zoom in",), ("ctrl", "=")),
    (("zoom out",), ("ctrl", "-")),
    (("reset zoom",), ("ctrl", "0")),
    (("full screen", "fullscreen"), ("f11",)),
    (("incognito", "private window", "new incognito window"),
     ("ctrl", "shift", "n")),
    (("bookmark this", "bookmark this page", "add bookmark"), ("ctrl", "d")),
    (("new window",), ("ctrl", "n")),
    (("browser history", "open history"), ("ctrl", "h")),
    (("stop loading",), ("esc",)),
]
KEY_PRESSES = {"enter": "enter", "tab": "tab", "escape": "esc",
               "backspace": "backspace", "delete": "delete", "space": "space",
               "up": "up", "down": "down", "left": "left", "right": "right"}
EDIT_ACTIONS = {
    "select all": ("ctrl", "a"), "copy that": ("ctrl", "c"),
    "copy this": ("ctrl", "c"), "copy it": ("ctrl", "c"),
    "paste": ("ctrl", "v"), "paste it": ("ctrl", "v"),
    "cut that": ("ctrl", "x"), "undo": ("ctrl", "z"),
    "undo that": ("ctrl", "z"), "redo": ("ctrl", "y"),
    "save this": ("ctrl", "s"), "save it": ("ctrl", "s"),
}


def browser_focused():
    title = foreground_title().lower()
    return any(b in title for b in BROWSER_TITLES)


def get_pyautogui():
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0.05
        return pyautogui
    except Exception as error:
        print("pyautogui is not installed:", error)
        return None


def set_clipboard(text):
    subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Console]::InputEncoding=[Text.Encoding]::UTF8; "
         "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
        input=text, text=True, encoding="utf-8", capture_output=True)


def get_clipboard():
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
         "Get-Clipboard -Raw"],
        capture_output=True, text=True, encoding="utf-8")
    return result.stdout or ""


def type_text(text):
    py = get_pyautogui()
    if py is None:
        return False
    set_clipboard(text)
    time.sleep(0.1)
    py.hotkey("ctrl", "v")
    return True


def site_url(name):
    name = name.strip().lower().replace(" dot ", ".").replace(" ", "")
    if name in KNOWN_SITES:
        return KNOWN_SITES[name]
    if "." in name:
        return name if name.startswith("http") else "https://" + name
    return "https://www." + name + ".com"


def handle_dictation(raw, text):
    if text in ("stop dictation", "end dictation", "finish dictation",
                "stop typing"):
        dictation["on"] = False
        say("Dictation off.")
        wait_speech()
        return
    py = get_pyautogui()
    if text in ("new line", "next line", "press enter") and py:
        py.press("enter")
        return
    if text == "new paragraph" and py:
        py.press("enter")
        py.press("enter")
        return
    if raw.strip():
        type_text(raw.strip() + " ")


def browser_command(t, words):
    m = re.match(r"^(?:go to|visit|navigate to|browse to|open (?:the )?"
                 r"(?:website|site|web page|webpage))\s+(.+)$", t)
    if m:
        webbrowser.open(site_url(m.group(1)))
        return "Opening " + m.group(1).strip().replace(" dot ", ".") + "."
    m = re.match(r"^(?:search|find|look for)\s+(.+?)\s+(?:on|in)\s+"
                 r"(youtube|google maps|google|amazon|flipkart|wikipedia|maps|"
                 r"github|reddit|linkedin)$", t)
    if m:
        query, site = m.group(1).strip(), m.group(2)
        webbrowser.open(SEARCH_SITES[site] % urllib.parse.quote_plus(query))
        return "Searching %s for %s." % (site, query)
    m = re.match(r"^type\s+(.+)$", t)
    if m:
        text = m.group(1).strip()
        if type_text(text[:1].upper() + text[1:]):
            return "Typed."
        return "I need the pyautogui package to type for you."
    if t in EDIT_ACTIONS or t in ("scroll down", "scroll up",
                                  "scroll to the top", "scroll to the bottom",
                                  "page down", "page up"):
        py = get_pyautogui()
        if py is None:
            return "I need the pyautogui package for that."
        if t in EDIT_ACTIONS:
            py.hotkey(*EDIT_ACTIONS[t])
        elif t in ("scroll down", "page down"):
            py.scroll(-700)
        elif t in ("scroll up", "page up"):
            py.scroll(700)
        elif t == "scroll to the top":
            py.press("home")
        else:
            py.press("end")
        return "Done."
    m = re.match(r"^(?:press|hit|push)\s+(enter|tab|escape|backspace|delete|"
                 r"space|up|down|left|right)$", t)
    if m:
        py = get_pyautogui()
        if py is None:
            return "I need the pyautogui package for that."
        py.press(KEY_PRESSES[m.group(1)])
        return "Done."
    action = None
    m = re.match(r"^find\s+(.+?)\s+on (?:this |the )?page$", t)
    if m:
        action = ("find", m.group(1).strip())
    else:
        for phrases, keys in BROWSER_ACTIONS:
            if t in phrases:
                action = ("keys", keys)
                break
    if action is None:
        return None
    if not browser_focused():
        return "Please click on your browser first, %s." % USER_NAME
    py = get_pyautogui()
    if py is None:
        return "I need the pyautogui package for that."
    if action[0] == "find":
        py.hotkey("ctrl", "f")
        time.sleep(0.2)
        set_clipboard(action[1])
        py.hotkey("ctrl", "v")
        py.press("enter")
        return "Searching the page for " + action[1] + "."
    py.hotkey(*action[1])
    return "Done."


# ======================== screen questions and summaries ========================
SCREEN_EXACT = {"explain this", "read this", "look at this", "what is this",
                "what does this say", "what does this mean",
                "help me with this", "what is this error",
                "what do you see", "what can you see", "tell me what you see",
                "what am i looking at", "what is happening here",
                "what s happening here", "what s this", "what is on screen"}


def screen_question(t, words):
    if t in SCREEN_EXACT:
        return t
    if ("screen" in words and "screenshot" not in words
            and len(words) <= 12
            and any(w in words for w in ("what", "look", "read", "describe",
                                         "explain", "see", "summarize",
                                         "summarise", "tell", "help", "check",
                                         "analyze", "analyse", "review",
                                         "scan"))):
        return t
    if "looking" in words and "at" in words and len(words) <= 6:
        return t
    return None


def strip_html(page):
    page = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", page)
    page = re.sub(r"(?s)<[^>]+>", " ", page)
    return " ".join(html_lib.unescape(page).split())


def read_file_text(path, limit=6000):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        text = "\n".join((p.extract_text() or "") for p in reader.pages[:12])
    elif ext == ".docx":
        import zipfile
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
        text = html_lib.unescape(re.sub(r"<[^>]+>", " ",
                                        xml.replace("</w:p>", "\n")))
    else:
        with open(path, encoding="utf-8", errors="ignore") as f:
            text = f.read(limit * 2)
    return " ".join(text.split())[:limit]


def summarize_command(t, words):
    m = re.match(r"^(?:summarize|summarise|sum up)\s+(?:the |my |this )?(.+)$",
                 t)
    if not m:
        return None
    target = m.group(1).strip()
    ask = "Summarize this clearly in a few short sentences."
    try:
        if target in ("clipboard", "what i copied", "copied text", "copied"):
            text = get_clipboard().strip()
            if not text:
                return "Your clipboard is empty."
            return ("ask", ask, text[:5000], "doc")
        if target in ("page", "web page", "webpage", "article", "website",
                      "tab", "this page", "this article"):
            if not browser_focused():
                return "Please click on your browser first, %s." % USER_NAME
            py = get_pyautogui()
            if py is None:
                return "I need the pyautogui package for that."
            py.hotkey("ctrl", "l")
            time.sleep(0.2)
            py.hotkey("ctrl", "c")
            time.sleep(0.2)
            py.press("esc")
            url = get_clipboard().strip()
            if not url.startswith("http"):
                return "I couldn't read the page address."
            text = strip_html(http_get(url, timeout=12))
            if len(text) < 200:
                return "That page didn't give me enough text to read."
            return ("ask", ask, text[:5000], "doc")
        if "screen" in target:
            return ("screen", "Summarize what is on my screen.")
        name = " ".join(w for w in target.split() if w not in (
            "file", "pdf", "document", "doc", "called", "named"))
        path = find_best(name, FILES)
        if not path:
            return "I couldn't find a file called " + name + "."
        text = read_file_text(path)
        if not text:
            return "I couldn't read any text from that file."
        return ("ask", ask, text, "doc")
    except Exception as error:
        print("Summary error:", error)
        return "I couldn't read that, %s." % USER_NAME


# ======================== briefing and system settings ========================
def briefing_lines():
    now = datetime.now()
    lines = ["Here's your briefing, %s. It's %s."
             % (USER_NAME, now.strftime("%A, %d %B"))]
    weather = weather_report("", False)
    if weather and not weather.startswith(("I can't", "I couldn't")):
        lines.append(weather)
    reminders = describe_alarms()
    if not reminders.startswith("You have no"):
        lines.append(reminders)
    todos = load_json(TODO_FILE, [])
    if todos:
        lines.append("You have %d thing%s on your list, starting with %s."
                     % (len(todos), "" if len(todos) == 1 else "s", todos[0]))
    titles = list(news_cache["titles"])
    if not titles:
        try:
            titles = fetch_headlines(
                "https://news.google.com/rss?%s" % NEWS_REGION, 4)
        except Exception:
            titles = []
    if titles:
        lines.append("In the news. " + ". ".join(titles[:3]) + ".")
    lines.append("That's everything for now. Have a great day.")
    save_setting("last_briefing", now.strftime("%Y-%m-%d"))
    return lines


def set_theme(light):
    value = "1" if light else "0"
    for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
        subprocess.run(
            ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion"
             r"\Themes\Personalize", "/v", name, "/t", "REG_DWORD",
             "/d", value, "/f"], capture_output=True)


SETTINGS_PANELS = {
    "wifi": "ms-settings:network-wifi", "bluetooth": "ms-settings:bluetooth",
    "airplane": "ms-settings:network-airplanemode",
    "display": "ms-settings:display", "sound": "ms-settings:sound",
}


def system_command(t, words):
    if "dark" in words and ("mode" in words or "theme" in words):
        set_theme(False)
        return "Dark mode on."
    if "light" in words and ("mode" in words or "theme" in words):
        set_theme(True)
        return "Light mode on."
    for name, uri in SETTINGS_PANELS.items():
        if name in words and any(w in words for w in (
                "turn", "switch", "connect", "disconnect", "settings",
                "toggle", "enable", "disable", "on", "off")):
            os.startfile(uri)
            return ("I can't flip that switch without admin rights, so I've "
                    "opened its settings for you.")
    return None


# ======================== phone control (Telegram) ========================
def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def tg_api(token, method, params=None, timeout=10):
    url = "https://api.telegram.org/bot%s/%s" % (token, method)
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return json.loads(http_get(url, timeout=timeout))


def tg_send(token, chat_id, text):
    try:
        tg_api(token, "sendMessage", {"chat_id": chat_id, "text": text[:3500]})
    except Exception as error:
        print("Telegram send failed:", error)


def screenshot_jpeg_path():
    from PIL import ImageGrab
    img = ImageGrab.grab(all_screens=True).convert("RGB")
    if img.width > 1920:
        img = img.resize((1920, int(img.height * 1920 / img.width)))
    path = os.path.join(BASE_DIR, "remote_shot.jpg")
    img.save(path, "JPEG", quality=80)
    return path


def tg_send_photo(token, chat_id, path):
    boundary = "----optimus%d" % int(time.time())
    with open(path, "rb") as f:
        data = f.read()
    body = (("--%s\r\nContent-Disposition: form-data; name=\"chat_id\""
             "\r\n\r\n%s\r\n" % (boundary, chat_id)).encode("utf-8")
            + ("--%s\r\nContent-Disposition: form-data; name=\"photo\"; "
               "filename=\"screen.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n"
               % boundary).encode("utf-8")
            + data + ("\r\n--%s--\r\n" % boundary).encode("utf-8"))
    request = urllib.request.Request(
        "https://api.telegram.org/bot%s/sendPhoto" % token, data=body,
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    urllib.request.urlopen(request, timeout=40).read()


tg_guard = {"fails": 0, "locked_until": 0.0, "last_stranger": 0.0}
TG_AUDIT_FILE = os.path.join(BASE_DIR, "telegram_audit.log")


def tg_audit(what, chat_id):
    try:
        with open(TG_AUDIT_FILE, "a", encoding="utf-8") as f:
            f.write("%s  chat %s  %s\n" % (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"), chat_id, what))
    except Exception:
        pass


def tg_handle(token, message):
    chat_id = message.get("chat", {}).get("id")
    text = (message.get("text") or "").strip()
    if chat_id is None or not text:
        return
    owner = settings.get("tg_owner")
    if owner is None:
        secret = secret_get("telegram_secret", TELEGRAM_SECRET_FILE)
        parts = text.split(None, 1)
        now = time.time()
        if now < tg_guard["locked_until"]:
            return                               # too many wrong secrets
        if (secret and len(parts) == 2 and parts[0] == "/pair"
                and parts[1].strip() == secret):
            tg_guard["fails"] = 0
            save_setting("tg_owner", chat_id)
            tg_audit("paired", chat_id)
            tg_send(token, chat_id, "Paired. Send /help to see what I can do.")
        elif parts and parts[0] == "/pair":
            tg_guard["fails"] += 1
            tg_audit("wrong pairing secret", chat_id)
            if tg_guard["fails"] >= 5:
                tg_guard["locked_until"] = now + 900
                tg_guard["fails"] = 0
        return
    if chat_id != owner:
        if time.time() - tg_guard["last_stranger"] > 600:
            tg_guard["last_stranger"] = time.time()
            tg_audit("ignored a message from an unknown chat", chat_id)
        return
    cmd, _, arg = text.partition(" ")
    cmd = cmd.lower().split("@")[0]
    if cmd != "/start":
        tg_audit(cmd, chat_id)
    if cmd in ("/help", "/start"):
        tg_send(token, chat_id, "/battery /status /screenshot /lock /say "
                "<text> /shutdown (then /confirm) /cancel /unpair")
    elif cmd == "/unpair":
        save_setting("tg_owner", None)
        tg_send(token, chat_id, "Unpaired. Pair again with /pair <secret>.")
    elif cmd == "/battery":
        tg_send(token, chat_id, battery_status())
    elif cmd == "/status":
        tg_send(token, chat_id, system_status())
    elif cmd == "/lock":
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        tg_send(token, chat_id, "Locked.")
    elif cmd == "/screenshot":
        try:
            tg_send_photo(token, chat_id, screenshot_jpeg_path())
        except Exception as error:
            print("Telegram screenshot failed:", error)
            tg_send(token, chat_id, "I couldn't send the screenshot.")
    elif cmd == "/say" and arg.strip():
        say(arg.strip()[:300])
        tg_send(token, chat_id, "Said it.")
    elif cmd == "/shutdown":
        pending_remote["until"] = time.time() + 30
        tg_send(token, chat_id, "Send /confirm within 30 seconds to shut "
                "down the laptop.")
    elif cmd == "/confirm":
        if time.time() < pending_remote["until"]:
            pending_remote["until"] = 0
            subprocess.run(["shutdown", "/s", "/t", "30"], capture_output=True)
            tg_send(token, chat_id, "Shutting down in 30 seconds. Send "
                    "/cancel to stop it.")
        else:
            tg_send(token, chat_id, "Nothing to confirm.")
    elif cmd == "/cancel":
        pending_remote["until"] = 0
        subprocess.run(["shutdown", "/a"], capture_output=True)
        tg_send(token, chat_id, "Cancelled.")


def telegram_loop():
    token = secret_get("telegram_token", TELEGRAM_TOKEN_FILE)
    if not token:
        return
    print("Telegram control is on")
    offset = 0
    while True:
        try:
            data = tg_api(token, "getUpdates",
                          {"timeout": 25, "offset": offset}, timeout=35)
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                if "message" in update:
                    tg_handle(token, update["message"])
        except Exception as error:
            print("Telegram error:", error)
            time.sleep(8)


# ======================== battery saver ========================
def battery_loop():
    warned_low = False
    while True:
        time.sleep(30)
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                continue
            low = (not battery.power_plugged
                   and battery.percent <= BATTERY_SAVER_PERCENT)
            if low and not warned_low:
                warned_low = True
                if ptt_vk():
                    state["ptt_only"] = True
                    announce_queue.put(
                        "Battery is at %d percent. To save power I'll stop "
                        "listening all the time. Hold the push to talk key "
                        "when you need me." % battery.percent)
                else:
                    announce_queue.put("Battery is at %d percent, %s. "
                                       "Consider plugging in."
                                       % (battery.percent, USER_NAME))
            elif (battery.power_plugged
                  or battery.percent > BATTERY_SAVER_PERCENT + 5):
                if warned_low:
                    warned_low = False
                    if state["ptt_only"]:
                        state["ptt_only"] = False
                        announce_queue.put("Power restored. Back to "
                                           "listening normally.")
        except Exception as error:
            print("Battery check failed:", error)


# ======================== command routing ========================

# ======================== work profiles, briefing, nudges ========================
WORK_PROFILES = {
    "study": {"theme": "Arctic", "voice_style": "sage", "mode": "study",
              "nudges": True, "break_minutes": 50},
    "coding": {"theme": "Emerald", "voice_style": "cadet", "mode": "coding",
               "nudges": True, "break_minutes": 90},
    "gaming": {"theme": "Ember", "voice_style": "nova", "mode": "gaming",
               "nudges": False, "briefing_auto": False},
    "night": {"theme": "Midnight Silver", "voice_style": "sage",
              "mode": "night", "nudges": False, "briefing_auto": False},
}
PROFILE_KEYS = ("theme", "voice_style", "mode", "nudges", "break_minutes",
                "briefing_auto")


def apply_work_profile(name):
    """Switch theme, voice, brain style and proactive skills together."""
    name = (name or "normal").lower()
    current = settings.get("profile", "normal")
    if name == "normal":
        before = settings.get("profile_before") or {}
        for key in PROFILE_KEYS:
            if key in before:
                save_setting(key, before[key])
        save_setting("profile_before", {})
    elif name in WORK_PROFILES:
        if current == "normal" or not settings.get("profile_before"):
            save_setting("profile_before", {k: settings.get(k)
                                            for k in PROFILE_KEYS
                                            if k in settings})
        for key, value in WORK_PROFILES[name].items():
            save_setting(key, value)
    else:
        return None
    save_setting("profile", name)
    orb_state["demo_until"] = time.time() + 2.0
    return name


def profile_command(t, words):
    m = re.search(r"\b(study|studying|coding|gaming|game|night|normal)\s+"
                  r"(?:mode|profile)\b", t)
    leave = re.search(r"\b(?:leave|exit|stop|end|quit|turn off|switch off)\b",
                      t)
    if not m:
        if re.search(r"\b(?:i m going to|time to) (?:study|code|game|sleep)\b", t):
            m2 = re.search(r"(study|code|game|sleep)", t)
            m = type("M", (), {"group": lambda self, i, v=m2.group(1): {
                "study": "study", "code": "coding", "game": "gaming",
                "sleep": "night"}[v]})()
        else:
            return None
    name = {"studying": "study", "game": "gaming"}.get(m.group(1), m.group(1))
    if leave and name != "normal":
        name = "normal"
    done = apply_work_profile(name)
    if done is None:
        return None
    return {"study": "Study mode on. Calm theme, patient tutor, and a break "
                     "reminder every fifty minutes.",
            "coding": "Coding mode on. Short, precise answers, and I'll nudge "
                      "you to rest your eyes every ninety minutes.",
            "gaming": "Gaming mode on. Quick answers, and no interruptions.",
            "night": "Night mode on. Soft theme, calm voice, no interruptions.",
            "normal": "Back to normal mode."}[done]


def morning_briefing():
    now = datetime.now()
    parts = ["Here is your briefing, %s. It's %s on %s."
             % (USER_NAME, now.strftime("%I:%M %p").lstrip("0"),
                now.strftime("%A, %B %d").replace(" 0", " "))]
    try:
        w = weather_report("", False)
        for line in (w if isinstance(w, list) else [w]):
            if line and not str(line).startswith(("I can't", "I couldn't")):
                parts.append(str(line))
    except Exception as error:
        print("Briefing weather skipped:", error)
    try:
        items = [str(i) for i in load_json(TODO_FILE, [])]
        if items:
            head = ", ".join(items[:3])
            more = (" and %d more" % (len(items) - 3)) if len(items) > 3 else ""
            parts.append("You have %d thing%s on your to-do list: %s%s."
                         % (len(items), "" if len(items) == 1 else "s",
                            head, more))
        else:
            parts.append("Your to-do list is empty.")
    except Exception:
        pass
    try:
        with alarm_lock:
            has_alarms = bool(alarms)
        if has_alarms:
            parts.append(describe_alarms())
    except Exception:
        pass
    try:
        if calendar_url():
            line = calendar_summary("today")
            if not line.startswith(("I couldn't", "Your calendar isn't")):
                parts.append(line)
    except Exception:
        pass
    parts.append("That's everything. Have a great day.")
    return parts


def briefing_command(t, words):
    if any(p in t for p in ("morning briefing", "daily briefing",
                            "brief me", "give me my briefing",
                            "my briefing", "daily brief")):
        return morning_briefing()
    return None


def briefing_loop():
    time.sleep(25)              # let the greeting and the ears finish first
    while True:
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            hour = datetime.now().hour
            if (settings.get("briefing_auto", True) and 5 <= hour < 12
                    and settings.get("briefing_date") != today
                    and settings.get("profile", "normal")
                    not in ("gaming", "night")):
                save_setting("briefing_date", today)
                announce_queue.put(" ".join(morning_briefing()))
        except Exception as error:
            print("Briefing skipped:", error)
        time.sleep(300)


def idle_seconds():
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    return ((ctypes.windll.kernel32.GetTickCount() - info.dwTime)
            & 0xFFFFFFFF) / 1000.0


def nudge_loop():
    """A gentle break reminder after a long stretch at the laptop."""
    streak = 0.0
    while True:
        time.sleep(30)
        try:
            idle = idle_seconds()
            if idle < 180:
                streak += 30
            elif idle > 300:
                streak = 0.0
            limit = float(settings.get("break_minutes", 90)) * 60
            if (streak >= limit and settings.get("nudges", True)
                    and settings.get("profile", "normal") not in
                    ("gaming", "night")
                    and not state["muted"] and not player.busy()):
                app = ""
                try:
                    app = (usage.state.get("app") or "") if usage else ""
                except Exception:
                    pass
                app = app.replace(".exe", "").replace(".EXE", "")
                hours = streak / 3600.0
                span = ("%d minutes" % round(streak / 60) if hours < 1.5
                        else "%.1f hours" % hours)
                where = (" in %s" % app) if app and app.lower() not in (
                    "explorer", "searchhost") else ""
                announce_queue.put(
                    "%s, you've been working for %s%s. Stretch, drink some "
                    "water and rest your eyes for a few minutes."
                    % (USER_NAME, span, where))
                streak = 0.0
        except Exception:
            pass



def persona_command(t, words):
    m = re.search(r"\b(?:be|go|switch to|talk|speak)\s+(?:more\s+)?"
                  r"(terse|brief|playful|formal|normal|serious|friendly|"
                  r"sarcastic|polite)\b", t)
    if not m:
        return None
    name = {"brief": "terse", "polite": "formal"}.get(m.group(1), m.group(1))
    save_setting("mode", name)
    return {"terse": "Understood. Short and sweet.",
            "playful": "Alright, let's have some fun!",
            "formal": "Very good. I shall be formal.",
            "normal": "Back to my normal self.",
            "serious": "Serious it is.",
            "friendly": "Friendly mode on.",
            "sarcastic": "Oh, you want sarcasm? Brace yourself."}[name]



def memory_cli(args):
    """--memory            list what Optimus remembers about you
       --memory delete N   forget item N
       --memory add TEXT   remember something"""
    load_settings()
    facts = load_facts()
    if args and args[0] == "delete" and len(args) > 1 and args[1].isdigit():
        i = int(args[1]) - 1
        if 0 <= i < len(facts):
            gone = facts.pop(i)
            _atomic_save(FACTS_FILE, facts)
            print("Forgot:", gone["f"])
        else:
            print("There is no item", args[1])
        return
    if args and args[0] == "add" and len(args) > 1:
        facts.append({"f": " ".join(args[1:]), "t": time.time()})
        _atomic_save(FACTS_FILE, facts)
        print("Remembered.")
        return
    print("")
    print("Optimus remembers %d thing(s) about you:" % len(facts))
    for n, x in enumerate(facts, 1):
        print("%3d. %s   (%s)" % (n, x["f"], datetime.fromtimestamp(
            x["t"]).strftime("%d %b %Y")))
    print("")
    print("Forget one:  python optimus.py --memory delete 3")
    print('Add one:     python optimus.py --memory add "my exam is on 5 January"')


from datetime import timedelta, timezone

# ======================== plugins, tools, memory index, calendar, email ========================
PLUGIN_DIR = os.path.join(BASE_DIR, "plugins")
plugins = []          # loaded plugin modules
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"


def load_plugins():
    """Every plugins/*.py with a handle(text, words) function becomes a skill."""
    plugins.clear()
    if not os.path.isdir(PLUGIN_DIR):
        return
    import importlib.util
    for name in sorted(os.listdir(PLUGIN_DIR)):
        if not name.endswith(".py") or name.startswith("_"):
            continue
        path = os.path.join(PLUGIN_DIR, name)
        try:
            spec = importlib.util.spec_from_file_location("optimus_plugin_" + name[:-3], path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if not callable(getattr(mod, "handle", None)) and not getattr(mod, "TOOLS", None):
                print("Plugin %s has no handle() or TOOLS, skipped." % name)
                continue
            plugins.append(mod)
            print("Plugin loaded:", getattr(mod, "NAME", name[:-3]))
        except Exception as error:
            print("Plugin %s failed to load: %s" % (name, error))


def plugin_command(t, words):
    for mod in plugins:
        fn = getattr(mod, "handle", None)
        if not callable(fn):
            continue
        try:
            reply = fn(t, words)
        except Exception as error:
            print("Plugin %s error: %s" % (getattr(mod, "NAME", "?"), error))
            continue
        if reply:
            return reply
    return None


# ---------- tools the online brain may call (read-only or low risk) ----------
def tool_get_time(args):
    return datetime.now().strftime("%A, %d %B %Y, %I:%M %p")


def tool_get_weather(args):
    out = weather_report((args.get("city") or "").strip(), bool(args.get("tomorrow")))
    return " ".join(out) if isinstance(out, list) else str(out)


def tool_read_todo(args):
    items = [str(i) for i in load_json(TODO_FILE, [])]
    return "; ".join(items) if items else "The to-do list is empty."


def tool_add_todo(args):
    item = str(args.get("item", "")).strip()[:200]
    if not item:
        return "No item given."
    items = load_json(TODO_FILE, [])
    items.append(item)
    save_json(TODO_FILE, items)
    return "Added. %d item(s) on the list." % len(items)


def tool_set_timer(args):
    minutes = float(args.get("minutes", 0))
    if not 0 < minutes <= 24 * 60:
        return "Minutes must be between 0 and 1440."
    label = str(args.get("label", "")).strip()[:60]
    add_alarm(time.time() + minutes * 60, "timer",
              "%s, your %s timer is up." % (USER_NAME, label or "%g minute" % minutes), label)
    return "Timer set for %g minutes." % minutes


def tool_remember(args):
    fact = str(args.get("fact", "")).strip()[:300]
    if not fact:
        return "Nothing to remember."
    with mem_lock:
        facts = load_facts()
        facts.append({"f": fact, "t": time.time()})
        _atomic_save(FACTS_FILE, facts)
    return "Remembered."


def tool_calendar(args):
    return calendar_summary(str(args.get("day", "today")))


def tool_email(args):
    return email_summary()


CORE_TOOLS = [
    {"name": "get_time", "description": "Current local date and time.",
     "input_schema": {"type": "object", "properties": {}}, "run": tool_get_time},
    {"name": "get_weather", "description": "Weather report for the user's city or a named city.",
     "input_schema": {"type": "object", "properties": {
         "city": {"type": "string"}, "tomorrow": {"type": "boolean"}}}, "run": tool_get_weather},
    {"name": "read_todo", "description": "Read the user's to-do list.",
     "input_schema": {"type": "object", "properties": {}}, "run": tool_read_todo},
    {"name": "add_todo", "description": "Add one item to the user's to-do list.",
     "input_schema": {"type": "object", "properties": {"item": {"type": "string"}},
                      "required": ["item"]}, "run": tool_add_todo},
    {"name": "set_timer", "description": "Start a countdown timer that speaks when it ends.",
     "input_schema": {"type": "object", "properties": {
         "minutes": {"type": "number"}, "label": {"type": "string"}},
         "required": ["minutes"]}, "run": tool_set_timer},
    {"name": "remember", "description": "Save a lasting fact the user told you (their plans, preferences, deadlines).",
     "input_schema": {"type": "object", "properties": {"fact": {"type": "string"}},
                      "required": ["fact"]}, "run": tool_remember},
    {"name": "calendar", "description": "The user's calendar events for 'today', 'tomorrow' or 'week'. Read-only.",
     "input_schema": {"type": "object", "properties": {"day": {"type": "string"}}},
     "run": tool_calendar},
    {"name": "unread_email", "description": "Count and list the newest unread emails. Read-only.",
     "input_schema": {"type": "object", "properties": {}}, "run": tool_email},
]


def all_tools():
    tools = list(CORE_TOOLS)
    for mod in plugins:
        for tool in getattr(mod, "TOOLS", None) or []:
            if tool.get("name") and callable(tool.get("run")):
                tools.append(tool)
    return tools


def run_tool(name, args):
    for tool in all_tools():
        if tool["name"] == name:
            try:
                return str(tool["run"](args or {}))[:1500]
            except Exception as error:
                return "That tool failed: %s" % error
    return "Unknown tool."


def stream_with_tools(payload, search=False, rounds=3):
    """Like stream_anthropic, but Claude may call the tools above."""
    tools = all_tools()
    payload = dict(payload)
    payload["tools"] = [{"name": t["name"], "description": t["description"],
                         "input_schema": t["input_schema"]} for t in tools]
    if search:
        payload["tools"].append({"type": "web_search_20250305",
                                 "name": "web_search", "max_uses": 2})
    messages = list(payload["messages"])
    for _ in range(rounds):
        payload["messages"] = messages
        request = urllib.request.Request(
            ANTHROPIC_URL, data=json.dumps(payload).encode("utf-8"),
            headers={"x-api-key": key_text(), "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        blocks, current, stop = [], None, None
        with urllib.request.urlopen(request, timeout=60) as response:
            for raw in response:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                try:
                    data = json.loads(line[5:].strip())
                except ValueError:
                    continue
                kind = data.get("type")
                if kind == "content_block_start":
                    cb = data.get("content_block", {})
                    current = {"type": cb.get("type"), "id": cb.get("id"),
                               "name": cb.get("name"), "json": "", "text": ""}
                elif kind == "content_block_delta" and current is not None:
                    d = data.get("delta", {})
                    if d.get("type") == "text_delta":
                        current["text"] += d.get("text", "")
                        yield d.get("text", "")
                    elif d.get("type") == "input_json_delta":
                        current["json"] += d.get("partial_json", "")
                elif kind == "content_block_stop" and current is not None:
                    blocks.append(current)
                    current = None
                elif kind == "message_delta":
                    stop = data.get("delta", {}).get("stop_reason") or stop
                elif kind == "error":
                    raise RuntimeError(str(data.get("error")))
        calls = [b for b in blocks if b["type"] == "tool_use"]
        if stop != "tool_use" or not calls:
            return
        content = []
        for b in blocks:
            if b["type"] == "text" and b["text"]:
                content.append({"type": "text", "text": b["text"]})
            elif b["type"] == "tool_use":
                try:
                    args = json.loads(b["json"] or "{}")
                except ValueError:
                    args = {}
                content.append({"type": "tool_use", "id": b["id"],
                                "name": b["name"], "input": args})
        results = [{"type": "tool_result", "tool_use_id": c["id"],
                    "content": run_tool(c["name"], c.get("input"))}
                   for c in content if c["type"] == "tool_use"]
        messages = messages + [{"role": "assistant", "content": content},
                               {"role": "user", "content": results}]
        yield " "


# ---------- memory index (SQLite FTS5 over facts and old chats) ----------
mem_index = {"db": None, "sig": None}


def _fts_query(question):
    words = sorted(_keywords(question))[:12]
    return " OR ".join('"%s"' % w for w in words)


def memory_rank(question, limit=8):
    """Best-matching facts and chat turns by BM25. Returns [] if unavailable."""
    q = _fts_query(question)
    if not q:
        return []
    try:
        import sqlite3
        facts, turns = load_facts(), load_turns()
        sig = (len(facts), facts[-1]["t"] if facts else 0,
               len(turns), turns[-1]["t"] if turns else 0)
        if mem_index["sig"] != sig:
            db = sqlite3.connect(":memory:", check_same_thread=False)
            db.execute("CREATE VIRTUAL TABLE m USING fts5(body, kind UNINDEXED, ref UNINDEXED)")
            db.executemany("INSERT INTO m VALUES (?,?,?)",
                           [(x["f"], "fact", i) for i, x in enumerate(facts)])
            db.executemany("INSERT INTO m VALUES (?,?,?)",
                           [(x["u"] + " " + x["a"], "turn", i) for i, x in enumerate(turns)])
            mem_index["db"], mem_index["sig"] = db, sig
        rows = mem_index["db"].execute(
            "SELECT kind, ref FROM m WHERE m MATCH ? ORDER BY bm25(m) LIMIT ?",
            (q, limit)).fetchall()
        return [(k, int(r)) for k, r in rows]
    except Exception as error:
        print("Memory index skipped:", error)
        return []


def brain_once(system, prompt, max_tokens=200):
    """A short non-streamed answer from whichever brain is available."""
    collected = []
    messages = [{"role": "user", "content": prompt}]
    if online_ready():
        payload = {"model": settings.get("online_model") or ONLINE_MODEL,
                   "max_tokens": max_tokens, "stream": True,
                   "system": system, "messages": messages}
        for piece in stream_anthropic(payload, False):
            collected.append(piece)
    else:
        for piece in local_chunks(system, messages):
            collected.append(piece)
    return "".join(collected).strip()


def summarise_old_turns():
    """Condense chats older than 3 days into one memory line per day."""
    done = set(settings.get("summarised_days") or [])
    cutoff = datetime.now().date() - timedelta(days=3)
    days = {}
    for x in load_turns():
        d = datetime.fromtimestamp(x["t"]).date()
        if d <= cutoff and d.isoformat() not in done:
            days.setdefault(d, []).append(x)
    for d, items in sorted(days.items())[:2]:      # a couple of days per round
        if len(items) < 4:
            done.add(d.isoformat())
            continue
        text = "\n".join("User: %s\nYou: %s" % (x["u"][:150], x["a"][:100])
                         for x in items[-14:])
        summary = brain_once(
            "You write short memory notes about a user's day from a chat log.",
            "Write at most two short sentences that capture what the user "
            "worked on, asked about, planned or decided. No greeting.\n\n" + text)
        if summary:
            with mem_lock:
                facts = load_facts()
                facts.append({"f": "On %s: %s" % (d.strftime("%d %b"), summary[:300]),
                              "t": items[0]["t"], "s": 1})
                _atomic_save(FACTS_FILE, facts)
            done.add(d.isoformat())
    save_setting("summarised_days", sorted(done)[-400:])


def summary_loop():
    time.sleep(90)
    while True:
        try:
            if settings.get("summaries", True):
                summarise_old_turns()
        except Exception as error:
            print("Chat summary skipped:", error)
        time.sleep(6 * 3600)


# ---------- calendar (read-only, from a private iCal link) ----------
def calendar_url():
    return secret_get("calendar_ics") or settings.get("calendar_ics") or ""


def _ics_unfold(text):
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out


def _ics_when(value, params):
    """An iCal date or date-time as (local datetime, all_day)."""
    value = value.strip()
    if "VALUE=DATE" in params or len(value) == 8:
        return datetime.strptime(value[:8], "%Y%m%d"), True
    if value.endswith("Z"):
        dt = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        return dt.astimezone().replace(tzinfo=None), False
    dt = datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    m = re.search(r"TZID=([^;:]+)", params)
    if m:
        try:
            from zoneinfo import ZoneInfo
            return dt.replace(tzinfo=ZoneInfo(m.group(1))).astimezone().replace(tzinfo=None), False
        except Exception:
            pass
    return dt, False


def parse_ics(text, start, end):
    """Events between start and end (naive local datetimes), sorted."""
    events, cur = [], None
    for line in _ics_unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT" and cur is not None:
            try:
                if "DTSTART" in cur:
                    dt, allday = _ics_when(cur["DTSTART"][1], cur["DTSTART"][0])
                    title = (cur.get("SUMMARY", ("", "Event"))[1]
                             .replace("\\,", ",").replace("\\;", ";"))
                    rule = cur.get("RRULE", ("", ""))[1]
                    for when in _ics_occurrences(dt, rule, start, end):
                        events.append((when, allday, title))
            except Exception:
                pass
            cur = None
        elif cur is not None and ":" in line:
            key, _, value = line.partition(":")
            name, _, params = key.partition(";")
            cur[name.upper()] = (params, value)
    events.sort(key=lambda e: e[0])
    return events


def _ics_occurrences(dt, rule, start, end):
    if not rule:
        return [dt] if start <= dt < end else []
    parts = dict(p.split("=", 1) for p in rule.split(";") if "=" in p)
    freq = parts.get("FREQ")
    until = None
    if parts.get("UNTIL"):
        try:
            until = _ics_when(parts["UNTIL"], "")[0]
        except Exception:
            until = None
    days = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
    byday = [days[d[-2:]] for d in parts.get("BYDAY", "").split(",") if d[-2:] in days]
    out, day = [], start.replace(hour=0, minute=0, second=0, microsecond=0)
    while day < end:
        when = day.replace(hour=dt.hour, minute=dt.minute)
        ok = (when >= dt and (until is None or when <= until))
        if ok and freq == "DAILY":
            out.append(when)
        elif ok and freq == "WEEKLY" and (day.weekday() in byday or (not byday and day.weekday() == dt.weekday())):
            out.append(when)
        day += timedelta(days=1)
    return out


def calendar_events(day_word):
    url = calendar_url()
    if not url:
        return None
    now = datetime.now()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    word = (day_word or "today").lower()
    if "tomorrow" in word:
        start, end = today + timedelta(days=1), today + timedelta(days=2)
    elif "week" in word:
        start, end = now, today + timedelta(days=7)
    else:
        start, end = today, today + timedelta(days=1)
    return parse_ics(http_get(url, timeout=15), start, end), word


def calendar_summary(day_word="today"):
    try:
        got = calendar_events(day_word)
    except Exception as error:
        print("Calendar error:", error)
        return "I couldn't reach your calendar."
    if got is None:
        return ("Your calendar isn't connected. In Google Calendar copy the "
                "secret address in iCal format and put it in settings.json "
                "as calendar_ics.")
    events, word = got
    label = "tomorrow" if "tomorrow" in word else "this week" if "week" in word else "today"
    if not events:
        return "You have nothing on your calendar %s." % label
    bits = []
    for when, allday, title in events[:6]:
        stamp = "" if allday else " at " + when.strftime("%I:%M %p").lstrip("0")
        day = when.strftime("%A ") if "week" in word else ""
        bits.append("%s%s%s" % (day, title, stamp))
    more = (" and %d more" % (len(events) - 6)) if len(events) > 6 else ""
    return "You have %d event%s %s: %s%s." % (
        len(events), "" if len(events) == 1 else "s", label, "; ".join(bits), more)


# ---------- email (read-only IMAP) ----------
def email_summary():
    host = settings.get("email_imap")
    user = settings.get("email_user")
    password = secret_get("email_password")
    if not (host and user and password):
        return ("Email isn't connected. Run python optimus.py "
                "--setup-email once.")
    import imaplib
    from email.header import decode_header, make_header
    from email.parser import BytesHeaderParser
    try:
        box = imaplib.IMAP4_SSL(host, timeout=20)
        box.login(user, password)
        box.select("INBOX", readonly=True)          # never marks anything read
        _, data = box.search(None, "UNSEEN")
        ids = data[0].split()
        lines = []
        for num in ids[-3:][::-1]:
            _, msg = box.fetch(num, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
            head = BytesHeaderParser().parsebytes(msg[0][1])
            sender = str(make_header(decode_header(head.get("From", ""))))
            sender = re.sub(r"<.*?>", "", sender).strip().strip('"') or "someone"
            subject = str(make_header(decode_header(head.get("Subject", "")))) or "no subject"
            lines.append("%s about %s" % (sender[:40], subject[:70]))
        box.logout()
    except Exception as error:
        print("Email error:", error)
        return "I couldn't reach your email."
    if not ids:
        return "You have no unread emails."
    return "You have %d unread email%s. Newest: %s." % (
        len(ids), "" if len(ids) == 1 else "s", "; ".join(lines))


def setup_email():
    import getpass
    try:
        import keyring
    except Exception:
        print("Please run:  pip install keyring   and then try again.")
        return
    load_settings()
    print("Read-only email setup. For Gmail create an App Password first.")
    host = input("IMAP server (for Gmail: imap.gmail.com): ").strip()
    user = input("Email address: ").strip()
    password = getpass.getpass("App password (hidden): ").strip()
    if host and user and password:
        save_setting("email_imap", host)
        save_setting("email_user", user)
        keyring.set_password(SECRET_SERVICE, "email_password", password)
        print("Saved. Say: any new email.")


def agenda_command(t, words):
    if any(p in t for p in ("my calendar", "my schedule", "my agenda",
                            "my meetings", "next meeting", "my events",
                            "what s on today", "what is on today")):
        return calendar_summary("tomorrow" if "tomorrow" in words
                                else "week" if "week" in words else "today")
    if any(p in t for p in ("any new email", "any new emails", "check my email",
                            "check my emails", "unread email", "my inbox",
                            "new mail")):
        return email_summary()
    return None


def quick_reply(t, words):
    n = USER_NAME
    tokens = t.split()
    if len(tokens) <= 4 and (tokens[:2] == ["thank", "you"]
                             or tokens[0] in ("thanks", "thankyou", "cheers")):
        return "My pleasure, %s." % n
    if len(tokens) <= 6 and ("who are you" in t or "your name" in t):
        return ("I am Optimus, your personal assistant, running right here "
                "on your laptop.")
    if len(tokens) <= 6 and "how are you" in t:
        return "All systems running smoothly, %s. Thank you for asking." % n
    return None


def do_command(text):
    """Returns a reply (text, list or action tuple), or None to ask the AI."""
    global THRESHOLD
    t = normalize_text(text)
    words = [w for w in t.split() if w not in FILLERS]
    if not words:
        return None
    verb, rest = words[0], words[1:]
    short = len(words) <= 7
    if ("what can you do" in t or "your abilities" in t
            or "your features" in t):
        return ("I can open and close apps, folders and files, set timers "
                "and reminders, check the weather and news, search the web, "
                "see your screen, take and find screenshots, type and browse "
                "for you, control music, volume and brightness, keep notes "
                "and a to-do list, and chat about almost anything.")
    reply = quick_reply(t, words)
    if reply:
        return reply
    if "recalibrate" in words or "calibrate" in words:
        say("Recalibrating. Please stay quiet for a moment.")
        wait_speech()
        THRESHOLD = MIC_THRESHOLD or calibrate()
        return "Done. Microphone sensitivity updated."
    if "refresh" in words and any(w in words for w in ("files", "index")):
        threading.Thread(target=refresh_index, daemon=True).start()
        return "Refreshing my file index."
    if any(p in t for p in ("mic check", "microphone check", "test my mic",
                            "test the mic", "test my microphone",
                            "check my microphone", "check my mic")):
        return mic_check()
    if any(p in t for p in ("check my brain", "is ollama running",
                            "restart my brain", "wake your brain",
                            "check ollama")):
        return brain_status()
    for handler in (orb_command, vocab_command, profile_command,
                    persona_command, briefing_command, agenda_command,
                    plugin_command):
        reply = handler(t, words)
        if reply:
            return reply
    if any(p in t for p in ("learn my voice", "train my voice",
                            "remember my voice", "enroll my voice",
                            "voice training")):
        return ("enroll",)
    for handler in (voice_lock_command, voice_style_command):
        reply = handler(t, words)
        if reply:
            return reply
    if "code red" in t:
        return ("codered",)
    if "dictation" in words or t in ("dictate", "start dictating"):
        if any(w in words for w in ("stop", "end", "finish", "off")):
            dictation["on"] = False
            return "Dictation off."
        dictation["on"] = True
        return ("Dictation on. Click where you want the text, then just "
                "speak. Say stop dictation when you're done.")
    reply = power_command(t, words)
    if reply:
        return reply
    for handler in (hud_command, mode_command, focus_command, gaming_command):
        reply = handler(t, words)
        if reply:
            return reply
    for handler in (memory_command, notes_command, todo_command):
        reply = handler(t)
        if reply:
            return reply
    if ((t.startswith("good morning") and len(words) <= 3)
            or any(p in t for p in ("morning briefing", "brief me",
                                    "daily briefing", "my briefing",
                                    "what s my day", "what is my day"))):
        say(ack())
        return briefing_lines()
    reply = alarms_command(t)
    if reply is not None:
        return reply
    if verb in ("minimize", "minimise") and len(rest) <= 4:
        return minimize_command(rest)
    if verb in ("force", "kill") and len(rest) <= 5:
        target = rest[1:] if rest and rest[0] in CLOSE_VERBS else rest
        return close_window_command(target, force=True)
    question = screen_question(t, words)
    if question:
        return ("screen", question)
    reply = screenshot_command(t, words)
    if reply is not None:
        return reply
    if len(words) <= 15:
        reply = browser_command(t, words)
        if reply is not None:
            return reply
    reply = media_command(t, words)
    if reply is not None:
        return reply
    if verb in OPEN_VERBS and len(rest) <= 5:
        return open_target(rest)
    if verb in CLOSE_VERBS and len(rest) <= 4:
        return close_window_command(rest)
    m = re.match(CITY_RE, t) or re.match(r"^i live in\s+(.+)$", t)
    if m:
        city = m.group(1).strip()
        _loc_cache.clear()
        save_setting("city", city)
        return "Got it, %s. I'll use %s for the weather." % (
            USER_NAME, city.title())
    reply = summarize_command(t, words)
    if reply is not None:
        return reply
    query = research_query(t)
    if query:
        if any(w in GOOGLE_HINTS for w in query.split()):
            webbrowser.open("https://www.google.com/search?q="
                            + urllib.parse.quote_plus(query))
            return "Here are the search results for " + query + "."
        return ("research", query, t.startswith("browse"))
    if short and any(w in words for w in WEATHER_TRIGGERS):
        say(ack())
        return weather_command(t, words)
    if short and any(w in words for w in ("news", "headlines")):
        say(ack())
        return news_report(words)
    reply = system_command(t, words)
    if reply is not None:
        return reply
    if short and "battery" in words:
        return battery_status()
    if short and "status" in words:
        return system_status()
    if short and "lock" in words and any(
            w in words for w in ("computer", "laptop", "screen", "pc")):
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        return "Locking the screen."
    if "time" in words and len(words) <= 5:
        return "It is " + datetime.now().strftime("%I:%M %p").lstrip("0")
    if "date" in words and len(words) <= 6:
        return "Today is " + datetime.now().strftime("%A, %d %B %Y")
    return None


def ends_with_phrase(command, phrases, max_words=8):
    if len(command.split()) > max_words:
        return False
    for p in phrases:
        if (command == p or command.startswith(p + " ")
                or command.endswith(" " + p)):
            return True
    return False


def is_end(command):
    return command in END_EXACT or ends_with_phrase(command, END_PHRASES)


# ======================== the AI brain ========================
def build_system_prompt(question=""):
    now = datetime.now()
    parts = [PERSONA, "Right now it is %s." % now.strftime(
        "%A, %d %B %Y, %I:%M %p")]
    mode_text = MODES.get(settings.get("mode", "normal"), "")
    if mode_text:
        parts.append(mode_text)
    if current_style() == "friendly":
        parts.append("Keep your tone warm, cheerful and encouraging, like a "
                     "close friend who is happy to see the user.")
    if quiz["topic"]:
        parts.append("You are quizzing the user on %s. Ask ONE short "
                     "question at a time. After their answer, say whether it "
                     "is right, explain briefly, then ask the next question. "
                     "Keep going until they say stop." % quiz["topic"])
    memory = memory_text()
    if memory:
        parts.append("Things the user asked you to remember: " + memory + ".")
    try:
        long_term = memory_context(question)
        if long_term:
            parts.append(long_term)
    except Exception as error:
        print("Long-term memory skipped:", error)
    if my_city():
        parts.append("The user lives near %s." % my_city())
    if news_cache["titles"]:
        parts.append("Recent headlines, mention them only if relevant or "
                     "asked: " + " | ".join(news_cache["titles"]) + ".")
    return " ".join(parts)


SECRET_SERVICE = "Optimus"


def secret_get(name, path=None):
    """A secret from Windows Credential Manager, else from its old text file."""
    try:
        import keyring
        value = keyring.get_password(SECRET_SERVICE, name)
        if value:
            return value.strip()
    except Exception:
        pass
    if path:
        try:
            with open(path, encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            pass
    return ""


def store_secrets():
    """--store-secrets: move the key and Telegram files into Credential Manager."""
    try:
        import keyring
    except Exception:
        print("Please run:  pip install keyring   and then try again.")
        return
    moved = 0
    for name, path in (("api_key", KEY_FILE), ("telegram_token", TELEGRAM_TOKEN_FILE),
                       ("telegram_secret", TELEGRAM_SECRET_FILE)):
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            value = f.read().strip()
        if not value:
            continue
        keyring.set_password(SECRET_SERVICE, name, value)
        if keyring.get_password(SECRET_SERVICE, name) == value:
            try:
                os.replace(path, path + ".moved")     # kept as a backup
            except Exception:
                pass
            moved += 1
            print("Stored %s in Windows Credential Manager." % name)
        else:
            print("Could not verify %s, so its file was left alone." % name)
    print("Done. %d secret(s) moved. The old files were renamed to *.moved; "
          "delete them once Optimus works." % moved)


def key_text():
    return secret_get("api_key", KEY_FILE)


def online_ready():
    return bool(key_text()) and time.time() > online_state["fail_until"]


def warm_up():
    try:
        ensure_ollama()
        body = json.dumps({"model": OLLAMA_MODEL,
                           "keep_alive": BRAIN_KEEP_ALIVE}).encode("utf-8")
        request = urllib.request.Request(
            "http://localhost:11434/api/generate", data=body,
            headers={"Content-Type": "application/json"})
        urllib.request.urlopen(request, timeout=120).read()
    except Exception as error:
        print("Brain warm-up skipped:", error)


def split_stream(chunks, collected):
    """Turn a stream of text pieces into whole sentences."""
    buffer = ""
    first = True
    for piece in chunks:
        collected.append(piece)
        buffer += piece
        while True:
            match = re.search(r"(.+?[.!?])\s+", buffer, re.S)
            if first and not match:
                # nothing finished yet: start talking at the first comma
                early = re.match(r"(\s*(?:\S+\s+){5,}?\S+?[,;:])\s+", buffer)
                if early:
                    first = False
                    yield early.group(1).strip()
                    buffer = buffer[early.end():]
                    continue
            if not match:
                break
            first = False
            yield match.group(1).strip()
            buffer = buffer[match.end():]
    if buffer.strip():
        yield buffer.strip()


def local_chunks(system, messages):
    body = json.dumps({
        "model": OLLAMA_MODEL,
        "messages": [{"role": "system", "content": system}] + messages,
        "stream": True,
        "keep_alive": BRAIN_KEEP_ALIVE,
        "options": {"num_predict": 200, "num_ctx": 4096,
                    "temperature": 0.8},
    }).encode("utf-8")
    request = urllib.request.Request(
        "http://localhost:11434/api/chat", data=body,
        headers={"Content-Type": "application/json"})
    with open_ollama(request, 90) as response:
        for line in response:
            if line.strip():
                yield json.loads(line).get("message", {}).get("content", "")


def stream_anthropic(payload, search=False):
    if search:
        payload["tools"] = [{"type": "web_search_20250305",
                             "name": "web_search", "max_uses": 2}]

    def post(body):
        request = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(body).encode("utf-8"),
            headers={"x-api-key": key_text(),
                     "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        return urllib.request.urlopen(request, timeout=60)

    try:
        response = post(payload)
    except urllib.error.HTTPError as error:
        if search and error.code == 400:
            payload.pop("tools", None)
            response = post(payload)
        else:
            raise
    with response:
        for raw in response:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            try:
                data = json.loads(line[5:].strip())
            except ValueError:
                continue
            kind = data.get("type")
            if kind == "content_block_delta":
                delta = data.get("delta", {})
                if delta.get("type") == "text_delta":
                    yield delta.get("text", "")
            elif kind == "error":
                raise RuntimeError(str(data.get("error")))


def online_chunks(system, messages, search):
    payload = {"model": settings.get("online_model") or ONLINE_MODEL,
               "max_tokens": 320, "stream": True,
               "system": system, "messages": messages}
    if settings.get("tools", True):
        return online_with_tools(payload, search)
    return stream_anthropic(payload, search)


def online_with_tools(payload, search):
    """Claude with tools; if that fails before any text, plain Claude."""
    started = False
    try:
        for piece in stream_with_tools(payload, search):
            started = True
            yield piece
    except Exception as error:
        if started:
            raise
        print("Tool calling unavailable, using plain Claude:", error)
        for piece in stream_anthropic(payload, search):
            yield piece


HARD_CUES = ("explain", "why ", "how does", "how do", "how to", "write",
             "code", "debug", "compare", "difference", "essay", "summar",
             "translate", "calculate", "plan", "analy", "solve", "derive",
             "algorithm", "step by step", "pros and cons", "research",
             "recommend", "review", "design", "prove", "equation")


def brain_prefers_local(question, context):
    """Auto routing: short, simple chat can be answered by the local model."""
    route = settings.get("brain_route", "auto")
    if route == "online":
        return False
    if route == "local":
        return True
    if context or len(question.split()) > 14:
        return False
    q = question.lower()
    return not any(c in q for c in HARD_CUES)


def ask_brain(question, context="", note=None):
    """Yields the answer one sentence at a time."""
    global history
    history.append({"role": "user", "content": question})
    history = history[-12:]
    while history and history[0]["role"] != "user":
        history.pop(0)
    system = build_system_prompt(question)
    if context:
        system += " " + (note or RESEARCH_NOTE) + " Text: " + context
    collected = []
    started = False
    local_first = brain_prefers_local(question, context)
    try:
        if online_ready() and not local_first:
            try:
                for sentence in split_stream(
                        online_chunks(system, history, ONLINE_WEB_SEARCH),
                        collected):
                    started = True
                    yield sentence
                return
            except Exception as error:
                print("Online brain failed:", error)
                online_state["fail_until"] = time.time() + 300
                if started:
                    return
                collected.clear()
                if not online_state["warned"]:
                    online_state["warned"] = True
                    yield ("My online brain isn't reachable, so I'll use my "
                           "offline one.")
        try:
            for sentence in split_stream(local_chunks(system, history),
                                         collected):
                started = True
                yield sentence
        except Exception as error:
            # the local brain is down: let Claude answer instead, if we can
            if started or not (online_ready() and local_first):
                raise
            print("Local brain failed, trying the online one:", error)
            collected.clear()
            for sentence in split_stream(
                    online_chunks(system, history, ONLINE_WEB_SEARCH),
                    collected):
                yield sentence
    finally:
        # Runs on success, failure AND when the user interrupts mid-answer,
        # so the conversation memory keeps whatever was actually said.
        said = "".join(collected).strip()
        if said:
            history.append({"role": "assistant", "content": said})
            try:
                log_turn(mem_state.get("last_user") or question, said)
            except Exception as error:
                print("Chat not saved:", error)
        elif history and history[-1]["role"] == "user":
            history.pop()


def answer_research(query, browse=False):
    say(ack())
    if browse:
        webbrowser.open("https://www.google.com/search?q="
                        + urllib.parse.quote_plus(query))
    context = ""
    if online_ready():
        question = ("Search the web if you need to, then tell me about: %s. "
                    "Keep it to a few short sentences." % query)
    else:
        context = gather_sources(query)
        if not context:
            say("I couldn't reach the internet, so this is from memory.")
        question = ("Tell me about: %s. Keep it to a few short sentences."
                    % query)
    show_subtitle("...")
    say_stream(ask_brain(question, context))


def answer_ask(question, context, kind="doc"):
    """Answer a question about text we already have (clipboard, page, file)."""
    if kind != "none":
        say(ack())
    show_subtitle("...")
    note = DOC_NOTE if kind == "doc" else None
    say_stream(ask_brain(question, context, note))


# ---------- seeing the screen ----------
SCREEN_PRIVACY_GUARD = True   # never look at passwords, banking, cards, IDs

PRIVATE_TITLE_RE = re.compile(
    r"\b(password|passcode|keepass\w*|bitwarden|1password|lastpass|dashlane|"
    r"enpass|nordpass|sign[ -]?in|log[ -]?in|otp|verification code|"
    r"net ?banking|internet banking|bank|paypal|paytm|phonepe|gpay|"
    r"google pay|upi|credit card|debit card|checkout|payment|wallet|"
    r"incognito|inprivate|private browsing|aadhaar|digilocker|income tax|"
    r"private key)\b", re.I)
PRIVATE_TEXT_RES = [
    re.compile(r"\b(enter|confirm|new|current|old|your|forgot)\s+"
               r"(your\s+)?(password|passcode|pin)\b", re.I),
    re.compile(r"\b(password|passwd|pwd)\s*[:=]", re.I),
    re.compile(r"\b(cvv|cvc|otp|one[- ]time (password|passcode|code)|"
               r"verification code|security code)\b", re.I),
    re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),                  # Aadhaar style
    re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),                    # PAN
    re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),                  # API keys
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def looks_sensitive(title, process, text):
    """True if the window or the text on screen looks private."""
    if PRIVATE_TITLE_RE.search("%s %s" % (title or "", process or "")):
        return True
    text = text or ""
    if any(p.search(text) for p in PRIVATE_TEXT_RES):
        return True
    for m in re.finditer(r"(?:\d[ -]?){13,19}", text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and luhn_ok(digits):    # a card number
            return True
    return False


def foreground_monitor_box():
    """(left, top, right, bottom) of the monitor you're working on."""
    try:
        import ctypes.wintypes as wt
        front = front_window()
        if not front:
            return None
        u = user32_api()

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT),
                        ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]

        u.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
        u.MonitorFromWindow.restype = wt.HANDLE
        u.GetMonitorInfoW.argtypes = [wt.HANDLE, ctypes.POINTER(MONITORINFO)]
        hmon = u.MonitorFromWindow(front[0], 2)      # nearest monitor
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if not hmon or not u.GetMonitorInfoW(hmon, ctypes.byref(info)):
            return None
        r = info.rcMonitor
        return (r.left, r.top, r.right, r.bottom)
    except Exception as error:
        print("Couldn't find the active monitor:", error)
        return None


def capture_screen():
    """The monitor you're working on, retried if it comes out blank.

    Returns (image, blank). blank=True means every attempt was a black or
    single-colour frame (a locked screen or protected video)."""
    from PIL import ImageGrab, ImageStat
    box = foreground_monitor_box()
    img, blank = None, True
    for attempt in range(3):
        try:
            img = ImageGrab.grab(bbox=box, all_screens=True) if box \
                else ImageGrab.grab(all_screens=True)
        except Exception as error:
            print("Screen grab failed:", error)
            img = ImageGrab.grab(all_screens=True)
        img = img.convert("RGB")
        if ImageStat.Stat(img.convert("L")).stddev[0] > 1.5:
            blank = False
            break
        time.sleep(0.4)
    return img, blank


def screen_image_b64(img, max_side=1600):
    import base64
    import io
    from PIL import Image
    scale = min(1.0, max_side / float(max(img.size)))
    if scale < 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)),
                         Image.LANCZOS)
    buffer = io.BytesIO()
    img.save(buffer, "JPEG", quality=80)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def ocr_image(img):
    """The text on the screen, or None if the reader isn't available."""
    try:
        if _ocr["engine"] is None:
            try:
                from rapidocr_onnxruntime import RapidOCR
                _ocr["engine"] = RapidOCR()
            except Exception:
                _ocr["engine"] = False
        if not _ocr["engine"]:
            return None
        result, _ = _ocr["engine"](np.array(img))
        return " ".join(r[1] for r in (result or []))
    except Exception as error:
        print("Screen text reading failed:", error)
        return None


def vision_local_chunks(system, question, image_b64):
    body = json.dumps({
        "model": VISION_MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": question,
                      "images": [image_b64]}],
        "stream": True, "keep_alive": "10m",
        "options": {"num_predict": 220, "num_ctx": 4096,
                    "temperature": 0.6},
    }).encode("utf-8")
    request = urllib.request.Request(
        "http://localhost:11434/api/chat", data=body,
        headers={"Content-Type": "application/json"})
    with open_ollama(request, 120) as response:
        for line in response:
            if line.strip():
                yield json.loads(line).get("message", {}).get("content", "")


def vision_online_chunks(system, question, image_b64):
    payload = {
        "model": settings.get("online_model") or ONLINE_MODEL,
        "max_tokens": 400, "stream": True,
        "system": system,
        "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64",
                                         "media_type": "image/jpeg",
                                         "data": image_b64}},
            {"type": "text", "text": question}]}],
    }
    return stream_anthropic(payload, False)


def answer_screen(question):
    try:
        img, blank = capture_screen()
    except Exception as error:
        print("Screen capture failed:", error)
        say("I couldn't capture the screen, %s." % USER_NAME)
        return
    say(ack())
    show_subtitle("...")
    set_orb("thinking")
    if blank:
        say("Your screen is coming through completely black, %s. That "
            "usually means a locked screen or a protected video." % USER_NAME)
        return
    front = front_window()
    title, proc = (front[3], front[2]) if front else ("", "")
    text = run_with_timeout(ocr_image, (img,), 12)
    if text is _TIMEOUT:
        text = None
    if SCREEN_PRIVACY_GUARD and looks_sensitive(title, proc, text):
        print("Screen skipped: looks private (%s)" % title)
        say("That looks private, %s, so I'm not going to look at it. Ask me "
            "again once it's off the screen." % USER_NAME)
        return
    image = screen_image_b64(img)
    system = (build_system_prompt() + " The user has shared a screenshot of "
              "their screen. It is attached to this message and it is NOT "
              "empty, so never say the screen is empty or that you can't "
              "see it; say what you can make out, even if it is partial. "
              "Describe or explain what matters for their request in a few "
              "short spoken sentences. Read out important text only if "
              "asked, and never read out passwords, card numbers or codes.")
    ask = question
    if text:
        ask += ("\n\nText detected on the screen (may contain small "
                "mistakes):\n" + text[:2500])
    collected = []
    sources = []
    if online_ready():
        sources.append(("online", lambda: vision_online_chunks(
            system, ask, image)))
    sources.append(("local", lambda: vision_local_chunks(
        system, ask, image)))
    for name, make in sources:
        spoke = False
        try:
            stream = split_stream(make(), collected)
            for sentence in stream:
                if interrupted():
                    stream.close()
                    break
                spoke = True
                say(clean(sentence))
            break
        except urllib.error.HTTPError as error:
            print("Vision (%s) failed: %s" % (name, error))
            if name == "local":
                say("My vision model isn't ready. Please run ollama pull "
                    + VISION_MODEL)
        except Exception as error:
            print("Vision (%s) failed: %s" % (name, error))
            if name == "local":
                say("I couldn't look at the screen right now.")
        if spoke:
            break
    answer = "".join(collected).strip()
    if answer:
        history.append({"role": "user",
                        "content": "[I showed you my screen] " + question})
        history.append({"role": "assistant", "content": answer})


# ======================== tray icon ========================
def make_tray_image(muted=False):
    """The little icon next to the clock: your logo inside a glowing ring."""
    from PIL import Image, ImageDraw, ImageEnhance
    big = 256
    ring = (110, 110, 110, 255) if muted else (139, 111, 208, 255)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((4, 4, big - 5, big - 5),
                                fill=(8, 20, 32, 255), outline=ring, width=14)
    try:
        logo = prepare_logo(current_logo_path())
        logo = logo.resize((190, 190), Image.LANCZOS)
        if muted:
            rgb = ImageEnhance.Brightness(logo.convert("RGB")).enhance(0.5)
            rgb.putalpha(logo.getchannel("A"))
            logo = rgb
        img.alpha_composite(logo, ((big - 190) // 2, (big - 190) // 2))
    except Exception as error:
        print("Tray icon logo unavailable, using a plain dot:", error)
        ImageDraw.Draw(img).ellipse((88, 88, 168, 168), fill=ring)
    return img.resize((64, 64), Image.LANCZOS)


def start_tray():
    try:
        import pystray
        from PIL import Image, ImageDraw

        tray_ref["on"] = make_tray_image(False)
        tray_ref["off"] = make_tray_image(True)

        def toggle_mute(icon, item):
            state["muted"] = not state["muted"]
            icon.icon = tray_ref["off"] if state["muted"] else tray_ref["on"]
            icon.title = "Optimus (muted)" if state["muted"] else "Optimus"

        def open_control_panel(icon, item):
            orb_cmds.put(("panel",))

        def open_dashboard(icon, item):
            orb_cmds.put(("hud", "open", None))

        def toggle_lock(icon, item):
            save_setting("voice_lock", not lock_enabled())

        def stop_talking(icon, item):
            stop_speaking()

        def abort_shutdown(icon, item):
            subprocess.run(["shutdown", "/a"], capture_output=True)

        def quit_app(icon, item):
            try:
                icon.stop()
            finally:
                quit_all()

        menu = pystray.Menu(
            pystray.MenuItem("Open dashboard", open_dashboard,
                             default=True),
            pystray.MenuItem("Open control panel", open_control_panel),
            pystray.MenuItem("Mute Optimus", toggle_mute,
                             checked=lambda item: state["muted"]),
            pystray.MenuItem("Voice lock", toggle_lock,
                             checked=lambda item: lock_enabled()),
            pystray.MenuItem("Stop speaking", stop_talking),
            pystray.MenuItem("Abort shutdown", abort_shutdown),
            pystray.MenuItem("Quit Optimus", quit_app))
        tray_ref["icon"] = pystray.Icon("Optimus", tray_ref["on"], "Optimus",
                                        menu)
        tray_ref["icon"].run_detached()
    except Exception as error:
        print("Tray icon unavailable:", error)


# ======================== laptop vitals + usage tracking (v13) ========================
# Live CPU / GPU / memory / temperature / network readings for the dashboard,
# and a quiet tracker that records screen time, locked time and app usage.
USAGE_FILE = os.path.join(BASE_DIR, "usage_log.json")
IDLE_AFTER = 300            # seconds without input before "active" becomes "idle"
SLEEP_GAP = 40              # a gap bigger than this between ticks = asleep/off


def hidden_run(cmd, timeout=6):
    """Run a console tool without flashing a window; returns its text."""
    try:
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000
        out = subprocess.run(cmd, capture_output=True, text=True,
                             timeout=timeout, **kwargs)
        return out.stdout or ""
    except Exception:
        return ""


def _num(text):
    try:
        return float(str(text).strip().replace("[N/A]", "").replace(
            "N/A", "") or "nan")
    except Exception:
        return None


def _finite(x):
    return x is not None and x == x


def parse_nvidia(text):
    """Parse nvidia-smi csv: name,temp,util,mem_used,mem_total,power,clock."""
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 5 and parts[0]:
            vals = [_num(p) for p in parts[1:]]
            vals += [None] * (6 - len(vals))
            return {"name": parts[0], "temp": vals[0], "util": vals[1],
                    "mem_used": vals[2], "mem_total": vals[3],
                    "power": vals[4], "clock": vals[5]}
    return None


def parse_typeperf(text):
    """Values from one typeperf sample: [(column name, number), ...]."""
    import csv
    rows = [r for r in csv.reader((text or "").splitlines()) if len(r) > 1]
    if len(rows) < 2:
        return []
    names, values = rows[0], rows[1]
    out = []
    for name, val in zip(names[1:], values[1:]):
        number = _num(val)
        if _finite(number):
            out.append((name, number))
    return out


def parse_wifi(text):
    ssid, signal = "", 0
    for line in (text or "").splitlines():
        s = line.strip()
        if s.lower().startswith("ssid") and "bssid" not in s.lower():
            ssid = s.split(":", 1)[-1].strip()
        elif s.lower().startswith("signal"):
            try:
                signal = int(s.split(":", 1)[-1].strip().rstrip("%"))
            except Exception:
                pass
    return ssid, signal


def nice_cpu_name(name):
    name = re.sub(r"\((?:R|TM|tm|r)\)", "", name or "")
    name = re.sub(r"\s+CPU\b", "", name)
    name = re.sub(r"\s+@.*$", "", name)
    return re.sub(r"\s+", " ", name).strip()


def read_cpu_name():
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        value = winreg.QueryValueEx(key, "ProcessorNameString")[0]
        return nice_cpu_name(value)
    except Exception:
        pass
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    return nice_cpu_name(line.split(":", 1)[1])
    except Exception:
        pass
    return nice_cpu_name(platform.processor()) or "Processor"


def read_gpu_names():
    text = hidden_run(["powershell", "-NoProfile", "-Command",
                       "Get-CimInstance Win32_VideoController | "
                       "Select-Object -ExpandProperty Name"], 10)
    names = [n.strip() for n in text.splitlines() if n.strip()
             and "basic" not in n.lower()]
    return names


def nvidia_exe():
    found = shutil.which("nvidia-smi")
    if found:
        return found
    for path in (r"C:\Windows\System32\nvidia-smi.exe",
                 r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"):
        if os.path.exists(path):
            return path
    return None


TEMP_PS = {
    "lhm": ("Get-CimInstance -Namespace root/LibreHardwareMonitor "
            "-ClassName Sensor -ErrorAction SilentlyContinue | Where-Object "
            "{$_.SensorType -eq 'Temperature' -and $_.Name -match "
            "'CPU|Core|Package'} | Select-Object -ExpandProperty Value"),
    "ohm": ("Get-CimInstance -Namespace root/OpenHardwareMonitor "
            "-ClassName Sensor -ErrorAction SilentlyContinue | Where-Object "
            "{$_.SensorType -eq 'Temperature' -and $_.Name -match "
            "'CPU|Core|Package'} | Select-Object -ExpandProperty Value"),
    "acpi": ("Get-CimInstance -Namespace root/wmi -ClassName "
             "MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue | "
             "Select-Object -ExpandProperty CurrentTemperature"),
}


def sane_temp(value):
    return value if _finite(value) and 15 <= value <= 115 else None


def read_cpu_temp(order):
    """Try each way of reading the CPU temperature; returns (celsius, how)."""
    for how in order:
        value = None
        if how == "zone":
            samples = parse_typeperf(hidden_run(
                ["typeperf", r"\Thermal Zone Information(*)\Temperature",
                 "-sc", "1"], 6))
            temps = [sane_temp(v - 273.15 if v > 200 else v)
                     for _, v in samples]
            temps = [t for t in temps if t is not None]
            value = max(temps) if temps else None
        else:
            text = hidden_run(["powershell", "-NoProfile", "-Command",
                               TEMP_PS[how]], 8)
            nums = [_num(x) for x in text.split()]
            if how == "acpi":
                nums = [n / 10.0 - 273.15 for n in nums if _finite(n)]
            temps = [sane_temp(n) for n in nums if _finite(n)]
            temps = [t for t in temps if t is not None]
            value = max(temps) if temps else None
        if value is not None:
            return value, how
    return None, None


def read_gpu_util_generic():
    samples = parse_typeperf(hidden_run(
        ["typeperf", r"\GPU Engine(*)\Utilization Percentage", "-sc", "1"],
        8))
    total = sum(v for n, v in samples if "engtype_3D" in n)
    return min(100.0, total) if samples else None


class Vitals:
    """Background readings of this laptop, kept as short histories."""
    SPAN = 300

    def __init__(self):
        keys = ("cpu", "ram", "gpu", "gtemp", "ctemp", "down", "up",
                "vram", "dread", "dwrite")
        self.h = {k: collections.deque(maxlen=self.SPAN) for k in keys}
        self.cores = []
        self.now = {}
        self.procs = []
        self.drives = []
        self.net = {"ssid": "", "signal": 0, "ip": ""}
        self.gpu = {"name": "", "util": None, "temp": None, "mem_used": None,
                    "mem_total": None, "power": None, "clock": None}
        self.temp_how = None
        self.temp_retry = 0.0
        self.static = {"cpu": read_cpu_name(),
                       "cores": psutil.cpu_count(logical=False) or 1,
                       "threads": psutil.cpu_count(logical=True) or 1,
                       "ram": psutil.virtual_memory().total,
                       "host": platform.node(), "os": self._os_name(),
                       "gpus": [], "gpu_name": ""}
        self.active_until = 0.0
        self.started = False
        self.lock = threading.Lock()
        self._net_last = None
        self._disk_last = None
        self._pobj = {}
        psutil.cpu_percent(percpu=True)

    @staticmethod
    def _os_name():
        try:
            build = sys.getwindowsversion().build
            return "Windows 11" if build >= 22000 else "Windows 10"
        except Exception:
            return platform.system() + " " + platform.release()

    def touch(self):
        """The dashboard calls this so the heavier readings keep running."""
        self.active_until = time.time() + 15

    def hot(self):
        return time.time() < self.active_until

    def start(self):
        if self.started:
            return
        self.started = True
        threading.Thread(target=self._fast_loop, daemon=True).start()
        threading.Thread(target=self._slow_loop, daemon=True).start()

    def push(self, key, value):
        self.h[key].append(value)

    def _fast_loop(self):
        while True:
            try:
                self.sample_fast()
            except Exception as error:
                print("Vitals read problem:", error)
            time.sleep(1.0)

    def sample_fast(self):
        now = time.time()
        cores = psutil.cpu_percent(percpu=True)
        total = sum(cores) / len(cores) if cores else 0.0
        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()
        try:
            freq = psutil.cpu_freq()
            mhz = freq.current if freq else 0
        except Exception:
            mhz = 0
        net = psutil.net_io_counters()
        down = up = 0.0
        if self._net_last:
            dt = max(0.2, now - self._net_last[0])
            down = max(0.0, (net.bytes_recv - self._net_last[1]) / dt)
            up = max(0.0, (net.bytes_sent - self._net_last[2]) / dt)
        self._net_last = (now, net.bytes_recv, net.bytes_sent)
        dread = dwrite = 0.0
        try:
            io = psutil.disk_io_counters()
            if io and self._disk_last:
                dt = max(0.2, now - self._disk_last[0])
                dread = max(0.0, (io.read_bytes - self._disk_last[1]) / dt)
                dwrite = max(0.0, (io.write_bytes - self._disk_last[2]) / dt)
            if io:
                self._disk_last = (now, io.read_bytes, io.write_bytes)
        except Exception:
            pass
        try:
            battery = psutil.sensors_battery()
        except Exception:
            battery = None
        with self.lock:
            self.cores = cores
            self.now.update({
                "cpu": total, "mhz": mhz, "ram": vm.percent,
                "ram_used": vm.used, "ram_total": vm.total,
                "swap": swap.percent, "swap_used": swap.used,
                "swap_total": swap.total,
                "down": down, "up": up, "dread": dread, "dwrite": dwrite,
                "battery": battery.percent if battery else None,
                "plugged": battery.power_plugged if battery else None,
                "secsleft": (battery.secsleft if battery
                             and battery.secsleft and battery.secsleft > 0
                             else None),
                "boot": psutil.boot_time()})
            self.push("cpu", total)
            self.push("ram", vm.percent)
            self.push("down", down)
            self.push("up", up)
            self.push("dread", dread)
            self.push("dwrite", dwrite)
            gpu_util = self.gpu.get("util")
            self.push("gpu", gpu_util if _finite(gpu_util) else 0.0)
            gt = self.gpu.get("temp")
            self.push("gtemp", gt if _finite(gt) else 0.0)
            ct = self.now.get("ctemp")
            self.push("ctemp", ct if _finite(ct) else 0.0)
            mu, mt = self.gpu.get("mem_used"), self.gpu.get("mem_total")
            self.push("vram", (100.0 * mu / mt) if _finite(mu) and _finite(
                mt) and mt else 0.0)
        if self.hot() and int(now) % 4 == 0:
            self.sample_processes()
        if not self.drives or (self.hot() and int(now) % 20 == 0):
            self.sample_drives()

    def sample_processes(self):
        rows = []
        for proc in psutil.process_iter(["pid", "name", "memory_info"]):
            try:
                info = proc.info
                pid = info["pid"]
                handle = self._pobj.get(pid)
                if handle is None:
                    handle = self._pobj[pid] = proc
                    handle.cpu_percent(None)
                    continue
                cpu = handle.cpu_percent(None) / max(
                    1, self.static["threads"])
                mem = info["memory_info"].rss if info["memory_info"] else 0
                rows.append((info["name"] or "?", cpu, mem))
            except Exception:
                continue
        alive = {p.pid for p in psutil.process_iter()} if len(
            self._pobj) > 600 else None
        if alive is not None:
            self._pobj = {k: v for k, v in self._pobj.items() if k in alive}
        merged = {}
        for name, cpu, mem in rows:
            entry = merged.setdefault(name, [0.0, 0])
            entry[0] += cpu
            entry[1] += mem
        with self.lock:
            self.procs = sorted(((n, v[0], v[1]) for n, v in merged.items()),
                                key=lambda r: r[1] * 4 + r[2] / 1e8,
                                reverse=True)[:8]

    def sample_drives(self):
        drives = []
        for part in psutil.disk_partitions(all=False):
            if "cdrom" in part.opts or not part.fstype:
                continue
            try:
                use = psutil.disk_usage(part.mountpoint)
            except Exception:
                continue
            drives.append({"name": part.mountpoint.rstrip("\\/") or "/",
                           "total": use.total, "used": use.used,
                           "pct": use.percent})
        with self.lock:
            self.drives = drives[:6]

    # ---- slower readings, only while the dashboard is open ----
    def _slow_loop(self):
        names_done = False
        last_wifi = 0.0
        last_temp = 0.0
        while True:
            try:
                if not names_done:
                    names_done = True
                    self.static["gpus"] = read_gpu_names()
                    self.static["gpu_name"] = (self.static["gpus"][-1]
                                               if self.static["gpus"] else "")
                if self.hot():
                    self.sample_gpu()
                    t = time.time()
                    if t - last_temp > 6:
                        last_temp = t
                        self.sample_temp()
                    if t - last_wifi > 30:
                        last_wifi = t
                        self.sample_wifi()
            except Exception as error:
                print("Slow vitals problem:", error)
            time.sleep(2.5)

    def sample_gpu(self):
        exe = nvidia_exe()
        info = None
        if exe:
            info = parse_nvidia(hidden_run(
                [exe, "--query-gpu=name,temperature.gpu,utilization.gpu,"
                 "memory.used,memory.total,power.draw,clocks.sm",
                 "--format=csv,noheader,nounits"], 5))
        if info:
            with self.lock:
                self.gpu = info
                self.static["gpu_name"] = info["name"]
            return
        util = read_gpu_util_generic()
        with self.lock:
            self.gpu = {"name": self.static["gpu_name"], "util": util,
                        "temp": None, "mem_used": None, "mem_total": None,
                        "power": None, "clock": None}

    def sample_temp(self):
        if time.time() < self.temp_retry:
            return
        order = ([self.temp_how] if self.temp_how
                 else ["zone", "lhm", "acpi", "ohm"])
        value, how = read_cpu_temp(order)
        if value is None and self.temp_how:
            self.temp_how = None
            value, how = read_cpu_temp(["zone", "lhm", "acpi", "ohm"])
        with self.lock:
            self.now["ctemp"] = value
            if how:
                self.temp_how = how
        if value is None:
            self.temp_retry = time.time() + 90   # no sensor: don't keep asking

    def sample_wifi(self):
        ssid, signal = parse_wifi(hidden_run(
            ["netsh", "wlan", "show", "interfaces"], 5))
        ip = ""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            s.close()
        except Exception:
            pass
        with self.lock:
            self.net = {"ssid": ssid, "signal": signal, "ip": ip}


# ---------------- screen time, locked time, app usage ----------------
APP_NAMES = {
    "chrome.exe": "Chrome", "msedge.exe": "Edge", "firefox.exe": "Firefox",
    "code.exe": "VS Code", "pythonw.exe": "Python", "python.exe": "Python",
    "explorer.exe": "File Explorer", "whatsapp.exe": "WhatsApp",
    "whatsapp.root.exe": "WhatsApp", "spotify.exe": "Spotify",
    "steam.exe": "Steam", "steamwebhelper.exe": "Steam",
    "vlc.exe": "VLC", "winword.exe": "Word", "excel.exe": "Excel",
    "powerpnt.exe": "PowerPoint", "notepad.exe": "Notepad",
    "cmd.exe": "Terminal", "windowsterminal.exe": "Terminal",
    "powershell.exe": "Terminal", "discord.exe": "Discord",
    "telegram.exe": "Telegram", "teams.exe": "Teams", "zoom.exe": "Zoom",
    "matlab.exe": "MATLAB", "ltspice.exe": "LTspice",
    "xvii.exe": "LTspice", "claude.exe": "Claude", "canva.exe": "Canva",
    "acrobat.exe": "Acrobat", "kmplayer64x.exe": "KMPlayer",
    "applicationframehost.exe": "Windows apps",
    "systemsettings.exe": "Settings", "taskmgr.exe": "Task Manager",
    "arduino ide.exe": "Arduino IDE", "obs64.exe": "OBS",
    "epicgameslauncher.exe": "Epic Games", "qbittorrent.exe": "qBittorrent",
    "gta4.exe": "GTA IV", "teamviewer.exe": "TeamViewer"}
SKIP_APPS = {"lockapp.exe", "logonui.exe", "searchhost.exe",
             "searchapp.exe", "startmenuexperiencehost.exe",
             "shellexperiencehost.exe", "textinputhost.exe"}


def friendly_app(exe_name):
    key = (exe_name or "").lower()
    if key in APP_NAMES:
        return APP_NAMES[key]
    base = re.sub(r"\.exe$", "", exe_name or "", flags=re.I)
    return base[:1].upper() + base[1:] if base else "Other"


class WinProvider:
    """Asks Windows: is the PC locked, how long since the last input, and
    which program has the front window."""

    def __init__(self):
        self.user32 = ctypes.windll.user32
        self.kernel32 = ctypes.windll.kernel32
        self.user32.OpenInputDesktop.restype = ctypes.c_void_p
        self.user32.CloseDesktop.argtypes = [ctypes.c_void_p]
        self.kernel32.GetTickCount.restype = ctypes.c_uint
        self.names = {}

    def locked(self):
        handle = self.user32.OpenInputDesktop(0, False, 0x0100)
        if not handle:
            return True
        self.user32.CloseDesktop(handle)
        return False

    def idle(self):
        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(info)
        if not self.user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        return ((self.kernel32.GetTickCount() - info.dwTime)
                & 0xFFFFFFFF) / 1000.0

    def app(self):
        hwnd = self.user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = ctypes.c_ulong()
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return None
        name = self.names.get(pid.value)
        if name is None:
            try:
                name = psutil.Process(pid.value).name()
            except Exception:
                name = ""
            if len(self.names) > 400:
                self.names.clear()
            self.names[pid.value] = name
        return name or None


class UsageTracker:
    """Counts active, idle, locked and asleep seconds per day, plus which
    app was in front, and remembers it in usage_log.json."""

    def __init__(self, path=None, provider=None):
        self.path = path or USAGE_FILE
        self.provider = provider
        self.lock = threading.RLock()
        self.days = {}
        self.dirty = False
        self.last = None            # (time, locked)
        self.last_save = 0.0
        self.on_unlock = None
        self.pending = False
        self.state = {"locked": False, "idle": 0.0, "app": None}
        self.load()

    def load(self):
        data = load_json(self.path, {})
        self.days = data.get("days", {}) if isinstance(data, dict) else {}

    def save(self, force=False):
        now = time.time()
        if not (self.dirty and (force or now - self.last_save > 20)):
            return
        with self.lock:
            cut = (datetime.now() - timedelta(days=95)).strftime("%Y-%m-%d")
            self.days = {k: v for k, v in self.days.items() if k >= cut}
            _atomic_save(self.path, {"days": self.days})
        self.dirty = False
        self.last_save = now

    def day(self, key):
        d = self.days.get(key)
        if d is None:
            d = self.days[key] = {
                "active": 0.0, "idle": 0.0, "locked": 0.0, "off": 0.0,
                "unlocks": 0, "apps": {}, "hours": [0.0] * 24, "events": [],
                "first": None, "last": None}
        return d

    def event(self, name, when, count=False, extra=None):
        key = datetime.fromtimestamp(when).strftime("%Y-%m-%d")
        d = self.day(key)
        d["events"].append([int(when), name] + (
            [int(extra)] if extra is not None else []))
        del d["events"][:-120]
        if count or name in ("unlock", "start"):
            d["unlocks"] += 1
        self.dirty = True

    def add_span(self, field, start, end):
        """Add [start, end) seconds to a field, split at midnight."""
        while start < end:
            then = datetime.fromtimestamp(start)
            midnight = datetime(then.year, then.month, then.day) + timedelta(
                days=1)
            stop = min(end, midnight.timestamp())
            d = self.day(then.strftime("%Y-%m-%d"))
            d[field] += stop - start
            start = stop
        self.dirty = True

    def tick(self, now=None):
        now = time.time() if now is None else now
        p = self.provider
        locked = bool(p.locked())
        idle = float(p.idle()) if not locked else 0.0
        app = None if locked else p.app()
        self.state = {"locked": locked, "idle": idle, "app": app}
        with self.lock:
            if self.last is None:
                self.last = (now, locked)
                self.event("start", now)
                d = self.day(datetime.fromtimestamp(now).strftime("%Y-%m-%d"))
                d["first"] = d["first"] or int(now)
                return
            then, was_locked = self.last
            dt = now - then
            if dt > SLEEP_GAP:
                # the laptop was asleep or off for this long
                self.add_span("off", then, now)
                self.event("resume", now, count=not locked, extra=then)
                self.pending = True
                dt = 0
            elif dt > 0:
                if was_locked:
                    self.add_span("locked", then, now)
                elif idle >= IDLE_AFTER:
                    self.add_span("idle", then, now)
                else:
                    self.add_span("active", then, now)
                    key = datetime.fromtimestamp(now).strftime("%Y-%m-%d")
                    d = self.day(key)
                    if app and app.lower() not in SKIP_APPS:
                        nice = friendly_app(app)
                        d["apps"][nice] = d["apps"].get(nice, 0.0) + dt
                    d["hours"][datetime.fromtimestamp(now).hour] += dt
            if locked != was_locked:
                self.event("lock" if locked else "unlock", now)
                if not locked:
                    self.pending = True
            key = datetime.fromtimestamp(now).strftime("%Y-%m-%d")
            d = self.day(key)
            d["first"] = d["first"] or int(now)
            d["last"] = int(now)
            self.last = (now, locked)
        fire = self.pending and not locked
        if fire:
            self.pending = False
        self.save(force=fire)
        if fire and self.on_unlock:
            try:
                self.on_unlock()
            except Exception as error:
                print("Unlock hook problem:", error)

    def run(self):
        while True:
            try:
                self.tick()
            except Exception as error:
                print("Usage tracker problem:", error)
            time.sleep(2.0)

    # ---- summaries for the dashboard ----
    def today_key(self, offset=0):
        return (datetime.now() - timedelta(days=offset)).strftime("%Y-%m-%d")

    def summary(self, offset=0):
        with self.lock:
            return self._summary(offset)

    def _summary(self, offset=0):
        d = self.days.get(self.today_key(offset)) or self.day(
            self.today_key(offset))
        unlocked = d["active"] + d["idle"]
        return {"active": d["active"], "idle": d["idle"],
                "locked": d["locked"], "off": d["off"],
                "unlocked": unlocked, "unlocks": d["unlocks"],
                "first": d["first"], "last": d["last"],
                "events": list(d["events"]), "hours": list(d["hours"])}

    def week(self):
        with self.lock:
            return self._week()

    def _week(self):
        rows = []
        for back in range(6, -1, -1):
            day = datetime.now() - timedelta(days=back)
            d = self.days.get(day.strftime("%Y-%m-%d"))
            rows.append((day.strftime("%a"),
                         d["active"] if d else 0.0,
                         d["idle"] if d else 0.0,
                         d["locked"] if d else 0.0))
        return rows

    def top_apps(self, days=1, limit=6):
        with self.lock:
            return self._top_apps(days, limit)

    def _top_apps(self, days=1, limit=6):
        total = {}
        for back in range(days):
            d = self.days.get(self.today_key(back))
            if not d:
                continue
            for name, secs in d["apps"].items():
                total[name] = total.get(name, 0.0) + secs
        ranked = sorted(total.items(), key=lambda kv: kv[1], reverse=True)
        top = ranked[:limit]
        rest = sum(v for _, v in ranked[limit:])
        if rest > 0:
            top.append(("Other", rest))
        return top


vitals = None
usage = None


def start_vitals(on_unlock=None):
    """Start the vitals readers and the screen-time tracker."""
    global vitals, usage
    try:
        vitals = Vitals()
        vitals.start()
    except Exception as error:
        log_problem("the vitals reader")
        print("Vitals unavailable:", error)
    try:
        usage = UsageTracker(provider=WinProvider())
        usage.on_unlock = on_unlock
        threading.Thread(target=usage.run, daemon=True).start()
    except Exception as error:
        log_problem("the screen-time tracker")
        print("Screen-time tracker unavailable:", error)


# ======================== full-screen dashboard (v15) ========================
# The Command Deck: one full-screen page with every laptop reading in a
# compact tile around a spinning core. Click any tile or ring sector to
# expand it. It opens when Optimus starts and whenever you unlock or wake
# the laptop (switch off with the SET button), or any time with Ctrl+Alt+D
# or "open dashboard". Esc closes the open panel, then the dashboard.
HUD_BG = "#03040a"
HUD_TEXT = "#eeeaf8"
HUD_DIM = "#8f8aa8"
HUD_BAD = "#ff5f73"
HUD_WARN = "#f2b84b"


def fmt_dur(sec):
    sec = int(max(0, sec))
    if sec < 60:
        return "%ds" % sec
    hours, minutes = divmod(sec // 60, 60)
    return ("%dh %02dm" % (hours, minutes)) if hours else "%dm" % minutes


def fmt_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return ("%.0f %s" if n >= 100 or unit == "B" else "%.1f %s") % (
                n, unit)
        n /= 1024.0


def fmt_clock(stamp):
    return datetime.fromtimestamp(stamp).strftime("%I:%M %p").lstrip("0")


def load_color(pct, accent):
    """Accent colour that warms to amber and red as the load climbs."""
    if pct < 65:
        return accent
    if pct < 85:
        return mix_color(accent, HUD_WARN, (pct - 65) / 20.0)
    return mix_color(HUD_WARN, HUD_BAD, min(1.0, (pct - 85) / 12.0))


def build_timeline(events, now):
    """Segments (start, end, state) for today from the saved events."""
    midnight = datetime.fromtimestamp(now).replace(
        hour=0, minute=0, second=0, microsecond=0).timestamp()
    segs, state, since = [], None, midnight
    for ev in events:
        stamp, name = ev[0], ev[1]
        if name == "resume" and len(ev) > 2:
            gap_start = max(midnight, ev[2])
            if state is not None and gap_start > since:
                segs.append((since, gap_start, state))
            segs.append((gap_start, stamp, "off"))
            state, since = "on", stamp
            continue
        if state is not None and stamp > since:
            segs.append((since, stamp, state))
        elif state is None and stamp > midnight:
            segs.append((midnight, stamp, "off"))
        state = "locked" if name == "lock" else "on"
        since = max(stamp, midnight)
    if state is not None and now > since:
        segs.append((since, now, state))
    return segs


SECTORS = [("CPU", "cpu"), ("GPU", "gpu"), ("RAM", "mem"), ("TEMP", "temp"),
           ("DISK", "disk"), ("NET", "net"), ("POWER", "power"),
           ("SCREEN", "screen"), ("APPS", "apps"), ("BRAIN", "brain")]
TITLES = {"cpu": "PROCESSOR", "gpu": "GRAPHICS", "mem": "MEMORY",
          "temp": "TEMPERATURES", "disk": "STORAGE & DISK", "net": "NETWORK",
          "power": "POWER & SYSTEM", "screen": "SCREEN TIME",
          "apps": "APP USAGE", "brain": "OPTIMUS BRAIN",
          "procs": "TOP PROCESSES"}
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
       "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg",
       "9": "abcdfg"}
EXP_RECT = (250, 104, 1420, 872)      # where an expanded panel lands


HUD_THEMES = {
    "Cyan": ("#3fd8ff", "#1d7bff"), "Emerald": ("#2ee6a6", "#0fa968"),
    "Amber": ("#ffb02e", "#ff7a1a"), "Crimson": ("#ff4d5e", "#c2182b"),
    "Steel": ("#c9d4e0", "#7f8da0"), "Lime": ("#b6ff3b", "#5fd400"),
    "Rose": ("#ff5fa2", "#c2185b"), "Violet": ("#8b6cff", "#5b3fd6")}
HUD_BGS = {"Black": "#03040a", "Pure": "#000000", "Navy": "#040812",
           "Graphite": "#0b0c0e", "Forest": "#030a07"}
HUD_FONTS = ["Bahnschrift", "Segoe UI", "Segoe UI Semibold", "Calibri",
             "Arial", "Tahoma", "Trebuchet MS", "Verdana", "Century Gothic",
             "Franklin Gothic Medium", "Candara", "Corbel", "DejaVu Sans"]
HUD_MONOS = ["Cascadia Mono", "Consolas", "Lucida Console", "Courier New",
             "DejaVu Sans Mono"]
HUD_DEFAULTS = {"hud_theme": "Cyan", "hud_bgtone": "Black", "hud_font": "",
                "hud_mono": "", "hud_scale": 1.0, "hud_panel": "brackets",
                "hud_grid": "hex", "hud_core": "optimus", "hud_rings": "full",
                "hud_clock": "digital", "hud_particles": 46,
                "hud_speed": 1.0, "hud_fps": 60, "hud_left": True,
                "hud_right": True, "hud_bottom": True}
CUSTOM_RECT = (880, 96, 1010, 880)
TITLES["custom"] = "CUSTOMISE  -  COLOURS, FONTS, STYLES"


def hud_hex(value, fallback):
    try:
        if (isinstance(value, str) and len(value) == 7 and value[0] == "#"
                and int(value[1:], 16) >= 0):
            return value.lower()
    except Exception:
        pass
    return fallback


class _Tagger:
    """Wraps the canvas so every item made through it carries the tag of
    the group being drawn (that is what lets one group be redrawn alone)."""

    def __init__(self, canvas):
        self._cv = canvas
        self.tag = ""

    def __getattr__(self, name):
        attr = getattr(self._cv, name)
        if name.startswith("create_") and self.tag:
            tag = self.tag

            def make(*args, **kw):
                kw["tags"] = (tag,)
                return attr(*args, **kw)
            return make
        return attr


FRAME = 1.0 / 60.0
# name, seconds between refreshes, intro delay. One group is refreshed per
# frame at most, so no frame ever does the whole page's work.
PAGE_GROUPS = (("top", 1.0, 0.00), ("clock", 0.25, 0.05),
               ("hero", 0.40, 0.12), ("left", 0.30, 0.24),
               ("right", 0.30, 0.36), ("bottom", 0.30, 0.48))


class HudScreen:
    """The full-screen Command Deck. The page is split into groups that
    refresh one at a time, while the moving parts (rings, particles,
    sweeps, ripples) are canvas items that are only nudged each frame,
    which is what keeps the motion at a steady 60 frames a second."""

    def __init__(self, root):
        self.root = root
        self.win = None
        self.canvas = None
        self.c = None
        self.last_close = 0.0
        self.rng = 60
        self.apps_days = 1
        self.settings_open = False
        self.focus = {}
        self.sm = {}
        self.fonts = {}
        self.errors = 0
        self.photos = []
        self.exp = None
        self.ripples = []
        self.flash = {}
        self.bits = []
        self.want_expand = None
        self.gs = {}
        self.gt = {}
        self.dirty = set()
        self.fx = {}
        self.fx_t = {}
        self.clicks, self.tips, self.donuts, self.graphs = [], [], {}, []
        self.hex_cells = []
        self.timer_set = False
        self.cfg = {}
        self.pfill = "#05070b"
        self.frame_dt = FRAME
        self.ts = 0.0
        self.peek_until = 0.0
        self.font_choices, self.mono_choices = [], []

    def busy(self):
        return self.win is not None

    # ---------------- window ----------------
    def open(self, page=None, reason=""):
        if isinstance(page, str):
            self.want_expand = page
        if self.win is not None:
            if isinstance(page, str):
                self.expand(page, (960, 540, 2, 2))
            try:
                self.win.lift()
                self.win.focus_force()
            except Exception:
                pass
            return
        w = self.root.winfo_screenwidth()
        h = self.root.winfo_screenheight()
        self.w, self.h = w, h
        self.s = min(w / 1920.0, h / 1080.0)
        self.ox = (w - 1920 * self.s) / 2.0
        self.oy = (h - 1080 * self.s) / 2.0
        self.load_cfg()
        try:                              # 1 ms timer ticks = steady frames
            ctypes.windll.winmm.timeBeginPeriod(1)
            self.timer_set = True
        except Exception:
            self.timer_set = False
        self.win = tk.Toplevel(self.root)
        self.win.configure(bg=HUD_BG)
        self.win.overrideredirect(True)
        self.win.geometry("%dx%d+0+0" % (w, h))
        try:
            self.win.attributes("-topmost", True)
            self.win.attributes("-alpha", 0.0)
        except Exception:
            pass
        self.canvas = tk.Canvas(self.win, width=w, height=h, bg=HUD_BG,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.c = _Tagger(self.canvas)
        self.mx = self.my = -1.0
        self.gs, self.gt, self.dirty = {}, {}, set()
        self.clicks, self.tips, self.donuts, self.graphs = [], [], {}, []
        self.sig, self.sig_m = (), (-1.0, -1.0)
        self.last_cursor = ""
        self.t0 = self.last_t = time.time()
        self.next_t = self.t0
        self.last_input = self.t0
        self.esc_ready = False
        self.opaque = False
        self.lifted = False
        self.errors = 0
        self.frame_n = 0
        self.exp = None
        self.ripples = []
        self.flash = {}
        self.fx_t = {}
        self.phase = [0.0, 0.0, 0.0]
        self.shown_flags = {}
        self.ts = 0.0
        self.theme_t = self.t0
        self.make_fonts()
        self.photos = []
        self.bg = self.make_background()
        if self.bg is not None:
            self.c.tag = "bg"
            self.c.create_image(0, 0, image=self.bg, anchor="nw")
            self.c.tag = ""
        self.bits = self.new_bits()
        self.snap = self.snapshot()
        self.snap_t = self.t0
        self.fx_build()
        self.canvas.bind("<Motion>", self.on_move)
        self.canvas.bind("<Button-1>", self.on_click)
        for widget in (self.win, self.canvas):
            widget.bind("<Key>", self.on_key)
        try:
            self.win.focus_force()
            self.canvas.focus_set()
        except Exception:
            pass
        if vitals is not None:
            vitals.touch()
        self.tick()

    def close(self):
        win, self.win = self.win, None
        self.canvas = None
        self.c = None
        self.photos = []
        self.bg = None
        self.gs, self.gt, self.fx = {}, {}, {}
        self.exp = None
        self.last_close = time.time()
        if self.timer_set:
            try:
                ctypes.windll.winmm.timeEndPeriod(1)
            except Exception:
                pass
            self.timer_set = False
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass

    def toggle(self):
        if self.win is None:
            self.open()
        else:
            self.close()

    # ---------------- coordinates & drawing helpers ----------------
    def px(self, x):
        return self.ox + x * self.s

    def py(self, y):
        return self.oy + y * self.s

    def lw(self, w):
        return max(1, int(round(w * self.s)))

    def L(self, x0, y0, x1, y1, color, w=1, dash=None):
        self.c.create_line(self.px(x0), self.py(y0), self.px(x1),
                           self.py(y1), fill=color, width=self.lw(w),
                           dash=dash)

    def R(self, x, y, w, h, outline, fill="", width=1, stipple=None):
        kw = {"stipple": stipple} if stipple else {}
        self.c.create_rectangle(self.px(x), self.py(y), self.px(x + w),
                                self.py(y + h), outline=outline, fill=fill,
                                width=self.lw(width), **kw)

    def arc(self, cx, cy, r, start, extent, color, width, dash=None,
            offset=0):
        kw = {}
        if dash:
            kw = {"dash": dash, "dashoffset": int(offset)}
        self.c.create_arc(self.px(cx - r), self.py(cy - r), self.px(cx + r),
                          self.py(cy + r), start=start, extent=extent,
                          style="arc", outline=color, width=self.lw(width),
                          **kw)

    def poly(self, pts, outline, fill="", width=1, stipple=None):
        flat = [self.px(v) if k % 2 == 0 else self.py(v)
                for k, v in enumerate(pts)]
        kw = {"stipple": stipple} if stipple else {}
        self.c.create_polygon(flat, outline=outline, fill=fill,
                              width=self.lw(width), **kw)

    def mk_arc(self, cx, cy, r, color, width, dash=None, start=0,
               extent=359.9, hidden=False):
        kw = {}
        if dash:
            kw["dash"] = dash
        if hidden:
            kw["state"] = "hidden"
        return self.c.create_arc(
            self.px(cx - r), self.py(cy - r), self.px(cx + r),
            self.py(cy + r), start=start, extent=extent, style="arc",
            outline=color, width=self.lw(width), **kw)

    def hex_pts(self, cx, cy, r, rot):
        out = []
        for k in range(6):
            a = math.radians(rot + 60 * k)
            out += [self.px(cx + r * math.cos(a)),
                    self.py(cy + r * math.sin(a))]
        return out

    def dim(self, k=0.22):
        return mix_color(HUD_BG, self.pa, k)

    def palette(self):
        pa, pb = self.pa, self.pb
        return [pa, pb, mix_color(pa, "#ffffff", 0.45),
                mix_color(pa, "#6e6a85", 0.5), mix_color(pb, "#000000", 0.35),
                "#6e6a85", mix_color(pa, "#000000", 0.4),
                mix_color(pb, "#6e6a85", 0.6)]

    def inside(self, x, y, w, h):
        return x <= self.mx <= x + w and y <= self.my <= y + h

    def ease(self, key, target, rate=0.18):
        old = self.sm.get(key, 0.0)
        new = old + (target - old) * rate
        self.sm[key] = new
        return new

    def shown(self, y):
        return True

    # ---------------- the moving parts (built once, nudged per frame) ----
    def fx_panel(self):
        fx, cv = self.fx, self.canvas
        cf, co = cv.itemconfigure, cv.coords
        e = self.exp
        animating = bool(e) and (e["p"] < 1.0 or e["dir"] < 0)
        if not animating:
            if self.shown_flags["x"]:
                for item in [fx["xdim"], fx["xbox"]] + fx["xbr"]:
                    cf(item, state="hidden")
                self.shown_flags["x"] = False
            return
        p = 1 - (1 - e["p"]) ** 3
        fx0, fy0, fw, fh = e["from"]
        tx, ty, tw, th = self.exp_rect(e)
        x, y = fx0 + (tx - fx0) * p, fy0 + (ty - fy0) * p
        w, h = fw + (tw - fw) * p, fh + (th - fh) * p
        px, py = self.px, self.py
        if not self.shown_flags["x"]:
            for item in [fx["xdim"], fx["xbox"]] + fx["xbr"]:
                cf(item, state="normal")
            self.shown_flags["x"] = True
        cf(fx["xdim"], stipple="gray25" if e["p"] > 0.5 else "gray12",
           state="hidden" if e["id"] == "custom" else "normal")
        co(fx["xbox"], px(x), py(y), px(x + w), py(y + h))
        kk = 24
        i = 0
        for cx_, cy_, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1),
                                 (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
            co(fx["xbr"][i], px(cx_), py(cy_), px(cx_ + dx * kk), py(cy_))
            co(fx["xbr"][i + 1], px(cx_), py(cy_), px(cx_),
               py(cy_ + dy * kk))
            i += 2

    def fx_ripples(self, now):
        fx, cv = self.fx, self.canvas
        self.ripples = [r for r in self.ripples if now - r[2] <= 0.8]
        used = 0
        for (o1, o2), (x, y, born) in zip(fx["rip"], self.ripples):
            kk = (now - born) / 0.8
            r = 6 + 120 * (1 - (1 - kk) ** 3)
            r2 = r * 0.55
            cv.coords(o1, self.px(x - r), self.py(y - r), self.px(x + r),
                      self.py(y + r))
            cv.coords(o2, self.px(x - r2), self.py(y - r2), self.px(x + r2),
                      self.py(y + r2))
            cv.itemconfigure(o1, state="normal",
                             outline=mix_color(self.pa, HUD_BG, kk))
            cv.itemconfigure(o2, state="normal", outline=mix_color(
                self.pb, HUD_BG, min(1.0, kk * 1.3)))
            used += 1
        for o1, o2 in fx["rip"][used:self.shown_flags["rip"]]:
            cv.itemconfigure(o1, state="hidden")
            cv.itemconfigure(o2, state="hidden")
        self.shown_flags["rip"] = used

    def current_tip(self):
        for name in reversed(self.active_names()):
            g = self.gs.get(name)
            if g and g["tips"]:
                return g["tips"][-1][0]
        return None

    def fx_tip(self):
        fx, cv = self.fx, self.canvas
        lines = self.current_tip() if self.mx >= 0 else None
        if not lines:
            if self.shown_flags["tip"]:
                cv.itemconfigure(fx["tipbox"], state="hidden")
                for item in fx["tiptxt"]:
                    cv.itemconfigure(item, state="hidden")
                self.shown_flags["tip"] = False
            return
        lines = lines[:8]
        width = max(len(s) for s in lines) * 6.6 + 28
        height = 14 + 20 * len(lines)
        x = min(self.mx + 18, 1900 - width)
        y = min(self.my + 18, 1070 - height)
        cv.coords(fx["tipbox"], self.px(x), self.py(y), self.px(x + width),
                  self.py(y + height))
        cv.itemconfigure(fx["tipbox"], state="normal")
        for i, item in enumerate(fx["tiptxt"]):
            if i < len(lines):
                cv.coords(item, self.px(x + 14), self.py(y + 8 + 20 * i + 10))
                cv.itemconfigure(item, text=lines[i], state="normal",
                                 fill=self.pa if i == 0 else HUD_TEXT)
            else:
                cv.itemconfigure(item, state="hidden")
        self.shown_flags["tip"] = True

    def load_cfg(self):
        """Read every look-and-feel choice from the saved settings."""
        global HUD_BG, HUD_TEXT, HUD_DIM
        g = settings.get
        name = g("hud_theme", HUD_DEFAULTS["hud_theme"])
        pa, pb = HUD_THEMES.get(name, HUD_THEMES["Cyan"])
        if name == "Custom":
            pa = hud_hex(g("hud_c1"), pa)
            pb = hud_hex(g("hud_c2"), pb)
        HUD_BG = HUD_BGS.get(g("hud_bgtone", "Black"), HUD_BGS["Black"])
        HUD_TEXT = mix_color("#f2f5f8", pa, 0.06)
        HUD_DIM = mix_color("#8d97a3", pa, 0.18)
        self.pa, self.pb = pa, pb
        self.pfill = mix_color(HUD_BG, "#ffffff", 0.035)

        def pick(key, allowed):
            v = g(key, HUD_DEFAULTS[key])
            return v if v in allowed else HUD_DEFAULTS[key]
        try:
            scale = max(0.7, min(1.4, float(g("hud_scale", 1.0))))
        except Exception:
            scale = 1.0
        self.cfg = {
            "theme": name if name in HUD_THEMES or name == "Custom"
            else "Cyan",
            "c1": pa, "c2": pb,
            "bgtone": g("hud_bgtone", "Black"),
            "font": g("hud_font", ""), "mono": g("hud_mono", ""),
            "scale": scale,
            "panel": pick("hud_panel", ("brackets", "box", "glass",
                                        "minimal")),
            "grid": pick("hud_grid", ("hex", "square", "dots", "none")),
            "core": pick("hud_core", ("optimus", "reactor", "radar",
                                      "readout", "minimal")),
            "rings": pick("hud_rings", ("full", "minimal", "off")),
            "clock": pick("hud_clock", ("digital", "plain", "none")),
            "particles": int(pick("hud_particles", (0, 20, 46, 90))),
            "speed": float(pick("hud_speed", (0.5, 1.0, 1.6))),
            "fps": int(pick("hud_fps", (30, 60))),
            "left": bool(g("hud_left", True)),
            "right": bool(g("hud_right", True)),
            "bottom": bool(g("hud_bottom", True)),
        }
        self.frame_dt = 1.0 / self.cfg["fps"]

    def new_bits(self):
        return [[random.uniform(0, 1920), random.uniform(0, 1080),
                 random.uniform(-6, 6), random.uniform(-9, -2),
                 random.choice((1, 1, 2)), random.uniform(0, 6.3)]
                for _ in range(self.cfg["particles"])]

    def apply_style(self):
        """Re-skin the whole dashboard live after any customise change."""
        if self.win is None:
            return
        self.load_cfg()
        self.make_fonts()
        try:
            self.win.configure(bg=HUD_BG)
            self.canvas.configure(bg=HUD_BG)
        except Exception:
            pass
        self.photos = []
        self.bg = self.make_background()
        self.canvas.delete("bg")
        if self.bg is not None:
            self.c.tag = "bg"
            self.c.create_image(0, 0, image=self.bg, anchor="nw")
            self.c.tag = ""
            self.canvas.tag_lower("bg")
        self.bits = self.new_bits()
        self.fx_build()
        self.mark_all()

    def set_opts(self, **opts):
        for key, value in opts.items():
            save_setting(key, value)
        self.apply_style()

    def make_fonts(self):
        try:
            import tkinter.font as tkfont
            names = set(tkfont.families(self.root))
        except Exception:
            names = set()
        pick = lambda options, fallback: next(
            (n for n in options if n in names), fallback)
        want_d = self.cfg.get("font") if self.cfg else ""
        want_m = self.cfg.get("mono") if self.cfg else ""
        self.fam_d = want_d if want_d in names else pick(
            ("Bahnschrift", "Segoe UI Semibold", "Segoe UI", "DejaVu Sans"),
            "Helvetica")
        self.fam_m = want_m if want_m in names else pick(
            ("Cascadia Mono", "Consolas", "DejaVu Sans Mono"), "Courier")
        self.font_choices = [n for n in HUD_FONTS if n in names] or [
            self.fam_d]
        self.mono_choices = [n for n in HUD_MONOS if n in names] or [
            self.fam_m]
        self.fonts = {}

    def font(self, size, kind="d"):
        key = (int(size * 10), kind)
        f = self.fonts.get(key)
        if f is None:
            px_size = -max(8, int(round(
                size * 0.88 * self.cfg["scale"] * self.s)))
            if kind == "m":
                f = (self.fam_m, px_size)
            elif kind == "b":
                f = (self.fam_d, px_size, "bold")
            else:
                f = (self.fam_d, px_size)
            self.fonts[key] = f
        return f

    def txt(self, x, y, text, size=13, color=None, anchor="w", kind="d"):
        self.c.create_text(self.px(x), self.py(y), text=text,
                           fill=color or HUD_TEXT, anchor=anchor,
                           font=self.font(size, kind))

    def make_background(self):
        """Base colour, soft glow and the chosen lattice (hex, square,
        dots or none)."""
        try:
            from PIL import Image, ImageDraw, ImageTk
            w, h = self.w, self.h
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            cx, cy = self.px(960), self.py(556)
            r = np.hypot(xx - cx, yy - cy) / (self.s * 640.0)
            glow = np.clip(1.0 - r, 0, 1) ** 2
            accent = np.array([int(self.pa[i:i + 2], 16) for i in (1, 3, 5)],
                              np.float32)
            base = np.array([int(HUD_BG[i:i + 2], 16) for i in (1, 3, 5)],
                            np.float32)
            img = base + glow[..., None] * (accent * 0.14)
            vig = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
            img *= (1.0 - 0.32 * np.clip(vig - 0.45, 0, 1))[..., None]
            img[::3, :, :] *= 0.96
            out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
            draw = ImageDraw.Draw(out)
            style = self.cfg["grid"]
            line = tuple(int(base[i] + accent[i] * 0.12) for i in range(3))
            self.hex_cells = []
            hr = 38.0
            if style == "hex":
                dx, dy = 1.5 * hr, math.sqrt(3) * hr
                cells = []
                for i in range(-1, int(1920 / dx) + 2):
                    for j in range(-1, int(1080 / dy) + 2):
                        hx = i * dx
                        hy = j * dy + (dy / 2 if i % 2 else 0)
                        pts = [(self.px(hx + hr * math.cos(
                            math.radians(60 * k))), self.py(hy + hr * math.sin(
                                math.radians(60 * k)))) for k in range(6)]
                        draw.line(pts + [pts[0]], fill=line, width=1)
                        if 0 < hx < 1920 and 0 < hy < 1080:
                            cells.append((hx, hy))
                rnd = random.Random(7)
                pool = [c_ for c_ in cells if 600 < c_[0] < 1320 and (
                    c_[1] < 190 or c_[1] > 900 or abs(c_[0] - 960) > 400)]
                self.hex_cells = rnd.sample(pool, min(12, len(pool)))
            elif style == "square":
                for gx in range(0, 1921, 48):
                    draw.line([(self.px(gx), 0), (self.px(gx), h)],
                              fill=line, width=1)
                for gy in range(0, 1081, 48):
                    draw.line([(0, self.py(gy)), (w, self.py(gy))],
                              fill=line, width=1)
            elif style == "dots":
                dot = tuple(int(base[i] + accent[i] * 0.3) for i in range(3))
                for gx in range(0, 1921, 40):
                    for gy in range(0, 1081, 40):
                        X, Y = self.px(gx), self.py(gy)
                        draw.rectangle([X - 1, Y - 1, X, Y], fill=dot)
            self.hex_r = hr
            photo = ImageTk.PhotoImage(out)
            self.photos.append(photo)
            return photo
        except Exception as error:
            print("Dashboard background skipped:", error)
            self.hex_cells = []
            return None

    def fx_build(self):
        cv, c = self.canvas, self.c
        for tag in ("fxb", "fxf", "expfx", "fxtop"):
            cv.delete(tag)
        fx = self.fx = {}
        cfg = self.cfg
        pa, pb = self.pa, self.pb
        cx, cy = 960, 556
        full = cfg["rings"] == "full"
        some = cfg["rings"] in ("full", "minimal")
        # --- behind the tiles
        c.tag = "fxb"
        fx["bits"] = [c.create_oval(0, 0, 1, 1, fill=HUD_BG, outline="")
                      for _ in self.bits]
        fx["scan"] = [c.create_line(0, 0, 1, 1, fill=self.dim(a), width=1)
                      for a in (0.22, 0.12, 0.06)] if full else []
        fx["bgarcs"] = []
        if full:
            for r, sp, ext in ((410, 6, 50), (440, -4, 80), (470, 3, 30)):
                for j in range(3):
                    fx["bgarcs"].append((self.mk_arc(
                        cx, cy, r, self.dim(0.14), 1, extent=ext), sp,
                        j * 120))
        fx["cells"] = []
        for k, (hx, hy) in enumerate(self.hex_cells):
            item = c.create_polygon(
                self.hex_pts(hx, hy, getattr(self, "hex_r", 38.0), 0),
                outline=self.dim(0.1), fill="", width=self.lw(1))
            fx["cells"].append((item, k * 1.7))
        # --- in front of the tiles: the core
        c.tag = "fxf"
        fx["ring_a"] = [self.mk_arc(cx, cy, 352, self.dim(0.55), 2,
                                    extent=60) for _ in range(2)] \
            if some else []
        fx["ring_b"] = [self.mk_arc(cx, cy, 344, pb, 3, extent=18)
                        for _ in range(2)] if full else []
        gap = max(4, int(round(43.7 * self.s)) - 2)
        fx["ticks"] = self.mk_arc(cx, cy, 334, self.dim(0.5), 6,
                                  dash=(2, gap)) if full else None
        fx["secs"] = []
        for i in range(len(SECTORS)):
            a0, a1 = i * 36 + 1.6, (i + 1) * 36 - 1.6
            fx["secs"].append((self.mk_arc(cx, cy, 269, pa, 3,
                                           start=90 - a0 - 3, extent=-1,
                                           hidden=True), a0, a1))
        fx["loads"] = []
        for idx, (r, direction) in enumerate(((240, 1.0), (224, -1.0),
                                              (208, 0.6))):
            base = self.mk_arc(cx, cy, r, self.dim(0.16), 6, dash=(1, 4))
            live = self.mk_arc(cx, cy, r, pa, 6, dash=(1, 4), extent=40)
            fx["loads"].append((base, live, direction))
        fx["r190"] = self.mk_arc(cx, cy, 190, mix_color(pa, "#ffffff", 0.6),
                                 3, dash=(1, 5)) if full else None
        if some:
            self.mk_arc(cx, cy, 176, self.dim(0.35), 1)
        fx["pulse"] = self.mk_arc(cx, cy, 150, self.dim(0.2), 1) \
            if full else None
        fx["core"] = [self.mk_arc(cx, cy, 120, pa, 2, extent=100)
                      for _ in range(2)] if full else []
        self.build_core(cx, cy)
        fx["sweep"] = c.create_line(0, 0, 1, 1, fill=pa, width=self.lw(2),
                                    state="hidden")
        fx["intro"] = c.create_line(0, 0, 1, 1, fill=pa, width=self.lw(2))
        # --- the panel that grows out of a tile
        c.tag = "expfx"
        fx["xdim"] = c.create_rectangle(0, 0, self.w, self.h, fill="#000000",
                                        outline="", stipple="gray12",
                                        state="hidden")
        fx["xbox"] = c.create_rectangle(0, 0, 1, 1, outline=pa,
                                        fill=self.pfill, width=self.lw(2),
                                        state="hidden")
        fx["xbr"] = [c.create_line(0, 0, 1, 1, fill=pa, width=self.lw(3),
                                   state="hidden") for _ in range(8)]
        # --- ripples and tooltips ride on top of everything
        c.tag = "fxtop"
        fx["rip"] = [(c.create_oval(0, 0, 1, 1, outline=pa,
                                    width=self.lw(2), state="hidden"),
                      c.create_oval(0, 0, 1, 1, outline=pb,
                                    width=self.lw(1), state="hidden"))
                     for _ in range(6)]
        fx["tipbox"] = c.create_rectangle(0, 0, 1, 1, outline=pa,
                                          fill=self.pfill, state="hidden")
        fx["tiptxt"] = [c.create_text(0, 0, anchor="w", text="",
                                      font=self.font(12, "m"),
                                      fill=HUD_TEXT, state="hidden")
                        for _ in range(8)]
        c.tag = ""
        cv.tag_lower("fxb")
        cv.tag_lower("bg")
        self.shown_flags = {"x": False, "tip": False, "rip": 0,
                            "sweep": True, "intro": True}

    def build_core(self, cx, cy):
        """The centre piece, in whichever style was picked."""
        c, fx, s = self.c, self.fx, self.s
        pa, pb = self.pa, self.pb
        white = mix_color(pa, "#ffffff", 0.6)
        style = self.cfg["core"]
        k = fx["core_items"] = {}
        d = lambda n: max(1, int(n * s))
        if style == "optimus":
            k["hex_out"] = c.create_polygon(
                self.hex_pts(cx, cy, 74, 30), outline=pa, fill="",
                width=self.lw(2))
            k["hex_in"] = c.create_polygon(
                self.hex_pts(cx, cy, 52, 0), outline=pb, fill="",
                width=self.lw(1))
            k["spokes"] = [c.create_line(0, 0, 1, 1, fill=self.dim(0.5),
                                         width=self.lw(1))
                           for _ in range(3)]
            for j in range(6):
                a = math.radians(30 + 60 * j)
                nx, ny = cx + 74 * math.cos(a), cy + 74 * math.sin(a)
                r = 3.2 * s
                c.create_oval(self.px(nx) - r, self.py(ny) - r,
                              self.px(nx) + r, self.py(ny) + r, fill=pb,
                              outline="")
            k["oring"] = self.mk_arc(cx, cy, 27, white, 3, extent=300)
        elif style == "reactor":
            k["r88"] = self.mk_arc(cx, cy, 88, pa, 9,
                                   dash=(d(18), d(10)))
            k["r64"] = self.mk_arc(cx, cy, 64, pb, 6, dash=(d(8), d(8)))
            k["r40"] = self.mk_arc(cx, cy, 40, white, 3, extent=300)
            k["spokes"] = [c.create_line(0, 0, 1, 1, fill=self.dim(0.5),
                                         width=self.lw(2)) for _ in range(8)]
        elif style == "radar":
            for r in (34, 67, 100):
                self.mk_arc(cx, cy, r, self.dim(0.35), 1)
            c.create_line(self.px(cx - 100), self.py(cy), self.px(cx + 100),
                          self.py(cy), fill=self.dim(0.3), width=1)
            c.create_line(self.px(cx), self.py(cy - 100), self.px(cx),
                          self.py(cy + 100), fill=self.dim(0.3), width=1)
            k["trail"] = [c.create_line(0, 0, 1, 1, width=self.lw(2),
                                        fill=mix_color(HUD_BG, pa, f))
                          for f in (1.0, 0.6, 0.35, 0.18)]
            k["blips"] = []
            rnd = random.Random(3)
            for j in range(6):
                a = rnd.uniform(0, 6.28)
                rr = rnd.uniform(25, 92)
                k["blips"].append((c.create_oval(0, 0, 1, 1, fill=pb,
                                                 outline=""),
                                   cx + rr * math.cos(a),
                                   cy + rr * math.sin(a), a))
        elif style == "readout":
            k["ring"] = self.mk_arc(cx, cy, 98, self.dim(0.4), 2,
                                    dash=(d(3), d(7)))
            k["live"] = self.mk_arc(cx, cy, 80, pa, 6, start=90, extent=-10)
            k["spin"] = self.mk_arc(cx, cy, 64, pb, 2, extent=220)
            k["big"] = c.create_text(self.px(cx), self.py(cy - 4),
                                     text="0%", fill=HUD_TEXT,
                                     font=self.font(34, "b"))
            c.create_text(self.px(cx), self.py(cy + 32), text="CPU LOAD",
                          fill=HUD_DIM, font=self.font(8, "b"))
        else:  # minimal
            k["ring"] = self.mk_arc(cx, cy, 100, pa, 2, extent=320)
        k["dot"] = c.create_oval(0, 0, 1, 1, fill=pa, outline="")

    def core_update(self, t, dt, pulse):
        k = self.fx["core_items"]
        style = self.cfg["core"]
        cx, cy = 960, 556
        px, py = self.px, self.py
        cf, co = self.canvas.itemconfigure, self.canvas.coords
        rr = 6 + 2 * pulse
        if style == "optimus":
            co(k["hex_in"], *self.hex_pts(cx, cy, 52, t * 14))
            for j, item in enumerate(k["spokes"]):
                a = math.radians(t * 14 + 120 * j)
                co(item, px(cx), py(cy), px(cx + 52 * math.cos(a)),
                   py(cy + 52 * math.sin(a)))
            cf(k["oring"], start=-t * 55)
        elif style == "reactor":
            cf(k["r88"], dashoffset=int(t * 30 * self.s))
            cf(k["r64"], dashoffset=int(-t * 26 * self.s))
            cf(k["r40"], start=t * 70)
            for j, item in enumerate(k["spokes"]):
                a = math.radians(t * 20 + 45 * j)
                co(item, px(cx + 42 * math.cos(a)), py(cy + 42 * math.sin(a)),
                   px(cx + 62 * math.cos(a)), py(cy + 62 * math.sin(a)))
            rr = 9 + 3 * pulse
        elif style == "radar":
            ang = t * 90
            for j, item in enumerate(k["trail"]):
                a = math.radians(ang - 7 * j)
                co(item, px(cx), py(cy), px(cx + 100 * math.cos(a)),
                   py(cy + 100 * math.sin(a)))
            for item, bx, by, ba in k["blips"]:
                diff = (ang - math.degrees(ba)) % 360.0
                size = (1.5 + 4.0 * max(0.0, 1 - diff / 120.0)) * self.s
                co(item, px(bx) - size, py(by) - size, px(bx) + size,
                   py(by) + size)
            rr = 3
        elif style == "readout":
            cpu = self.sm.get("ldcpu", 0.0)
            cf(k["ring"], dashoffset=int(t * 14 * self.s))
            cf(k["live"], extent=-max(1.0, 3.59 * min(100.0, cpu)),
               outline=load_color(cpu, self.pa))
            cf(k["spin"], start=t * 50)
            shown = "%d%%" % round(cpu)
            if shown != self.sm.get("_rd"):
                self.sm["_rd"] = shown
                cf(k["big"], text=shown)
            rr = 0
        else:
            cf(k["ring"], start=-t * 60)
        if rr > 0:
            co(k["dot"], px(cx - rr), py(cy - rr), px(cx + rr), py(cy + rr))
            cf(k["dot"], state="normal")
        else:
            cf(k["dot"], state="hidden")

    def fx_update(self, t, dt, now):
        fx, cv = self.fx, self.canvas
        cf, co = cv.itemconfigure, cv.coords
        px, py, s = self.px, self.py, self.s
        pa, pb = self.pa, self.pb
        cx, cy = 960, 556
        real_t = t
        self.ts += dt * self.cfg["speed"]
        t = self.ts
        dts = dt * self.cfg["speed"]
        k = 1.0 - math.exp(-dt * 7.0)
        self.frame_n += 1
        recolor = (self.frame_n % 3 == 0)
        for item, b in zip(fx["bits"], self.bits):
            b[0] = (b[0] + b[2] * dts) % 1920
            b[1] = (b[1] + b[3] * dts) % 1080
            r = b[4] * s
            x, y = px(b[0]), py(b[1])
            co(item, x - r, y - r, x + r, y + r)
            if recolor:
                cf(item, fill=mix_color(
                    HUD_BG, pb, (0.35 + 0.35 * math.sin(t * 1.3 + b[5]))
                    * 0.7))
        sy = 100 + (t * 110) % 900
        for i, item in enumerate(fx["scan"]):
            co(item, px(40), py(sy - 7 * i), px(1880), py(sy - 7 * i))
        for item, sp, off in fx["bgarcs"]:
            cf(item, start=t * sp + off)
        if self.frame_n % 2 == 0:
            for item, ph in fx["cells"]:
                g = 0.5 + 0.5 * math.sin(t * 0.8 + ph)
                cf(item, outline=mix_color(self.dim(0.07), pa,
                                           (g ** 3) * 0.75))
        if fx["ring_a"]:
            cf(fx["ring_a"][0], start=14 * t)
            cf(fx["ring_a"][1], start=14 * t + 180)
        if fx["ring_b"]:
            cf(fx["ring_b"][0], start=-22 * t)
            cf(fx["ring_b"][1], start=-22 * t + 180)
        if fx["ticks"]:
            cf(fx["ticks"], dashoffset=int(t * 17 * s))
        for i, (label, key) in enumerate(SECTORS):
            item, a0, a1 = fx["secs"][i]
            cur = self.sm.get("sec" + key, 0.0)
            new = cur + (self.fx_t.get("sec" + key, 0.0) - cur) * k
            self.sm["sec" + key] = new
            sweep = (a1 - a0 - 6) * max(0.0, min(100.0, new)) / 100.0
            if sweep > 0.3:
                cf(item, state="normal", extent=-sweep,
                   outline=load_color(new, pa))
            else:
                cf(item, state="hidden")
        for idx, (name, (base, live, direction)) in enumerate(
                zip(("cpu", "gpu", "ram"), fx["loads"])):
            cur = self.sm.get("ld" + name, 0.0)
            val = cur + (self.fx_t.get(name, 0.0) - cur) * k
            self.sm["ld" + name] = val
            self.phase[idx] += dts * (28 + val * 0.9) * direction
            span = 25 + 3.2 * max(0.0, min(100.0, val))
            off = int(t * 8 * direction * s)
            cf(base, dashoffset=off)
            cf(live, start=(self.phase[idx] + idx * 70) % 360,
               extent=-span if direction < 0 else span, dashoffset=off,
               outline=load_color(val, pa if idx != 2 else pb))
        if fx["r190"]:
            cf(fx["r190"], dashoffset=int(-t * 40 * s))
        pulse = 0.5 + 0.5 * math.sin(t * 2.2)
        if fx["pulse"]:
            r = 150 + 4 * pulse
            co(fx["pulse"], px(cx - r), py(cy - r), px(cx + r), py(cy + r))
            cf(fx["pulse"], outline=mix_color(self.dim(0.2), pa,
                                              pulse * 0.5))
        if fx["core"]:
            cf(fx["core"][0], start=t * 60)
            cf(fx["core"][1], start=t * 60 + 180)
        self.core_update(t, dt, pulse)
        sx = (t * 500) % 2400 - 240
        if self.cfg["rings"] != "off" and sx + 220 > 40 and sx < 1880:
            co(fx["sweep"], px(max(40, sx)), py(78), px(min(1880, sx + 220)),
               py(78))
            if not self.shown_flags["sweep"]:
                cf(fx["sweep"], state="normal")
                self.shown_flags["sweep"] = True
        elif self.shown_flags["sweep"]:
            cf(fx["sweep"], state="hidden")
            self.shown_flags["sweep"] = False
        if real_t < 1.05:
            yy = py(real_t * 1100)
            co(fx["intro"], 0, yy, self.w, yy)
        elif self.shown_flags["intro"]:
            cf(fx["intro"], state="hidden")
            self.shown_flags["intro"] = False
        self.fx_panel()
        self.fx_ripples(now)
        self.fx_tip()

    def exp_rect(self, e=None):
        e = e or self.exp
        return CUSTOM_RECT if (e and e["id"] == "custom") else EXP_RECT

    # ---------------- the customise panel ----------------
    def label(self, x, y, text):
        self.txt(x, y, text, 9, HUD_DIM, "w", "b")

    def chips(self, x, y, options, current, key, maxw=450, size=9, h=28):
        """A wrapping row of option buttons. Returns the y below it."""
        cx_, cy_ = x, y
        for text, value in options:
            wid = max(54, len(text) * 7 + 24)
            if cx_ + wid > x + maxw:
                cx_, cy_ = x, cy_ + h + 6
            self.button(cx_, cy_, wid, h, text,
                        (lambda k=key, v=value: self.set_opts(**{k: v})),
                        active=(current == value), size=size)
            cx_ += wid + 6
        return cy_ + h + 16

    def swatches(self, x, y, current, which):
        hues = 16
        rows = []
        import colorsys
        for sat, val in ((0.85, 1.0), (0.6, 0.72)):
            rows.append(["#%02x%02x%02x" % tuple(int(255 * c_) for c_ in
                         colorsys.hsv_to_rgb(i / float(hues), sat, val))
                         for i in range(hues)])
        rows.append(["#%02x%02x%02x" % ((v,) * 3) for v in
                     (255, 232, 210, 188, 166, 144, 122, 100, 80, 62, 46,
                      32)])
        for r, row in enumerate(rows):
            for i, col in enumerate(row):
                sx, sy = x + i * 28, y + r * 28
                on = (current.lower() == col)
                self.R(sx, sy, 24, 24, HUD_TEXT if on else HUD_BG, col,
                       2 if on else 1)
                self.clicks.append((sx, sy, 24, 24, (
                    lambda c_=col, w_=which: self.set_opts(
                        hud_theme="Custom", **{w_: c_}))))
        return y + 3 * 28 + 14

    def cycle(self, x, y, names, current, key, shown=None):
        """< name > picker for fonts."""
        if not names:
            return y + 50
        idx = names.index(current) if current in names else 0
        label = (shown or current or names[0])
        self.button(x, y, 34, 30, "<", (lambda k=key, v=names[
            (idx - 1) % len(names)]: self.set_opts(**{k: v})), size=11)
        self.txt(x + 52, y + 15, label, 12, HUD_TEXT, "w", "b")
        self.button(x + 380, y, 34, 30, ">", (lambda k=key, v=names[
            (idx + 1) % len(names)]: self.set_opts(**{k: v})), size=11)
        return y + 50

    def detail_custom(self, x, y, w, h, snap):
        cfg = self.cfg
        lx, rx = x + 30, x + 520
        yy = y + 76
        self.label(lx, yy, "COLOUR THEME")
        names = list(HUD_THEMES) + ["Custom"]
        yy = self.chips(lx, yy + 20, [(n.upper(), n) for n in names],
                        cfg["theme"], "hud_theme")
        self.label(lx, yy, "MAIN COLOUR  (click a swatch for a custom theme)")
        yy = self.swatches(lx, yy + 20, cfg["c1"], "hud_c1")
        self.label(lx, yy, "SECOND COLOUR")
        yy = self.swatches(lx, yy + 20, cfg["c2"], "hud_c2")
        self.label(lx, yy, "BACKGROUND")
        yy = self.chips(lx, yy + 20, [(n.upper(), n) for n in HUD_BGS],
                        cfg["bgtone"], "hud_bgtone")
        self.label(lx, yy, "FONT")
        yy = self.cycle(lx, yy + 18, self.font_choices, self.fam_d,
                        "hud_font")
        self.label(lx, yy - 14, "NUMBER / CODE FONT")
        yy = self.cycle(lx, yy + 4, self.mono_choices, self.fam_m,
                        "hud_mono")
        self.label(lx, yy - 14, "TEXT SIZE")
        sc = cfg["scale"]
        self.button(lx, yy + 4, 34, 30, "-", (lambda: self.set_opts(
            hud_scale=round(max(0.7, sc - 0.05), 2))), size=12)
        self.txt(lx + 52, yy + 19, "%d%%" % round(sc * 100), 12, HUD_TEXT,
                 "w", "b")
        self.button(lx + 380, yy + 4, 34, 30, "+", (lambda: self.set_opts(
            hud_scale=round(min(1.4, sc + 0.05), 2))), size=12)
        # ---- right column
        yy = y + 76
        for title, key, options in (
                ("PANEL STYLE", "hud_panel", [
                    ("BRACKETS", "brackets"), ("BOX", "box"),
                    ("GLASS", "glass"), ("MINIMAL", "minimal")]),
                ("BACKGROUND GRID", "hud_grid", [
                    ("HEX", "hex"), ("SQUARE", "square"), ("DOTS", "dots"),
                    ("NONE", "none")]),
                ("SPINNING CORE", "hud_core", [
                    ("OPTIMUS", "optimus"), ("REACTOR", "reactor"),
                    ("RADAR", "radar"), ("READOUT", "readout"),
                    ("MINIMAL", "minimal")]),
                ("RINGS & EFFECTS", "hud_rings", [
                    ("FULL", "full"), ("MINIMAL", "minimal"),
                    ("OFF", "off")]),
                ("CLOCK", "hud_clock", [
                    ("DIGITAL", "digital"), ("PLAIN", "plain"),
                    ("HIDDEN", "none")]),
                ("PARTICLES", "hud_particles", [
                    ("OFF", 0), ("FEW", 20), ("NORMAL", 46), ("MANY", 90)]),
                ("ANIMATION SPEED", "hud_speed", [
                    ("SLOW", 0.5), ("NORMAL", 1.0), ("FAST", 1.6)]),
                ("FRAME RATE", "hud_fps", [("30 FPS", 30), ("60 FPS", 60)])):
            self.label(rx, yy, title)
            yy = self.chips(rx, yy + 18, options, cfg[key[4:]], key,
                            maxw=470)
        self.label(rx, yy, "SHOW")
        yy += 18
        for i, (text, key) in enumerate((("LEFT", "hud_left"),
                                         ("RIGHT", "hud_right"),
                                         ("BOTTOM", "hud_bottom"))):
            on = bool(cfg[key[4:]])
            self.button(rx + i * 110, yy, 102, 28, text + (" ON" if on
                                                           else " OFF"),
                        (lambda k=key, v=not on: self.set_opts(**{k: v})),
                        active=on, size=9)
        yy += 48
        self.button(rx, yy, 200, 32, "RESET TO DEFAULT",
                    self.reset_style, size=10)
        self.button(rx + 214, yy, 200, 32, "PEEK AT DASHBOARD", self.peek,
                    size=10, tip="Hide this panel for 5 seconds")
        self.txt(rx, yy + 52, "Changes apply instantly and are saved.", 9,
                 HUD_DIM)

    def peek(self):
        self.peek_until = time.time() + 5.0
        self.dirty.add("exp")

    def unpeek(self):
        self.peek_until = 0.0
        self.dirty.add("exp")

    def reset_style(self):
        for key, value in HUD_DEFAULTS.items():
            save_setting(key, value)
        save_setting("hud_c1", None)
        save_setting("hud_c2", None)
        self.apply_style()


    def chip(self, x, y, label, value, color=None):
        self.txt(x, y - 12, label, 10, HUD_DIM)
        self.txt(x, y + 6, value, 15, color, "w", "b")

    def tile(self, key, x, y, w, h, title, right=None):
        """A compact, clickable panel. Returns False until the intro scan
        line has reached it."""
        if not self.shown(y):
            return False
        hot = self.inside(x, y, w, h)
        glow = max(0.0, 1.0 - (time.time() - self.flash.get(key, 0)) / 0.5)
        style = self.cfg.get("panel", "brackets")
        if style == "glass":
            self.R(x, y, w, h, "", self.pfill, 0)
        if hot or glow > 0:
            self.R(x, y, w, h, "", self.pa, 0, "gray12" if glow < 0.5
                   else "gray25")
        if style in ("brackets", "box", "glass"):
            self.R(x, y, w, h, self.pa if hot else self.dim(0.4))
        k = 16
        if style == "brackets":
            for cx_, cy_, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1),
                                     (x, y + h, 1, -1),
                                     (x + w, y + h, -1, -1)):
                self.L(cx_, cy_, cx_ + dx * k, cy_, self.pa, 2)
                self.L(cx_, cy_, cx_, cy_ + dy * k, self.pa, 2)
        elif style == "minimal":
            self.L(x, y + h, x + w, y + h, self.pa if hot else self.dim(0.3),
                   1)
            self.L(x, y, x + 24, y, self.pa, 2)
        self.txt(x + 18, y + 18, title, 12, self.pa, kind="b")
        self.L(x + 18, y + 34, x + w - 40, y + 34, self.dim(0.28))
        if right:
            self.txt(x + w - 44, y + 18, right, 10, HUD_DIM, "e")
        bx, by = x + w - 26, y + 18        # the little expand mark
        mark = self.pa if hot else HUD_DIM
        self.L(bx - 5, by - 5, bx + 5, by - 5, mark, 1)
        self.L(bx + 5, by - 5, bx + 5, by + 5, mark, 1)
        self.L(bx - 5, by + 5, bx + 5, by - 5, mark, 1)
        self.clicks.append((x, y, w, h, (lambda k=key, r=(x, y, w, h):
                                         self.expand(k, r))))
        if hot:
            self.hover_key = key
        return True

    def button(self, x, y, w, h, label, fn, active=False, tip=None,
               size=11):
        hot = self.inside(x, y, w, h)
        edge = self.pa if (active or hot) else self.dim(0.45)
        fill = (self.dim(0.26) if active else self.dim(0.12) if hot else "")
        self.R(x, y, w, h, edge, fill)
        self.txt(x + w / 2, y + h / 2, label, size,
                 HUD_TEXT if (active or hot) else HUD_DIM, "center", "b")
        self.clicks.append((x, y, w, h, fn))
        if hot and tip:
            self.tips.append(([tip], self.mx, self.my))

    def graph(self, x, y, w, h, series, ymax=100.0, unit="%", secs=60,
              fmt=None):
        """Line graph. series: [(values, colour, name), ...]; newest right."""
        fmt = fmt or (lambda v: "%.0f%s" % (v, unit))
        gstep = w / float(max(1, secs - 1))
        self.graphs.append((x, y, w, h, lambda mx, my, g=gstep, x1=x + w:
                            int(round((mx - x1) / g))))
        for i in range(1, 4):
            yy = y + h * i / 4.0
            self.L(x, yy, x + w, yy, self.dim(0.16), 1, (2, 5))
        self.L(x, y + h, x + w, y + h, self.dim(0.4))
        step = w / float(max(1, secs - 1))
        hover_i = None
        if self.inside(x, y, w, h):
            hover_i = int(round((self.mx - (x + w)) / step))
        tip_lines = []
        for values, color, name in series:
            vals = list(values)[-secs:]
            n = len(vals)
            if n < 2:
                continue
            pts = []
            for i, v in enumerate(vals):
                pts += [x + w - (n - 1 - i) * step,
                        y + h - max(0.0, min(1.0, v / ymax)) * h]
            poly = [pts[0], y + h] + pts + [pts[-2], y + h]
            self.c.create_polygon(
                [self.px(v) if k % 2 == 0 else self.py(v)
                 for k, v in enumerate(poly)],
                fill=mix_color(HUD_BG, color, 0.6), stipple="gray12",
                outline="")
            self.c.create_line(
                [self.px(v) if k % 2 == 0 else self.py(v)
                 for k, v in enumerate(pts)],
                fill=color, width=self.lw(2), joinstyle="round")
            self.c.create_oval(self.px(pts[-2]) - 3, self.py(pts[-1]) - 3,
                               self.px(pts[-2]) + 3, self.py(pts[-1]) + 3,
                               fill=color, outline="")
            if hover_i is not None:
                idx = n - 1 + hover_i
                if 0 <= idx < n:
                    tip_lines.append("%s  %s" % (name, fmt(vals[idx])))
        if hover_i is not None and tip_lines:
            hx = x + w + hover_i * step
            self.L(hx, y, hx, y + h, self.pa, 1, (3, 3))
            ago = -hover_i
            tip_lines.insert(0, "%ds ago" % ago if ago else "now")
            self.tips.append((tip_lines, self.mx, self.my))

    def donut(self, key, cx, cy, r, th, slices, big, small="", bsize=24):
        """Pie/donut chart. slices: [(label, value, colour, detail)]."""
        total = sum(max(0.0, s[1]) for s in slices)
        self.arc(cx, cy, r, 0, 359.9, self.dim(0.16), th)
        sel = self.focus.get(key)
        hover = None
        dx, dy = self.mx - cx, self.my - cy
        dist = math.hypot(dx, dy)
        ang_mouse = math.degrees(math.atan2(dx, -dy)) % 360.0
        spans, cum = [], 0.0
        for i, (label, value, color, detail) in enumerate(slices):
            sweep = 360.0 * max(0.0, value) / total if total > 0 else 0.0
            spans.append((cum, cum + sweep, i))
            cum += sweep
        if r - th * 0.8 <= dist <= r + th * 0.8:
            for a0, a1, i in spans:
                if a0 <= ang_mouse < a1:
                    hover = i
        for a0, a1, i in spans:
            sweep = a1 - a0
            if sweep <= 0.2:
                continue
            label, value, color, detail = slices[i]
            hot = (i == hover) or (i == sel)
            gap = 1.6 if len(slices) > 1 and sweep > 3 else 0
            self.arc(cx, cy, r + (5 if hot else 0), 90 - a0 - gap / 2,
                     -(sweep - gap), color if hot else mix_color(
                         HUD_BG, color, 0.85), th + (6 if hot else 0))
        self.donuts[key] = (cx, cy, r, th, spans)
        if sel is not None and sel < len(slices):
            label, value, color, detail = slices[sel]
            self.txt(cx, cy - 6, detail or label, bsize - 2, color,
                     "center", "b")
            self.txt(cx, cy + bsize - 2, label.upper()[:14], 10, HUD_DIM,
                     "center")
        else:
            self.txt(cx, cy - 4, big, bsize, HUD_TEXT, "center", "b")
            if small:
                self.txt(cx, cy + bsize, small, 10, HUD_DIM, "center")
        if hover is not None:
            label, value, color, detail = slices[hover]
            share = 100.0 * value / total if total else 0
            self.tips.append(([label, "%s  (%.0f%%)" % (detail, share)],
                              self.mx, self.my))

    def bars(self, x, y, w, h, items, ymax):
        """Vertical stacked bars. items: [(label, [(value, colour, name)])]."""
        n = len(items)
        slot = w / float(n)
        bw = slot * 0.52

        def bar_at(mx, my):
            i = int((mx - x) // slot)
            bx_ = x + slot * i + (slot - bw) / 2
            return i if bx_ - 6 <= mx <= bx_ + bw + 6 else None
        self.graphs.append((x, y, w, h + 24, bar_at))
        for i in range(1, 4):
            yy = y + h * i / 4.0
            self.L(x, yy, x + w, yy, self.dim(0.14), 1, (2, 5))
        self.L(x, y + h, x + w, y + h, self.dim(0.4))
        for i, (label, parts) in enumerate(items):
            bx = x + slot * i + (slot - bw) / 2
            base = y + h
            lines = [label]
            hot = self.inside(bx - 6, y, bw + 12, h + 24)
            for value, color, name in parts:
                bh = max(0.0, min(h, h * value / ymax))
                if bh > 0.5:
                    self.R(bx, base - bh, bw, bh, color, mix_color(
                        HUD_BG, color, 0.8 if hot else 0.55))
                base -= bh
                lines.append("%s  %s" % (name, fmt_dur(value)))
            self.txt(bx + bw / 2, y + h + 14, label, 11,
                     self.pa if i == n - 1 else HUD_DIM, "center")
            if hot:
                self.tips.append((lines, self.mx, self.my))

    def hbar(self, x, y, w, label, value, vmax, color, right=""):
        self.txt(x, y, label, 11, HUD_DIM, "w")
        self.txt(x + w, y, right, 11, HUD_TEXT, "e", "m")
        by = y + 11
        self.R(x, by, w, 6, self.dim(0.3))
        fill = max(0.0, min(1.0, value / vmax if vmax else 0))
        if fill > 0:
            self.R(x, by, w * fill, 6, color, color)

    def toggle_settings(self):
        self.settings_open = not self.settings_open

    def lock_pc(self):
        self.close()
        try:
            ctypes.windll.user32.LockWorkStation()
        except Exception:
            pass

    def task_manager(self):
        try:
            subprocess.Popen(["taskmgr"])
        except Exception:
            pass

    def shot(self):
        self.close()
        typed_queue.put(("take a screenshot", True))

    def mute(self):
        toggle_mute_state()
        apply_mute_icon()

    def settings_panel(self):
        x, y, w, h = 1420, 70, 460, 290
        self.R(x, y, w, h, self.pa, self.pfill)
        self.txt(x + 20, y + 22, "DASHBOARD SETTINGS", 12, self.pa, "w", "b")
        self.L(x + 20, y + 40, x + w - 20, y + 40, self.dim(0.3))

        def toggle(row, label, key, default=True):
            on = bool(settings.get(key, default))
            yy = y + 60 + row * 46
            self.txt(x + 20, yy + 14, label, 13)
            self.button(x + w - 100, yy, 80, 30, "ON" if on else "OFF",
                        (lambda k=key, o=on: save_setting(k, not o)),
                        active=on, size=11)

        toggle(0, "Open when Optimus starts", "hud_on_start")
        toggle(1, "Open when I unlock / wake", "hud_on_unlock")
        toggle(2, "Smart memory (learn from chats)", "smart_memory")
        cur = settings.get("hud_autoclose", 0)
        yy = y + 60 + 3 * 46
        self.txt(x + 20, yy + 14, "Auto-close when idle", 13)
        options = [0, 20, 60, 180]
        label = "OFF" if not cur else "%ds" % cur
        nxt = options[(options.index(cur) + 1) % 4] if cur in options else 0
        self.button(x + w - 100, yy, 80, 30, label,
                    (lambda v=nxt: save_setting("hud_autoclose", v)),
                    active=bool(cur), size=11)
        self.txt(x + 20, y + h - 24,
                 "Shortcut: Ctrl+Alt+D  ·  say \"open dashboard\"", 11,
                 HUD_DIM)

    def sector_info(self, key, snap):
        now = snap.get("now") or {}
        gpu = snap.get("gpu") or {}
        h = snap.get("h") or {}
        if key == "cpu":
            v = now.get("cpu", 0.0)
            return "%d%%" % round(v), v, "Processor load"
        if key == "gpu":
            v = gpu.get("util")
            v = v if _finite(v) else 0.0
            return "%d%%" % round(v), v, "Graphics load"
        if key == "mem":
            v = now.get("ram", 0.0)
            return "%d%%" % round(v), v, "%s of %s" % (
                fmt_bytes(now.get("ram_used", 0)),
                fmt_bytes(now.get("ram_total", 0)))
        if key == "temp":
            ct, gt = now.get("ctemp"), gpu.get("temp")
            val = ct if (ct is not None and _finite(ct)) else gt
            if val is None or not _finite(val):
                return "—", 0.0, "No temperature sensor found"
            return "%d°" % round(val), val, "CPU %s  GPU %s" % (
                "%d°C" % round(ct) if ct is not None and _finite(ct)
                else "—", "%d°C" % round(gt) if _finite(gt) else "—")
        if key == "disk":
            drives = snap.get("drives") or []
            if not drives:
                return "—", 0.0, "No drives read yet"
            d = drives[0]
            return "%d%%" % round(d["pct"]), d["pct"], "%s is %d%% full" % (
                d["name"], round(d["pct"]))
        if key == "net":
            down = now.get("down", 0)
            peak = max(200000.0, max(h.get("down", [0]) or [0]))
            return fmt_bytes(down).replace(" ", "")[:6], 100.0 * down / peak, \
                "Download %s/s" % fmt_bytes(down)
        if key == "power":
            pct = now.get("battery")
            if pct is None:
                return "AC", 100.0, "No battery found"
            return "%d%%" % pct, pct, "Charging" if now.get(
                "plugged") else "On battery"
        if key == "screen":
            if usage is None:
                return "—", 0.0, "Tracker off"
            sm = usage.summary()
            return fmt_dur(sm["unlocked"]).replace(" ", "")[:6], min(
                100.0, 100.0 * sm["active"] / (8 * 3600.0)), \
                "Screen on today"
        if key == "apps":
            top = usage.top_apps(1, 1) if usage else []
            if not top:
                return "—", 0.0, "Nothing recorded yet"
            tot = sum(v for _, v in usage.top_apps(1, 20)) or 1
            return top[0][0][:7].upper(), 100.0 * top[0][1] / tot, \
                "Most used app today"
        try:
            stats = memory_stats()
        except Exception:
            stats = {"facts": 0, "turns": 0}
        return "%d" % stats["facts"], min(100.0, stats["facts"] * 2.0), \
            "%d facts, %d chats" % (stats["facts"], stats["turns"])

    def sector_pts(self, cx, cy, r1, r2, a0, a1):
        pts = []
        n = max(2, int((a1 - a0) / 3))
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts += [cx + r2 * math.sin(a), cy - r2 * math.cos(a)]
        for k in range(n, -1, -1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts += [cx + r1 * math.sin(a), cy - r1 * math.cos(a)]
        return pts

    def left_tiles(self, snap):
        now = snap.get("now") or {}
        h = snap.get("h") or {}
        st = snap.get("static") or {}
        gpu = snap.get("gpu") or {}
        cores = snap.get("cores") or []
        cpu = now.get("cpu", 0.0)
        gu = gpu.get("util")
        gu = gu if _finite(gu) else 0.0
        x, y = 40, 96
        if self.tile("cpu", x, y, 540, 180, "PROCESSOR",
                     "%d CORES / %d THREADS" % (st.get("cores", 0),
                                                st.get("threads", 0))):
            self.txt(x + 20, y + 70, "%d%%" % round(cpu), 34,
                     load_color(cpu, self.pa), "w", "b")
            self.txt(x + 20, y + 102, st.get("cpu", "")[:30], 11, HUD_DIM)
            ct = now.get("ctemp")
            self.chip(x + 20, y + 142, "TEMP", "%d°C" % round(ct)
                      if ct is not None and _finite(ct) else "—")
            self.chip(x + 100, y + 142, "CLOCK", "%.1f GHz" % (
                now.get("mhz", 0) / 1000.0) if now.get("mhz") else "—")
            self.graph(x + 220, y + 48, 300, 78, [(h.get("cpu", []),
                                                   self.pa, "CPU")], 100,
                       "%", 60)
            count = max(1, min(16, len(cores)))
            for i, v in enumerate(cores[:16]):
                bx = x + 220 + i * (300 / count)
                bw = 300 / count - 4
                self.R(bx, y + 138, bw, 26, self.dim(0.22))
                fill = 26 * v / 100.0
                self.R(bx, y + 164 - fill, bw, fill, load_color(v, self.pa),
                       mix_color(HUD_BG, load_color(v, self.pa), 0.6))
        y = 292
        if self.tile("gpu", x, y, 540, 180, "GRAPHICS", ""):
            self.txt(x + 20, y + 70, "%d%%" % round(gu), 34,
                     load_color(gu, self.pb), "w", "b")
            self.txt(x + 20, y + 102, (gpu.get("name") or st.get(
                "gpu_name") or "Graphics")[:30], 11, HUD_DIM)
            gt = gpu.get("temp")
            self.chip(x + 20, y + 142, "TEMP", "%d°C" % round(gt)
                      if _finite(gt) else "—")
            mu, mt = gpu.get("mem_used"), gpu.get("mem_total")
            self.chip(x + 100, y + 142, "VRAM", "%.1f / %.0f GB" % (
                mu / 1024.0, mt / 1024.0) if _finite(mu) and _finite(mt)
                else "—")
            self.graph(x + 220, y + 48, 300, 78, [
                (h.get("gpu", []), self.pb, "GPU"),
                (h.get("vram", []), self.pa, "VRAM")], 100, "%", 60)
            vu = (100.0 * mu / mt) if _finite(mu) and _finite(mt) and mt \
                else 0.0
            self.hbar(x + 220, y + 138, 300, "VRAM", vu, 100, self.pa,
                      "%d%%" % round(vu))
        y = 488
        if self.tile("mem", x, y, 540, 180, "MEMORY",
                     "%s INSTALLED" % fmt_bytes(st.get("ram", 0))):
            ru, rt = now.get("ram_used", 0), max(1, now.get("ram_total", 1))
            self.donut("ram", x + 88, y + 112, 46, 11, [
                ("In use", ru, self.pa, fmt_bytes(ru)),
                ("Free", max(0, rt - ru), self.dim(0.28),
                 fmt_bytes(max(0, rt - ru)))],
                "%d%%" % round(now.get("ram", 0)), "", 17)
            self.chip(x + 170, y + 78, "USED", fmt_bytes(ru))
            self.chip(x + 170, y + 130, "SWAP", "%d%%" % round(
                now.get("swap", 0)))
            self.graph(x + 290, y + 48, 230, 112, [(h.get("ram", []),
                                                    self.pa, "RAM")], 100,
                       "%", 60)
        y = 684
        if self.tile("disk", x, y, 540, 180, "STORAGE",
                     "R %s/s   W %s/s" % (fmt_bytes(now.get("dread", 0)),
                                         fmt_bytes(now.get("dwrite", 0)))):
            for i, d in enumerate((snap.get("drives") or [])[:4]):
                yy = y + 62 + i * 30
                self.txt(x + 20, yy, d["name"][:4], 12, HUD_TEXT, "w", "b")
                self.R(x + 70, yy - 6, 300, 12, self.dim(0.3))
                self.R(x + 70, yy - 6, max(1, 300 * d["pct"] / 100.0), 12,
                       load_color(d["pct"], self.pa),
                       mix_color(HUD_BG, load_color(d["pct"], self.pa), 0.6))
                self.txt(x + 382, yy, "%d%%  %s / %s" % (
                    round(d["pct"]), fmt_bytes(d["used"]),
                    fmt_bytes(d["total"])), 10, HUD_DIM, "w", "m")
        y = 880
        if self.tile("screen", x, y, 540, 116, "SCREEN TIMELINE", ""):
            self.timeline(x + 20, y + 52, 500, 22, 9)

    def timeline(self, bx0, by, bw, bh, label_size=9, legend=True):
        if usage is None:
            return
        sm = usage.summary()
        now_ts = time.time()
        midnight = datetime.now().replace(hour=0, minute=0, second=0,
                                          microsecond=0).timestamp()
        colors = {"on": self.pa, "locked": self.pb, "off": self.dim(0.2)}
        names = {"on": "Unlocked", "locked": "Locked",
                 "off": "Asleep / off"}
        self.R(bx0, by, bw, bh, self.dim(0.4))
        for a, b, state in build_timeline(sm["events"], now_ts):
            x0 = bx0 + bw * (a - midnight) / 86400.0
            x1 = bx0 + bw * (b - midnight) / 86400.0
            self.R(x0, by + 1, max(1.5, x1 - x0), bh - 2, colors[state],
                   mix_color(HUD_BG, colors[state], 0.6))
            if self.inside(x0, by, max(1.5, x1 - x0), bh):
                self.tips.append(([names[state], "%s – %s" % (
                    fmt_clock(a), fmt_clock(b)), fmt_dur(b - a)],
                    self.mx, self.my))
        for hr in range(0, 25, 6):
            xx = bx0 + bw * hr / 24.0
            self.L(xx, by + bh, xx, by + bh + 5, self.dim(0.5))
            self.txt(xx, by + bh + 15, "%02d" % hr, label_size, HUD_DIM,
                     "center", "m")
        nx = bx0 + bw * (now_ts - midnight) / 86400.0
        self.L(nx, by - 4, nx, by + bh + 4, HUD_TEXT, 2)

    def right_tiles(self, snap):
        now = snap.get("now") or {}
        h = snap.get("h") or {}
        st = snap.get("static") or {}
        gpu = snap.get("gpu") or {}
        x, y = 1340, 96
        ct, gt = now.get("ctemp"), gpu.get("temp")
        has_c = ct is not None and _finite(ct)
        if self.tile("temp", x, y, 540, 180, "TEMPERATURES", ""):
            self.txt(x + 20, y + 70, "%s" % ("%d°C" % round(ct) if has_c
                                            else "—"), 30,
                     load_color((ct or 0) - 15, self.pa), "w", "b")
            self.txt(x + 20, y + 98, "PROCESSOR", 10, HUD_DIM)
            self.txt(x + 20, y + 134, "%s" % ("%d°C" % round(gt)
                                             if _finite(gt) else "—"), 30,
                     load_color((gt or 0) - 15, self.pb), "w", "b")
            self.txt(x + 20, y + 162, "GRAPHICS", 10, HUD_DIM)
            self.graph(x + 190, y + 48, 330, 116, [
                (h.get("ctemp", []), self.pa, "CPU °C"),
                (h.get("gtemp", []), self.pb, "GPU °C")], 110, "°", 60,
                lambda v: "%d°C" % v if v else "—")
        y = 292
        if self.tile("net", x, y, 540, 180, "NETWORK",
                     ((snap.get("net") or {}).get("ssid", "")).upper()):
            self.chip(x + 20, y + 78, "DOWN",
                      fmt_bytes(now.get("down", 0)) + "/s", self.pa)
            self.chip(x + 20, y + 132, "UP", fmt_bytes(now.get("up", 0))
                      + "/s", self.pb)
            top = max(50000.0, max(h.get("down", [0]) or [0]),
                      max(h.get("up", [0]) or [0]))
            self.graph(x + 190, y + 48, 330, 116, [
                (h.get("down", []), self.pa, "Down"),
                (h.get("up", []), self.pb, "Up")], top, "", 60,
                lambda v: fmt_bytes(v) + "/s")
        y = 488
        if self.tile("screen_t", x, y, 540, 180, "SCREEN TIME  ·  TODAY",
                     datetime.now().strftime("%a %d %b").upper()):
            self.screen_mini(x, y)
        y = 684
        if self.tile("apps", x, y, 540, 180, "APP USAGE", "TODAY"):
            self.apps_mini(x, y)
        y = 880
        if self.tile("power", x, y, 540, 116, "POWER & SYSTEM",
                     st.get("os", "").upper()):
            pct = now.get("battery")
            if pct is not None:
                self.R(x + 20, y + 56, 70, 28, self.dim(0.5))
                self.R(x + 90, y + 64, 5, 12, self.dim(0.5), self.dim(0.5))
                self.R(x + 23, y + 59, 64 * pct / 100.0, 22, self.pa,
                       mix_color(HUD_BG, self.pa, 0.6))
                self.txt(x + 108, y + 70, "%d%%" % pct, 20, HUD_TEXT, "w",
                         "b")
                self.txt(x + 170, y + 62, "CHARGING" if now.get("plugged")
                         else "ON BATTERY", 10, self.pa)
                left = now.get("secsleft")
                self.txt(x + 170, y + 80, fmt_dur(left) + " left" if left
                         else "", 10, HUD_DIM)
            else:
                self.txt(x + 20, y + 70, "AC POWER", 16, HUD_TEXT, "w", "b")
            up = time.time() - now.get("boot", time.time()) if now else 0
            self.txt(x + 280, y + 62, "UPTIME  " + fmt_dur(up), 11, HUD_DIM)
            self.txt(x + 280, y + 82, "HOST  " + st.get("host", "")[:16], 11,
                     HUD_DIM)
            self.txt(x + 280, y + 100, "IP  " + (snap.get("net") or {}).get(
                "ip", ""), 11, HUD_DIM)

    def screen_mini(self, x, y):
        if usage is None:
            self.txt(x + 20, y + 80, "Tracker not running", 13, HUD_DIM)
            return
        sm = usage.summary()
        slices = [("Active", sm["active"], self.pa, fmt_dur(sm["active"])),
                  ("Idle", sm["idle"], self.pb, fmt_dur(sm["idle"])),
                  ("Locked", sm["locked"], self.dim(0.5),
                   fmt_dur(sm["locked"]))]
        shown = slices
        if sum(s[1] for s in slices) < 1:
            shown = [("Active", 1, self.pa, "0m")]
        self.donut("screen_mini", x + 100, y + 112, 52, 13, shown,
                   fmt_dur(sm["unlocked"]), "SCREEN ON", 17)
        yy = y + 62
        for label, value, color, detail in slices:
            self.R(x + 220, yy - 4, 10, 10, color, color)
            self.txt(x + 240, yy, label.upper(), 11, HUD_DIM)
            self.txt(x + 520, yy, fmt_dur(value), 14, HUD_TEXT, "e", "b")
            yy += 28
        self.txt(x + 220, yy + 4, "UNLOCKED %d TIMES" % sm["unlocks"], 10,
                 HUD_DIM)

    def apps_mini(self, x, y):
        apps = usage.top_apps(1, 4) if usage else []
        if not apps:
            self.txt(x + 20, y + 90, "Nothing recorded yet. This fills up as "
                     "you use the laptop.", 11, HUD_DIM)
            return
        pal = self.palette()
        slices = [(n, v, pal[i % len(pal)], fmt_dur(v))
                  for i, (n, v) in enumerate(apps)]
        total = sum(v for _, v in apps)
        self.donut("apps_mini", x + 100, y + 112, 52, 13, slices,
                   fmt_dur(total), "ACTIVE", 17)
        yy = y + 62
        for name, value, color, detail in slices[:5]:
            self.R(x + 220, yy - 4, 10, 10, color, color)
            self.txt(x + 240, yy, name[:16].upper(), 11, HUD_DIM)
            self.txt(x + 520, yy, detail, 13, HUD_TEXT, "e", "b")
            yy += 26

    def bottom_tiles(self, snap):
        procs = snap.get("procs") or []
        if self.tile("brain", 630, 906, 320, 92, "OPTIMUS BRAIN", ""):
            try:
                stats = memory_stats()
            except Exception:
                stats = {"turns": 0, "facts": 0, "latest": []}
            self.txt(650, 966, "%d" % stats["facts"], 20, self.pa, "w", "b")
            self.txt(700, 970, "FACTS", 9, HUD_DIM)
            self.txt(770, 966, "%d" % stats["turns"], 20, self.pb, "w", "b")
            self.txt(820, 970, "CHATS", 9, HUD_DIM)
            if self.inside(630, 906, 320, 92) and stats["latest"]:
                self.tips.append((["LATEST FACTS"] + [f[:56] for f in
                                                       stats["latest"][:4]],
                                  self.mx, self.my))
        if self.tile("procs", 970, 906, 320, 92, "TOP PROCESSES", ""):
            for i, (name, cpu_p, mem) in enumerate(procs[:2]):
                self.txt(990, 950 + i * 22, re.sub(r"\.exe$", "", name,
                         flags=re.I)[:16].upper(), 10, HUD_DIM)
                self.txt(1270, 950 + i * 22, "%.1f%%  %s" % (
                    cpu_p, fmt_bytes(mem)), 10, HUD_TEXT, "e", "m")

    def range_chips(self, x, y):
        for i, (label, secs) in enumerate((("1 MIN", 60), ("3 MIN", 180),
                                           ("5 MIN", 300))):
            self.button(x + i * 70, y, 64, 28, label,
                        (lambda s=secs: setattr(self, "rng", s)),
                        active=(self.rng == secs), size=10)

    def detail_cpu(self, x, y, w, h, snap):
        now = snap.get("now") or {}
        hh = snap.get("h") or {}
        st = snap.get("static") or {}
        cores = snap.get("cores") or []
        cpu = now.get("cpu", 0.0)
        self.txt(x + 40, y + 130, "%d%%" % round(cpu), 72,
                 load_color(cpu, self.pa), "w", "b")
        self.txt(x + 40, y + 190, st.get("cpu", ""), 14, HUD_TEXT, "w", "b")
        ct = now.get("ctemp")
        for i, (lab, val) in enumerate((
                ("TEMPERATURE", "%d°C" % round(ct) if ct is not None
                 and _finite(ct) else "—"),
                ("CLOCK", "%.2f GHz" % (now.get("mhz", 0) / 1000.0)),
                ("CORES", "%d" % st.get("cores", 0)),
                ("THREADS", "%d" % st.get("threads", 0)))):
            self.chip(x + 420 + i * 170, y + 110, lab, val)
        self.range_chips(x + w - 240, y + 84)
        self.graph(x + 40, y + 230, w - 80, 250, [(hh.get("cpu", []),
                                                   self.pa, "CPU total")],
                   100, "%", self.rng)
        self.txt(x + 40, y + 512, "PER-CORE LOAD", 11, self.pa, "w", "b")
        per = (len(cores) + 1) // 2 or 1
        for i, v in enumerate(cores):
            cx0 = x + 40 + (i // per) * 680
            cy0 = y + 546 + (i % per) * 36
            self.txt(cx0, cy0 + 5, "CORE %d" % (i + 1), 10, HUD_DIM, "w",
                     "m")
            self.R(cx0 + 80, cy0, 480, 10, self.dim(0.25))
            if v > 0.5:
                self.R(cx0 + 80, cy0, 480 * v / 100.0, 10,
                       load_color(v, self.pa), load_color(v, self.pa))
            self.txt(cx0 + 580, cy0 + 5, "%d%%" % v, 11, HUD_TEXT, "w", "m")

    def detail_gpu(self, x, y, w, h, snap):
        hh = snap.get("h") or {}
        st = snap.get("static") or {}
        gpu = snap.get("gpu") or {}
        gu = gpu.get("util")
        gu = gu if _finite(gu) else 0.0
        self.txt(x + 40, y + 130, "%d%%" % round(gu), 72,
                 load_color(gu, self.pb), "w", "b")
        self.txt(x + 40, y + 190, (gpu.get("name") or st.get(
            "gpu_name") or "Graphics"), 14, HUD_TEXT, "w", "b")
        others = [n for n in (st.get("gpus") or []) if n != (
            gpu.get("name") or st.get("gpu_name"))]
        if others:
            self.txt(x + 40, y + 212, "ALSO: " + ", ".join(others)[:70], 11,
                     HUD_DIM)
        mu, mt = gpu.get("mem_used"), gpu.get("mem_total")
        for i, (lab, val) in enumerate((
                ("TEMPERATURE", "%d°C" % round(gpu["temp"]) if _finite(
                    gpu.get("temp")) else "—"),
                ("POWER", "%d W" % round(gpu["power"]) if _finite(
                    gpu.get("power")) else "—"),
                ("CLOCK", "%d MHz" % round(gpu["clock"]) if _finite(
                    gpu.get("clock")) else "—"),
                ("VRAM", "%.1f / %.0f GB" % (mu / 1024.0, mt / 1024.0)
                 if _finite(mu) and _finite(mt) else "—"))):
            self.chip(x + 480 + i * 210, y + 110, lab, val)
        self.range_chips(x + w - 240, y + 84)
        self.graph(x + 40, y + 250, w - 80, 300, [
            (hh.get("gpu", []), self.pb, "GPU load"),
            (hh.get("vram", []), self.pa, "VRAM")], 100, "%", self.rng)
        vu = (100.0 * mu / mt) if _finite(mu) and _finite(mt) and mt else 0.0
        self.hbar(x + 40, y + 600, 600, "VRAM", vu, 100, self.pa,
                  "%d%%" % round(vu))
        pw = gpu.get("power")
        self.hbar(x + 40, y + 650, 600, "POWER", pw if _finite(pw) else 0,
                  120, self.pb, "%d W" % round(pw) if _finite(pw) else "—")
        gt = gpu.get("temp")
        self.hbar(x + 40, y + 700, 600, "TEMPERATURE",
                  gt if _finite(gt) else 0, 100,
                  load_color(gt if _finite(gt) else 0, self.pa),
                  "%d°C" % round(gt) if _finite(gt) else "—")
        if not _finite(gt):
            self.txt(x + 700, y + 640, "Detailed GPU readings need an "
                     "NVIDIA card (nvidia-smi).", 12, HUD_DIM)

    def detail_mem(self, x, y, w, h, snap):
        now = snap.get("now") or {}
        hh = snap.get("h") or {}
        ru, rt = now.get("ram_used", 0), max(1, now.get("ram_total", 1))
        self.donut("ram_big", x + 220, y + 250, 110, 26, [
            ("In use", ru, self.pa, fmt_bytes(ru)),
            ("Free", max(0, rt - ru), self.dim(0.28),
             fmt_bytes(max(0, rt - ru)))], "%d%%" % round(now.get("ram", 0)),
            "RAM", 40)
        su, stt = now.get("swap_used", 0), max(1, now.get("swap_total", 1))
        self.donut("swap_big", x + 500, y + 250, 70, 18, [
            ("Swap used", su, self.pb, fmt_bytes(su)),
            ("Swap free", max(0, stt - su), self.dim(0.28),
             fmt_bytes(max(0, stt - su)))], "%d%%" % round(
                now.get("swap", 0)), "SWAP", 28)
        self.chip(x + 40, y + 440, "USED", fmt_bytes(ru))
        self.chip(x + 200, y + 440, "TOTAL", fmt_bytes(rt))
        self.chip(x + 360, y + 440, "AVAILABLE", fmt_bytes(max(0, rt - ru)))
        self.range_chips(x + w - 240, y + 84)
        self.graph(x + 650, y + 140, w - 690, 300, [(hh.get("ram", []),
                                                     self.pa, "RAM")], 100,
                   "%", self.rng)
        self.txt(x + 40, y + 500, "LARGEST MEMORY USERS", 11, self.pa, "w",
                 "b")
        procs = sorted(snap.get("procs") or [], key=lambda r: r[2],
                       reverse=True)[:6]
        for i, (name, cpu_p, mem) in enumerate(procs):
            yy = y + 540 + i * 44
            self.txt(x + 40, yy, re.sub(r"\.exe$", "", name, flags=re.I)[:28]
                     .upper(), 12, HUD_DIM)
            self.R(x + 420, yy - 6, 700, 10, self.dim(0.25))
            self.R(x + 420, yy - 6, max(1, min(700, 700 * mem / rt)), 10,
                   self.pb, self.pb)
            self.txt(x + 1140, yy, fmt_bytes(mem), 12, HUD_TEXT, "w", "m")

    def detail_temp(self, x, y, w, h, snap):
        now = snap.get("now") or {}
        hh = snap.get("h") or {}
        gpu = snap.get("gpu") or {}
        ct, gt = now.get("ctemp"), gpu.get("temp")
        has_c = ct is not None and _finite(ct)
        self.txt(x + 40, y + 130, "%s" % ("%d°C" % round(ct) if has_c
                                          else "—"), 64,
                 load_color((ct or 0) - 15, self.pa), "w", "b")
        self.txt(x + 40, y + 180, "PROCESSOR", 12, HUD_DIM)
        self.txt(x + 420, y + 130, "%s" % ("%d°C" % round(gt)
                                           if _finite(gt) else "—"), 64,
                 load_color((gt or 0) - 15, self.pb), "w", "b")
        self.txt(x + 420, y + 180, "GRAPHICS", 12, HUD_DIM)
        self.range_chips(x + w - 240, y + 84)
        self.graph(x + 40, y + 230, w - 80, 420, [
            (hh.get("ctemp", []), self.pa, "CPU °C"),
            (hh.get("gtemp", []), self.pb, "GPU °C")], 110, "°", self.rng,
            lambda v: "%d°C" % v if v else "—")
        how = getattr(vitals, "temp_how", None) if vitals else None
        note = {"zone": "Source: Windows thermal zone sensor",
                "acpi": "Source: ACPI thermal zone",
                "lhm": "Source: LibreHardwareMonitor",
                "ohm": "Source: OpenHardwareMonitor"}.get(how)
        if not has_c:
            note = ("No CPU temperature sensor was found. Running "
                    "LibreHardwareMonitor in the background enables it.")
        self.txt(x + 40, y + 690, note or "", 12, HUD_DIM)

    def detail_disk(self, x, y, w, h, snap):
        now = snap.get("now") or {}
        hh = snap.get("h") or {}
        drives = (snap.get("drives") or [])[:4]
        for i, d in enumerate(drives):
            cx = x + 190 + i * 320
            self.donut("drive%d" % i, cx, y + 210, 80, 18, [
                ("Used", d["used"], load_color(d["pct"], self.pa),
                 fmt_bytes(d["used"])),
                ("Free", max(0, d["total"] - d["used"]), self.dim(0.28),
                 fmt_bytes(max(0, d["total"] - d["used"])))],
                "%d%%" % round(d["pct"]), d["name"], 28)
            self.txt(cx, y + 330, "%s of %s" % (fmt_bytes(d["used"]),
                                                fmt_bytes(d["total"])), 12,
                     HUD_DIM, "center")
        self.chip(x + 40, y + 420, "READ", fmt_bytes(now.get("dread", 0))
                  + "/s", self.pa)
        self.chip(x + 240, y + 420, "WRITE", fmt_bytes(now.get("dwrite", 0))
                  + "/s", self.pb)
        self.range_chips(x + w - 240, y + 404)
        top = max(500000.0, max(hh.get("dread", [0]) or [0]),
                  max(hh.get("dwrite", [0]) or [0]))
        self.graph(x + 40, y + 470, w - 80, 320, [
            (hh.get("dread", []), self.pa, "Read"),
            (hh.get("dwrite", []), self.pb, "Write")], top, "", self.rng,
            lambda v: fmt_bytes(v) + "/s")

    def detail_net(self, x, y, w, h, snap):
        now = snap.get("now") or {}
        hh = snap.get("h") or {}
        net = snap.get("net") or {}
        self.chip(x + 40, y + 120, "DOWNLOAD", fmt_bytes(now.get("down", 0))
                  + "/s", self.pa)
        self.chip(x + 300, y + 120, "UPLOAD", fmt_bytes(now.get("up", 0))
                  + "/s", self.pb)
        self.chip(x + 560, y + 120, "NETWORK", net.get("ssid") or "—")
        self.chip(x + 820, y + 120, "SIGNAL", "%d%%" % net.get("signal", 0)
                  if net.get("signal") else "—")
        self.chip(x + 1040, y + 120, "ADDRESS", net.get("ip") or "—")
        self.range_chips(x + w - 240, y + 168)
        top = max(50000.0, max(hh.get("down", [0]) or [0]),
                  max(hh.get("up", [0]) or [0]))
        self.graph(x + 40, y + 210, w - 80, 280, [
            (hh.get("down", []), self.pa, "Download")], top, "", self.rng,
            lambda v: fmt_bytes(v) + "/s")
        self.graph(x + 40, y + 530, w - 80, 250, [
            (hh.get("up", []), self.pb, "Upload")], top, "", self.rng,
            lambda v: fmt_bytes(v) + "/s")
        self.txt(x + 40, y + 200, "DOWNLOAD", 10, self.pa)
        self.txt(x + 40, y + 520, "UPLOAD", 10, self.pb)

    def detail_power(self, x, y, w, h, snap):
        now = snap.get("now") or {}
        st = snap.get("static") or {}
        gpu = snap.get("gpu") or {}
        pct = now.get("battery")
        cx, cy = x + 260, y + 300
        self.arc(cx, cy, 150, 90, -359.9, self.dim(0.16), 18, (2, 3))
        if pct is not None:
            self.arc(cx, cy, 150, 90, -3.59 * pct, load_color(
                100 - pct, self.pa), 18, (2, 3))
            self.txt(cx, cy - 8, "%d%%" % pct, 56, HUD_TEXT, "center", "b")
            self.txt(cx, cy + 44, "CHARGING" if now.get("plugged")
                     else "ON BATTERY", 12, self.pa, "center", "b")
            left = now.get("secsleft")
            if left:
                self.txt(cx, cy + 68, fmt_dur(left) + " remaining", 11,
                         HUD_DIM, "center")
        else:
            self.txt(cx, cy, "AC", 56, HUD_TEXT, "center", "b")
        up = time.time() - now.get("boot", time.time()) if now else 0
        rows = [("HOST", st.get("host", "")), ("SYSTEM", st.get("os", "")),
                ("PROCESSOR", st.get("cpu", "")),
                ("CORES / THREADS", "%d / %d" % (st.get("cores", 0),
                                                 st.get("threads", 0))),
                ("GRAPHICS", gpu.get("name") or st.get("gpu_name") or "—"),
                ("MEMORY", fmt_bytes(st.get("ram", 0))),
                ("UPTIME", fmt_dur(up)),
                ("ADDRESS", (snap.get("net") or {}).get("ip") or "—")]
        for i, (lab, val) in enumerate(rows):
            yy = y + 140 + i * 58
            self.txt(x + 560, yy, lab, 10, HUD_DIM)
            self.txt(x + 560, yy + 22, str(val)[:60], 16, HUD_TEXT, "w", "b")
            self.L(x + 560, yy + 40, x + w - 60, yy + 40, self.dim(0.2))

    def detail_screen(self, x, y, w, h, snap):
        if usage is None:
            self.txt(x + 40, y + 120, "The screen-time tracker is not "
                     "running.", 16, HUD_DIM)
            return
        sm = usage.summary()
        slices = [("Active", sm["active"], self.pa, fmt_dur(sm["active"])),
                  ("Idle", sm["idle"], self.pb, fmt_dur(sm["idle"])),
                  ("Locked", sm["locked"], self.dim(0.5),
                   fmt_dur(sm["locked"]))]
        shown = slices if sum(s[1] for s in slices) >= 1 else [
            ("Active", 1, self.pa, "0m")]
        self.donut("screen_big", x + 170, y + 190, 100, 24, shown,
                   fmt_dur(sm["unlocked"]), "SCREEN ON", 28)
        yy = y + 100
        for label, value, color, detail in slices:
            self.R(x + 330, yy - 5, 12, 12, color, color)
            self.txt(x + 352, yy, label.upper(), 12, HUD_DIM)
            self.txt(x + 520, yy, fmt_dur(value), 16, HUD_TEXT, "e", "b")
            yy += 36
        self.txt(x + 330, yy + 6, "UNLOCKED %d TIMES" % sm["unlocks"], 11,
                 HUD_DIM)
        self.txt(x + 330, yy + 28, "FIRST ON  %s" % (fmt_clock(sm["first"])
                                                     if sm["first"] else "—"),
                 11, HUD_DIM)
        self.txt(x + 330, yy + 50, "ASLEEP / OFF  %s" % fmt_dur(sm["off"]),
                 11, HUD_DIM)
        self.txt(x + 640, y + 84, "THIS WEEK", 11, self.pa, "w", "b")
        rows = usage.week()
        items = [(lab, [(act, self.pa, "Active"), (idl, self.pb, "Idle"),
                        (loc, self.dim(0.5), "Locked")])
                 for lab, act, idl, loc in rows]
        top = max([sum(p[0] for p in parts) for _, parts in items]
                  + [3600.0])
        self.bars(x + 640, y + 112, 700, 200, items, top)
        self.txt(x + 640, y + 366, "HOURLY ACTIVITY", 11, self.pa, "w", "b")
        hours = sm["hours"]
        mx_ = max(max(hours), 900.0)
        for hr in range(24):
            bx = x + 640 + hr * 29.5
            v = hours[hr]
            bh = 110 * v / mx_
            hot = self.inside(bx - 2, y + 390, 28, 130)
            self.R(bx, y + 500 - 110, 24, 110, self.dim(0.16))
            if bh > 0.5:
                self.R(bx, y + 500 - bh, 24, bh, self.pa,
                       mix_color(HUD_BG, self.pa, 0.8 if hot else 0.5))
            if hr % 3 == 0:
                self.txt(bx + 12, y + 518, "%02d" % hr, 9, HUD_DIM,
                         "center", "m")
            if hot:
                self.tips.append((["%02d:00" % hr, fmt_dur(v) + " active"],
                                  self.mx, self.my))
        self.txt(x + 40, y + 400, "TIMELINE  ·  TODAY", 11, self.pa, "w",
                 "b")
        self.timeline(x + 40, y + 430, 540, 40, 10)
        lx = x + 40
        for name, col in (("UNLOCKED", self.pa), ("LOCKED", self.pb),
                          ("ASLEEP / OFF", self.dim(0.2))):
            self.R(lx, y + 508, 10, 10, col, col)
            self.txt(lx + 16, y + 513, name, 10, HUD_DIM)
            lx += 150
        self.txt(x + 40, y + 556, "RECENT EVENTS", 11, self.pa, "w", "b")
        labels = {"unlock": "Unlocked", "lock": "Locked",
                  "resume": "Woke up", "start": "Optimus started"}
        for i, ev in enumerate(reversed(sm["events"][-8:])):
            yy = y + 590 + i * 26
            self.txt(x + 40, yy, fmt_clock(ev[0]), 12, HUD_DIM, "w", "m")
            self.txt(x + 150, yy, labels.get(ev[1], ev[1]).upper(), 12,
                     HUD_TEXT, "w", "m")
        week = usage.week()
        avg = sum(r[1] for r in week) / 7.0
        for i, (lab, val) in enumerate((
                ("7-DAY AVERAGE ACTIVE", fmt_dur(avg)),
                ("ACTIVE TODAY", fmt_dur(sm["active"])),
                ("LOCKED TODAY", fmt_dur(sm["locked"])))):
            tx = x + 640 + i * 240
            self.R(tx, y + 540, 224, 70, self.dim(0.3))
            self.txt(tx + 14, y + 560, lab, 9, HUD_DIM)
            self.txt(tx + 14, y + 590, val, 20, HUD_TEXT, "w", "b")

    def detail_apps(self, x, y, w, h, snap):
        for i, (label, d) in enumerate((("TODAY", 1), ("7 DAYS", 7))):
            self.button(x + w - 260 + i * 90, y + 84, 84, 30, label,
                        (lambda v=d: setattr(self, "apps_days", v)),
                        active=(self.apps_days == d), size=10)
        apps = usage.top_apps(self.apps_days, 9) if usage else []
        if not apps:
            self.txt(x + 40, y + 140, "Nothing recorded yet. Keep using your "
                     "laptop and this fills up.", 14, HUD_DIM)
            return
        pal = self.palette()
        slices = [(n, v, pal[i % len(pal)], fmt_dur(v))
                  for i, (n, v) in enumerate(apps)]
        total = sum(v for _, v in apps)
        self.donut("apps_big", x + 300, y + 400, 190, 40, slices,
                   fmt_dur(total), "ACTIVE", 44)
        top = apps[0][1] or 1
        for i, (name, value, color, detail) in enumerate(slices[:10]):
            yy = y + 160 + i * 62
            self.R(x + 640, yy - 6, 12, 12, color, color)
            self.txt(x + 664, yy, name.upper(), 13, HUD_TEXT)
            self.txt(x + w - 60, yy, detail, 16, HUD_TEXT, "e", "b")
            self.R(x + 664, yy + 16, w - 780, 6, self.dim(0.25))
            self.R(x + 664, yy + 16, max(1, (w - 780) * value / top), 6,
                   color, color)

    def detail_brain(self, x, y, w, h, snap):
        try:
            stats = memory_stats()
        except Exception:
            stats = {"turns": 0, "facts": 0, "days": 0, "latest": []}
        for i, (lab, val, col) in enumerate((
                ("FACTS LEARNED", stats["facts"], self.pa),
                ("CHATS SAVED", stats["turns"], self.pb),
                ("DAYS REMEMBERED", stats["days"], self.pa))):
            self.txt(x + 60 + i * 340, y + 130, "%d" % val, 56, col, "w",
                     "b")
            self.txt(x + 60 + i * 340, y + 176, lab, 11, HUD_DIM)
        self.txt(x + 60, y + 250, "WHAT OPTIMUS HAS LEARNED ABOUT YOU", 12,
                 self.pa, "w", "b")
        facts = stats["latest"] or ["Nothing yet. Just talk to me normally "
                                    "and I'll pick things up."]
        for i, fact in enumerate(facts[:8]):
            yy = y + 296 + i * 46
            self.R(x + 60, yy - 5, 8, 8, self.pa, self.pa)
            self.txt(x + 84, yy, fact[:90], 14, HUD_TEXT)
        on = bool(settings.get("smart_memory", True))
        self.txt(x + 60, y + h - 80, "Smart memory (learn from chats)", 13)
        self.button(x + 420, y + h - 94, 90, 32, "ON" if on else "OFF",
                    (lambda o=on: save_setting("smart_memory", not o)),
                    active=on, size=11)

    def detail_procs(self, x, y, w, h, snap):
        procs = snap.get("procs") or []
        self.txt(x + 40, y + 90, "PROCESS", 10, HUD_DIM)
        self.txt(x + 620, y + 90, "CPU", 10, HUD_DIM)
        self.txt(x + 1000, y + 90, "MEMORY", 10, HUD_DIM)
        for i, (name, cpu_p, mem) in enumerate(procs[:8]):
            yy = y + 140 + i * 70
            self.txt(x + 40, yy, re.sub(r"\.exe$", "", name, flags=re.I)[:30]
                     .upper(), 14, HUD_TEXT, "w", "b")
            self.R(x + 620, yy - 6, 260, 10, self.dim(0.25))
            self.R(x + 620, yy - 6, max(1, min(260, 260 * cpu_p / 40.0)), 10,
                   self.pa, self.pa)
            self.txt(x + 896, yy, "%.1f%%" % cpu_p, 12, HUD_TEXT, "w", "m")
            self.R(x + 1000, yy - 6, 260, 10, self.dim(0.25))
            self.R(x + 1000, yy - 6, max(1, min(260, 260 * mem / 2e9)), 10,
                   self.pb, self.pb)
            self.txt(x + 1276, yy, fmt_bytes(mem), 12, HUD_TEXT, "w", "m")

    # ---------------- events ----------------
    def to_design(self, e):
        return (e.x - self.ox) / self.s, (e.y - self.oy) / self.s

    def on_move(self, e):
        self.mx, self.my = self.to_design(e)
        self.last_input = time.time()

    def active_names(self):
        e = self.exp
        if e:
            return ["exp"] if (e["p"] >= 1.0 and e["dir"] > 0) else []
        names = [n for n, gap, delay in PAGE_GROUPS]
        return (["settings"] if self.settings_open else []) + names

    def mark_all(self):
        self.dirty.update(n for n, gap, delay in PAGE_GROUPS)
        self.dirty.update(("settings", "exp"))

    def on_click(self, e):
        self.mx, self.my = self.to_design(e)
        self.last_input = time.time()
        self.ripples.append((self.mx, self.my, time.time()))
        del self.ripples[:-6]
        try:
            self.canvas.focus_set()
        except Exception:
            pass
        names = self.active_names()
        for name in names:
            g = self.gs.get(name)
            if not g:
                continue
            for x, y, w, h, fn in reversed(g["clicks"]):
                if x <= self.mx <= x + w and y <= self.my <= y + h:
                    try:
                        fn()
                    except Exception:
                        log_problem("a dashboard button")
                    self.mark_all()
                    return
        for name in names:
            g = self.gs.get(name)
            if not g:
                continue
            for key, (cx, cy, r, th, spans) in g["donuts"].items():
                dist = math.hypot(self.mx - cx, self.my - cy)
                if r - th * 0.8 <= dist <= r + th * 0.8:
                    ang = math.degrees(math.atan2(self.mx - cx,
                                                  -(self.my - cy))) % 360.0
                    for a0, a1, i in spans:
                        if a0 <= ang < a1:
                            self.focus[key] = None if self.focus.get(
                                key) == i else i
                            self.mark_all()
                            return
        if self.exp and self.exp["dir"] > 0 and self.exp["p"] >= 1.0:
            x, y, w, h = self.exp_rect()
            if self.exp["id"] != "custom" and not (
                    x <= self.mx <= x + w and y <= self.my <= y + h):
                self.collapse()

    def on_key(self, e):
        self.last_input = time.time()
        if (e.keysym or "").lower() == "escape":
            self.back()

    def back(self):
        """Escape: close the open panel first, then the dashboard."""
        if self.settings_open:
            self.settings_open = False
            self.mark_all()
        elif self.exp and self.exp["dir"] > 0:
            self.collapse()
        else:
            self.close()

    def expand(self, key, rect):
        self.focus.clear()
        self.flash[key] = time.time()
        self.settings_open = False
        self.exp = {"id": key, "from": rect, "p": 0.0, "dir": 1}

    def collapse(self):
        if self.exp:
            self.exp["dir"] = -1

    # ---------------- hover bookkeeping ----------------
    def hover_sig(self):
        mx, my = self.mx, self.my
        if mx < 0:
            return ()
        sig = []
        for name in self.active_names():
            g = self.gs.get(name)
            if not g:
                continue
            for x, y, w, h, fn in g["clicks"]:
                if x <= mx <= x + w and y <= my <= y + h:
                    sig.append((x, y))
            for x, y, w, h, fn in g["graphs"]:
                if x <= mx <= x + w and y <= my <= y + h:
                    sig.append((x, y, fn(mx, my)))
            for key, (cx, cy, r, th, spans) in g["donuts"].items():
                if r - th * 0.8 <= math.hypot(mx - cx, my - cy) <= (
                        r + th * 0.8):
                    ang = math.degrees(math.atan2(mx - cx, -(my - cy))
                                       ) % 360.0
                    sig.append((key, next((i for a0, a1, i in spans
                                           if a0 <= ang < a1), None)))
        return tuple(sig)

    @staticmethod
    def touches(g, mx, my):
        for x, y, w, h, fn in g["clicks"]:
            if x <= mx <= x + w and y <= my <= y + h:
                return True
        for x, y, w, h, fn in g["graphs"]:
            if x <= mx <= x + w and y <= my <= y + h:
                return True
        for key, (cx, cy, r, th, spans) in g["donuts"].items():
            if math.hypot(mx - cx, my - cy) <= r + th:
                return True
        return False

    def check_hover(self):
        sig = self.hover_sig()
        if sig == self.sig:
            return
        for name in self.active_names():
            g = self.gs.get(name)
            if g and (self.touches(g, self.mx, self.my)
                      or self.touches(g, *self.sig_m)):
                self.dirty.add(name)
                g["tips"] = []
        self.sig, self.sig_m = sig, (self.mx, self.my)

    # ---------------- the frame loop ----------------
    def tick(self):
        if self.win is None:
            return
        started = time.time()
        try:
            self.frame(started)
            self.errors = 0
        except Exception:
            self.errors += 1
            if self.errors == 1:
                log_problem("the dashboard")
            if self.errors >= 3:
                self.close()
                return
        if self.win is None:
            return
        done = time.time()
        # steady pacing: aim at the next 1/60 s slot, never burst to catch up
        self.next_t = max(self.next_t + self.frame_dt, done - self.frame_dt)
        self.win.after(max(1, int((self.next_t - done) * 1000)), self.tick)

    def esc_down(self):
        try:
            return bool(ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000)
        except Exception:
            return False

    def snapshot(self):
        v = vitals
        snap = {"ok": v is not None}
        if v is None:
            return snap
        with v.lock:
            snap.update({
                "now": dict(v.now), "cores": list(v.cores),
                "gpu": dict(v.gpu), "drives": list(v.drives),
                "procs": list(v.procs), "net": dict(v.net),
                "static": dict(v.static),
                "h": {k: list(d) for k, d in v.h.items()}})
        return snap

    def remove_group(self, name):
        self.gs.pop(name, None)
        self.gt.pop(name, None)
        try:
            self.canvas.delete("g_" + name)
        except Exception:
            pass

    def draw_group(self, name):
        tag = "g_" + name
        self.canvas.delete(tag)
        g = {"clicks": [], "tips": [], "donuts": {}, "graphs": []}
        self.gs[name] = g
        self.clicks, self.tips = g["clicks"], g["tips"]
        self.donuts, self.graphs = g["donuts"], g["graphs"]
        self.c.tag = tag
        saved_m = (self.mx, self.my)
        if self.exp and name != "exp":
            self.mx = self.my = -1.0
        draw = {"top": self.top_bar, "clock": self.clock_block,
                "hero": self.hero, "left": self.left_tiles,
                "right": self.right_tiles, "bottom": self.bottom_tiles,
                "settings": lambda s: self.settings_panel(),
                "exp": self.g_exp}[name]
        try:
            if (name in ("left", "right", "bottom")
                    and not self.cfg.get(name, True)):
                pass
            elif name == "clock" and self.cfg["clock"] == "none":
                pass
            else:
                draw(self.snap)
        except Exception:
            self.sm["_bad"] = self.sm.get("_bad", 0) + 1
            if self.sm["_bad"] <= 2:
                log_problem("dashboard part " + name)
        finally:
            self.c.tag = ""
            self.mx, self.my = saved_m
        self.canvas.tag_lower(tag, "fxtop" if name in ("settings", "exp")
                              else "fxf")

    def pick_group(self, now, t):
        e = self.exp
        if e and e["id"] == "custom":
            cands = ([("exp", 0.5, 0.0)] if (e["p"] >= 1.0
                                             and e["dir"] > 0) else [])
            cands += list(PAGE_GROUPS)
        elif e:
            cands = ([("exp", 0.5, 0.0)]
                     if (e["p"] >= 1.0 and e["dir"] > 0) else [])
        else:
            cands = ([("settings", 0.5, 0.0)] if self.settings_open else [])
            cands += list(PAGE_GROUPS)
        best, best_over = None, -1.0
        for name, gap, delay in cands:
            if t < delay:
                continue
            last = self.gt.get(name)
            if last is None:
                over = 100.0
            elif name in self.dirty:
                over = 50.0
            elif name == "clock":
                over = 5.0 if int(now) != int(last) else -1.0
            else:
                over = now - last - gap
            if over >= 0 and over > best_over:
                best, best_over = name, over
        if best is not None:
            self.dirty.discard(best)
            self.gt[best] = now
            self.draw_group(best)

    def frame(self, now):
        t = now - self.t0
        dt = max(0.0, min(0.1, now - self.last_t))
        self.last_t = now
        if not self.opaque:
            try:
                self.win.attributes("-alpha", min(1.0, t / 0.55))
            except Exception:
                pass
            if t >= 0.55:
                self.opaque = True      # fully opaque = cheapest compositing
        if t > 0.4 and not self.lifted:
            self.lifted = True
            try:
                self.root.lift()        # keep the orb above the dashboard
            except Exception:
                pass
        if vitals is not None and now - self.sm.get("_touch", 0) > 1.0:
            self.sm["_touch"] = now
            vitals.touch()
        if not self.esc_down():
            self.esc_ready = True
        elif self.esc_ready and t > 0.8:
            self.esc_ready = False
            self.back()
            if self.win is None:
                return
        limit = settings.get("hud_autoclose", 0)
        if limit and now - self.last_input > limit and t > limit:
            self.close()
            return
        if now - self.snap_t > 0.25:
            self.snap_t = now
            self.snap = self.snapshot()
        e = self.exp
        if e:
            e["p"] = max(0.0, min(1.0, e["p"] + e["dir"] * dt / 0.32))
            if e["dir"] < 0:
                self.remove_group("exp")
                if e["p"] <= 0:
                    self.exp = None
                    self.mark_all()
        if self.want_expand and t > 1.0:
            key, self.want_expand = self.want_expand, None
            self.expand(key, (960, 540, 2, 2))
        if self.peek_until and now > self.peek_until:
            self.peek_until = 0.0
            self.dirty.add("exp")
        if not self.settings_open and "settings" in self.gs:
            self.remove_group("settings")
        self.check_hover()
        self.pick_group(now, t)
        self.fx_update(t, dt, now)
        over = False
        for name in self.active_names():
            g = self.gs.get(name)
            if g and any(x <= self.mx <= x + w and y <= self.my <= y + h
                         for x, y, w, h, fn in g["clicks"]):
                over = True
                break
        want = "hand2" if over else ""
        if want != self.last_cursor:
            self.last_cursor = want
            try:
                self.canvas.config(cursor=want)
            except Exception:
                pass

    # ---------------- page parts (each is one refresh group) ----------
    def clock_block(self, snap):
        now = snap.get("now") or {}
        stamp = datetime.now()
        if self.cfg["clock"] == "plain":
            self.txt(960, 112, stamp.strftime("%I:%M:%S %p"), 46, HUD_TEXT, "center", "b")
        else:
            self.clock(960, 90, stamp)
        self.txt(960, 158, stamp.strftime("%A  ·  %d %B %Y").upper(), 11,
                 HUD_DIM, "center")
        zone = time.strftime("%Z").upper()
        up = time.time() - now.get("boot", time.time()) if now else 0
        self.txt(960, 176, "%s  ·  UPTIME %s" % (zone, fmt_dur(up)), 9,
                 self.pa, "center")

    def top_bar(self, snap):
        # a small drawn Optimus mark instead of a picture
        pts = []
        for k in range(6):
            a = math.radians(30 + 60 * k)
            pts += [66 + 22 * math.cos(a), 44 + 22 * math.sin(a)]
        self.poly(pts, self.pa, "", 2)
        self.arc(66, 44, 9, 60, 300, mix_color(self.pa, "#ffffff", 0.6), 2)
        self.txt(104, 34, "OPTIMUS", 20, HUD_TEXT, "w", "b")
        host = (snap.get("static") or {}).get("host", "")
        self.txt(106, 60, "COMMAND DECK  ·  %s" % host.upper(), 9, HUD_DIM)
        items = [("LISTEN", lambda: wake_queue.put("wake"),
                  "Wake Optimus and talk"),
                 ("LOCK PC", self.lock_pc, "Lock the laptop"),
                 ("TASKS", self.task_manager, "Open Task Manager"),
                 ("SHOT", self.shot, "Take a screenshot"),
                 ("PANEL", lambda: orb_cmds.put(("panel",)),
                  "Open the Optimus control panel"),
                 ("MUTE", self.mute, "Mute / unmute the voice"),
                 ("STYLE", lambda: self.expand(
                     "custom", (1400, 26, 60, 32)),
                  "Customise colours, fonts, styles, core"),
                 ("SET", self.toggle_settings, "Dashboard settings"),
                 ("EXIT", self.close, "Back to the desktop  (Esc)")]
        x = 1880
        for label, fn, tip in reversed(items):
            wid = 30 + len(label) * 8
            x -= wid
            self.button(x, 26, wid, 32, label, fn, tip=tip, size=10,
                        active=(label == "SET" and self.settings_open))
            x -= 8
        self.L(40, 78, 1880, 78, self.dim(0.3))

    def g_exp(self, snap):
        e = self.exp
        if e["id"] == "custom" and self.peek_until > time.time():
            self.button(1700, 100, 160, 32, "SHOW PANEL", self.unpeek,
                        size=10)
            return
        x, y, w, h = self.exp_rect(e)
        if e["id"] != "custom":
            self.R(0, 0, 1920, 1080, "", "#000000", 0, "gray25")
        self.R(x, y, w, h, self.pa, self.pfill, 2)
        k = 24
        for cx_, cy_, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1),
                                 (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
            self.L(cx_, cy_, cx_ + dx * k, cy_, self.pa, 3)
            self.L(cx_, cy_, cx_, cy_ + dy * k, self.pa, 3)
        self.txt(x + 30, y + 30, TITLES.get(e["id"].replace("_t", ""),
                                            e["id"]).upper(), 15, self.pa,
                 "w", "b")
        self.L(x + 30, y + 54, x + w - 30, y + 54, self.dim(0.3))
        self.button(x + w - 110, y + 14, 80, 32, "CLOSE", self.collapse,
                    size=11, tip="Close  (Esc)")
        key = e["id"].replace("_t", "")
        getattr(self, "detail_" + key)(x, y, w, h, snap)

    def hero(self, snap):
        """The still parts of the core: sector outlines, labels, values.
        (The spinning parts are canvas items moved by fx_update.)"""
        now = snap.get("now") or {}
        gpu = snap.get("gpu") or {}
        cpu = now.get("cpu", 0.0)
        ram = now.get("ram", 0.0)
        gpu_u = gpu.get("util")
        gpu_u = gpu_u if _finite(gpu_u) else 0.0
        self.fx_t.update({"cpu": cpu, "gpu": gpu_u, "ram": ram})
        cx, cy = 960, 556
        r1, r2 = 262, 322

        def sector_at(mx, my):
            d = math.hypot(mx - cx, my - cy)
            if not (r1 <= d <= r2):
                return None
            return int((math.degrees(math.atan2(mx - cx, -(my - cy)))
                        % 360.0) // 36)

        self.graphs.append((cx - r2, cy - r2, 2 * r2, 2 * r2,
                            lambda mx, my: sector_at(mx, my)))
        hot_i = sector_at(self.mx, self.my)
        for i, (label, key) in enumerate(SECTORS):
            a0, a1 = i * 36 + 1.6, (i + 1) * 36 - 1.6
            hot = (hot_i == i)
            value, pct, sub = self.sector_info(key, snap)
            self.fx_t["sec" + key] = pct
            pts = self.sector_pts(cx, cy, r1, r2, a0, a1)
            if hot:
                self.poly(pts, "", self.pa, 0, "gray25")
            self.poly(pts, self.pa if hot else self.dim(0.42), "", 1)
            mid = math.radians((a0 + a1) / 2)
            rm = (r1 + r2) / 2 + 3
            tx, ty = cx + rm * math.sin(mid), cy - rm * math.cos(mid)
            self.txt(tx, ty - 9, label, 9, self.pa if hot else HUD_DIM,
                     "center", "b")
            self.txt(tx, ty + 8, value, 12, HUD_TEXT, "center", "b")
            if hot:
                self.tips.append(([label, sub, "click to expand"],
                                  self.mx, self.my))
            mx_ = cx + (r1 + r2) / 2 * math.sin(mid)
            my_ = cy - (r1 + r2) / 2 * math.cos(mid)
            self.clicks.append((mx_ - 38, my_ - 30, 76, 60,
                                (lambda kk=key, px_=mx_, py_=my_:
                                 self.expand(kk, (px_ - 40, py_ - 30,
                                                  80, 60)))))
        status = "ALL SYSTEMS NOMINAL"
        if cpu > 90 or gpu_u > 95 or ram > 92:
            status = "HIGH LOAD"
        if self.cfg["core"] in ("optimus", "minimal"):
            self.txt(cx, cy + 96, "OPTIMUS", 10, self.pa, "center", "b")
        self.txt(cx, cy + 134, status, 8, HUD_DIM, "center")

    def clock(self, cx, y, now_dt):
        text = now_dt.strftime("%I:%M:%S")
        dw, dh, gap, colon = 24, 44, 9, 12
        width = 6 * dw + 2 * colon + 7 * gap
        x = cx - width / 2 - 18
        color = mix_color(self.pa, "#ffffff", 0.78)
        for ch in text:
            if ch == ":":
                for yy in (y + dh * 0.32, y + dh * 0.68):
                    self.c.create_oval(self.px(x + 4) - 2, self.py(yy) - 2,
                                       self.px(x + 4) + 2, self.py(yy) + 2,
                                       fill=color, outline="")
                x += colon + gap
            else:
                self.seg_digit(x, y, dw, dh, ch, color)
                x += dw + gap
        self.txt(x + 4, y + dh - 5, now_dt.strftime("%p"), 12, self.pa,
                 "w", "b")

    def seg_digit(self, x, y, w, h, ch, color):
        t = 3
        segs = {"a": (x + t, y, x + w - t, y),
                "b": (x + w, y + t, x + w, y + h / 2 - 2),
                "c": (x + w, y + h / 2 + 2, x + w, y + h - t),
                "d": (x + t, y + h, x + w - t, y + h),
                "e": (x, y + h / 2 + 2, x, y + h - t),
                "f": (x, y + t, x, y + h / 2 - 2),
                "g": (x + t, y + h / 2, x + w - t, y + h / 2)}
        lit = SEG.get(ch, "")
        for name, (x0, y0, x1, y1) in segs.items():
            if name in lit:
                self.L(x0, y0, x1, y1, mix_color(HUD_BG, color, 0.3), 5)
                self.L(x0, y0, x1, y1, color, 2)
            else:
                self.L(x0, y0, x1, y1, self.dim(0.1), 2)


# ---------------- voice commands for the dashboard and vitals ----------------
# ======================== the Qt interface (optimus_deck.py) ========================
class DeckHud:
    """Starts the Qt Command Deck (optimus_deck.py) as its own process and
    talks to it over a local socket. If PySide6 is missing, or the deck keeps
    crashing, it quietly uses the older built-in dashboard instead."""

    def __init__(self, root, fallback_cls):
        self.root = root
        self.fb = fallback_cls(root)
        self.path = os.path.join(BASE_DIR, "optimus_deck.py")
        self.proc = None
        self.srv = None
        self.conn = None
        self.visible = False
        self.want_open = None
        self.last_close = 0.0
        self.crashes = []
        self.lock = threading.Lock()
        self.use_fb = False
        try:
            import importlib.util
            if not os.path.exists(self.path):
                self.use_fb = True
                print("optimus_deck.py not found - using the built-in dashboard.")
            elif importlib.util.find_spec("PySide6") is None:
                self.use_fb = True
                print("PySide6 not installed - using the built-in dashboard. "
                      "For the new interface run:  pip install PySide6-Essentials")
        except Exception:
            self.use_fb = True
        if not self.use_fb:
            try:
                self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.srv.bind(("127.0.0.1", 0))
                self.srv.listen(1)
                self.port = self.srv.getsockname()[1]
                threading.Thread(target=self.accept_loop, daemon=True).start()
                threading.Thread(target=self.snap_loop, daemon=True).start()
                threading.Thread(target=self.event_loop, daemon=True).start()
                threading.Thread(target=self.watch_loop, daemon=True).start()
                threading.Thread(target=self.orb_loop, daemon=True).start()
                deck_ref["hud"] = self
                # starts hidden (subtitles live there) but only after the
                # intro animation and the model loading have calmed down
                t = threading.Timer(0.2, self.launch)
                t.daemon = True
                t.start()
            except Exception:
                log_problem("the deck server")
                self.use_fb = True

    # ---- the interface the rest of Optimus uses
    def busy(self):
        return self.fb.busy() if self.use_fb else self.visible

    def open(self, page=None, reason=""):
        if self.use_fb:
            return self.fb.open(page, reason)
        self.want_open = page if isinstance(page, str) else ""
        self.visible = True
        if self.alive():
            self.send({"t": "raise"})
            if page:
                self.send({"t": "popup", "key": page})
            self.want_open = None
            if vitals is not None:
                vitals.touch()
        else:
            self.launch()

    def close(self):
        if self.use_fb:
            return self.fb.close()
        self.send({"t": "hide"})
        self.visible = False
        self.want_open = None
        self.last_close = time.time()

    def toggle(self):
        if self.use_fb:
            return self.fb.toggle()
        if self.visible:
            self.close()
        else:
            self.open()

    def shutdown(self):
        """Ask the deck (and its orb) to close, then make sure it is gone."""
        proc = self.proc
        try:
            self.send({"t": "quit"})
        except Exception:
            pass
        if proc is None:
            return
        end = time.time() + 0.7
        while time.time() < end and proc.poll() is None:
            time.sleep(0.05)
        if proc.poll() is None:
            try:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                                   capture_output=True, timeout=4,
                                   creationflags=0x08000000)
                else:
                    proc.kill()
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    # ---- process handling
    def sub_ready(self):
        return (not self.use_fb) and self.alive()

    def alive(self):
        return (self.proc is not None and self.proc.poll() is None
                and self.conn is not None)

    def launch(self):
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                return
            try:
                exe = launcher_exe()
                flags = 0x08000000 if os.name == "nt" else 0
                self.proc = subprocess.Popen(
                    [exe, self.path, "--port", str(self.port),
                     "--parent", str(os.getpid())],
                    cwd=BASE_DIR, creationflags=flags)
            except Exception:
                log_problem("starting the deck")
                self.fail_over()

    def fail_over(self):
        self.use_fb = True
        print("The new interface could not start - using the built-in dashboard.")
        if self.visible:
            self.visible = False
            self.root.after(100, lambda: self.fb.open(reason="start"))

    def watch_loop(self):
        while True:
            time.sleep(1.0)
            p = self.proc
            if p is not None and p.poll() is not None:
                code = p.returncode
                self.proc = None
                self.conn = None
                was = self.visible
                self.visible = False
                if code not in (0, None):
                    now = time.time()
                    self.crashes = [t for t in self.crashes if now - t < 20] + [now]
                    if len(self.crashes) >= 2:
                        self.fail_over()
                        continue
                    if was:
                        self.open()
                    else:
                        self.launch()

    def accept_loop(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except Exception:
                time.sleep(1)
                continue
            try:
                c.settimeout(None)
                self.conn = c
                self.send(self.hello())
                if self.want_open is not None:
                    self.send({"t": "raise"})
                    if self.want_open:
                        self.send({"t": "popup", "key": self.want_open})
                    self.want_open = None
                    if vitals is not None:
                        vitals.touch()
                self.read_loop(c)
            except Exception:
                pass
            finally:
                if self.conn is c:
                    self.conn = None
                    self.visible = False
                try:
                    c.close()
                except Exception:
                    pass

    def send(self, obj):
        c = self.conn
        if c is None:
            return
        try:
            c.sendall((json.dumps(obj, default=str) + "\n").encode("utf-8"))
        except Exception:
            pass

    def hello(self):
        return {"t": "hello", "version": APP_VERSION, "user": USER_NAME,
                "voices": list(VOICE_STYLES), "modes": list(MODES),
                "profiles": ["normal", "study", "coding", "gaming", "night"],
                "orb_styles": list(ORB_STYLES),
                "logos": [[label, rel] for label, rel in list_logos()],
                "logo": settings.get("logo_file") or ORB_IMAGE,
                "settings": {
                    "headphones": bool(settings.get("headphones", HEADPHONES_MODE)),
                    "voice_lock": bool(lock_enabled()),
                    "voice_speed": float(settings.get("voice_speed", 1.0)),
                    "mode": settings.get("mode", "normal"),
                    "profile": settings.get("profile", "normal"),
                    "voice_style": current_style(),
                    "orb_style": settings.get("orb_style", ORB_STYLE),
                    "orb_size": int(settings.get("orb_size", ORB_SIZE)),
                    "hud_on_start": bool(settings.get("hud_on_start", True)),
                    "hud_on_unlock": bool(settings.get("hud_on_unlock", True)),
                    "sync_theme": bool(settings.get("sync_theme", True)),
                    "startup_fx": bool(settings.get("startup_fx", False)),
                    "startup_scene": settings.get("startup_scene", "Diagnostics"),
                    "screen_fx": settings.get("screen_fx", "Random"),
                    **orb_cfg()},
                "screen_fx_list": ["Random"] + SCREEN_FX + ["Off"]}

    def read_loop(self, c):
        buf = b""
        while True:
            data = c.recv(65536)
            if not data:
                return
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if line.strip():
                    try:
                        self.handle(json.loads(line.decode("utf-8", "replace")))
                    except Exception:
                        log_problem("a message from the deck")

    SETTABLE = {"headphones", "voice_lock", "voice_speed", "mode",
                "voice_style", "hud_on_start", "hud_on_unlock",
                "deck_theme", "sync_theme", "startup_fx", "startup_scene",
                "screen_fx"} | set(ORB_CFG_DEFAULTS)

    def handle(self, m):
        t = m.get("t")
        if t == "vis":
            self.visible = bool(m.get("v"))
            if self.visible and vitals is not None:
                vitals.touch()
                self.send(self.hello())     # fresh settings and emblem list
            if not self.visible:
                self.last_close = time.time()
        elif t == "set":
            k, v = m.get("k"), m.get("v")
            if k in self.SETTABLE:
                save_setting(k, v)
            elif k == "profile" and v in ("normal", "study", "coding",
                                           "gaming", "night"):
                apply_work_profile(v)
                self.send(self.hello())       # the pickers show the new values
            elif k == "orb_style" and v in ORB_STYLES:
                orb_cmds.put(("style", v))
            elif k == "orb_size":
                orb_cmds.put(("size_to", int(v)))
        elif t == "orbready":
            orb_pub["ready"] = True
        elif t == "orb":
            cmd = m.get("cmd") or []
            if cmd and cmd[0] == "visible":
                orb_cmds.put(("visible", bool(cmd[1])))
            elif cmd and cmd[0] == "pos":
                orb_cmds.put(("pos", int(cmd[1]), int(cmd[2])))
            elif cmd and cmd[0] == "size":
                orb_cmds.put(("size", int(cmd[1])))
        elif t == "typed":
            text = str(m.get("text", "")).strip()
            if text:
                log_event("typed", text)
                typed_queue.put((text, bool(m.get("speak", True))))
        elif t == "act":
            a = m.get("a")
            if a == "wake":
                wake_queue.put("wake")
            elif a == "stop":
                stop_speaking()
            elif a == "mute":
                toggle_mute_state()
                apply_mute_icon()
            elif a == "screenshot":
                typed_queue.put(("take a screenshot", True))
            elif a == "taskmgr":
                subprocess.Popen(["taskmgr"])
            elif a == "lockpc":
                ctypes.windll.user32.LockWorkStation()
            elif a == "panel":
                orb_cmds.put(("panel",))
            elif a == "intro":
                name = m.get("name")
                orb_cmds.put(("assemble", name if name and name != "Random" else None))
            elif a == "logo":
                rel = m.get("rel")
                if rel in [r for _, r in list_logos()]:
                    save_setting("logo_file", rel)
                    orb_cmds.put(("logo",))
                    threading.Thread(target=refresh_tray_icon,
                                     daemon=True).start()

    # ---- live data
    def snapshot(self):
        v = vitals
        vit = {}
        if v is not None:
            with v.lock:
                now = dict(v.now)
                now["cores"] = list(v.cores)
                vit = {"now": now, "gpu": dict(v.gpu), "drives": list(v.drives),
                       "procs": list(v.procs), "net": dict(v.net),
                       "static": dict(v.static),
                       "h": {k: list(d) for k, d in v.h.items()}}
        use = {}
        try:
            sm = usage.summary()
            use = {"sum": {k: x for k, x in sm.items()
                           if k not in ("events", "hours")},
                   "week": usage.week(), "apps1": usage.top_apps(1),
                   "apps7": usage.top_apps(7),
                   "timeline": build_timeline(sm["events"], time.time())}
        except Exception:
            pass
        try:
            mem = memory_stats()
        except Exception:
            mem = {}
        return {"t": "snap", "vit": vit, "use": use, "mem": mem,
                "st": {"muted": bool(state["muted"]),
                       "lock": bool(lock_enabled()),
                       "mode": settings.get("mode", "normal"),
                       "headphones": bool(settings.get("headphones", False))},
                "now": time.time()}

    def snap_loop(self):
        while True:
            time.sleep(0.5)
            if self.conn is not None and self.visible:
                try:
                    if vitals is not None:
                        vitals.touch()
                    self.send(self.snapshot())
                except Exception:
                    log_problem("a deck snapshot")

    def orb_loop(self):
        """Feeds the Qt orb: mode, voice level, position, colour."""
        last_ping = last_cfg = 0.0
        while True:
            time.sleep(0.033)
            if time.time() - last_cfg > 1.0 and self.alive():
                last_cfg = time.time()
                try:
                    self.send(dict(orb_cfg(), t="ocfg"))
                except Exception:
                    pass
            if time.time() - last_ping > 2.0 and self.alive():
                last_ping = time.time()
                self.send({"t": "ping"})
            if not (orb_pub["ready"] and self.sub_ready()):
                continue
            try:
                mode = orb_state["mode"]
                self.send({"t": "o", "m": mode,
                           "l": round(float(orb_state.get("level", 0.0)), 3),
                           "c": orb_color(mode),
                           "v": orb_pub["vis"], "s": orb_pub["size"],
                           "x": orb_pub["x"], "y": orb_pub["y"],
                           "st": orb_pub["style"],
                           "lg": settings.get("logo_file") or ORB_IMAGE,
                           "a": float(settings.get("orb_opacity", 1.0))})
            except Exception:
                pass

    def event_loop(self):
        q = queue.Queue()
        chat_listeners.append(q)
        while True:
            kind, text = q.get()
            if self.conn is not None:
                self.send({"t": "event", "kind": kind, "text": text})



def hud_command(t, words):
    if any(p in t for p in ("open dashboard", "show dashboard",
                            "open the dashboard", "show the dashboard",
                            "open hud", "show hud", "command deck",
                            "show my stats", "show system stats",
                            "open system dashboard", "show vitals",
                            "show laptop vitals")):
        orb_cmds.put(("hud", "open", None))
        return "Opening the command deck."
    if any(p in t for p in ("screen time", "usage stats",
                            "app usage", "show my usage")) and any(
            w in words for w in ("show", "open", "display")):
        orb_cmds.put(("hud", "open", "screen"))
        return "Here's your screen time."
    if any(p in t for p in ("close dashboard", "hide dashboard",
                            "close the dashboard", "close hud",
                            "exit dashboard", "close command deck")):
        orb_cmds.put(("hud", "close", None))
        return "Dashboard closed."
    if any(p in t for p in ("how long have i been", "how long was i on",
                            "how much screen time", "my screen time",
                            "how long is my laptop been", "how long was my "
                            "laptop locked", "how long has my laptop been "
                            "locked", "how long have i used")):
        if usage is None:
            return "I'm not tracking screen time yet."
        s = usage.summary()
        parts = ["You've been on your laptop for %s today, %s of it "
                 "actively." % (fmt_dur(s["unlocked"]), fmt_dur(s["active"]))]
        if s["locked"] > 60:
            parts.append("It was locked for %s." % fmt_dur(s["locked"]))
        top = usage.top_apps(1, 1)
        if top and top[0][0] != "Other":
            parts.append("Most of your time went to %s." % top[0][0])
        return parts
    if any(p in t for p in ("cpu temperature", "gpu temperature",
                            "how hot is my", "laptop temperature",
                            "how hot is the laptop", "cpu temp", "gpu temp",
                            "temperature of my laptop")):
        if vitals is None:
            return "I can't read the sensors right now."
        vitals.touch()
        for _ in range(6):
            time.sleep(1.0)
            if vitals.now.get("ctemp") is not None or _finite(
                    vitals.gpu.get("temp")):
                break
        ct, gt = vitals.now.get("ctemp"), vitals.gpu.get("temp")
        bits = []
        if ct is not None:
            bits.append("The processor is at %d degrees." % round(ct))
        if _finite(gt):
            bits.append("The graphics card is at %d degrees." % round(gt))
        return bits or ("I can't read a temperature sensor on this laptop. "
                        "LibreHardwareMonitor running in the background "
                        "would fix that.")
    return None


# ======================== start up and main loop ========================
def handle_reply(reply, command):
    if reply is _TIMEOUT:
        say("That is taking longer than expected, " + USER_NAME
            + ". Please try again in a moment.")
    elif reply is None:
        set_orb("thinking")
        show_subtitle("...")
        say_stream(ask_brain(command))
    elif isinstance(reply, tuple):
        kind = reply[0]
        if kind == "research":
            answer_research(reply[1], reply[2])
        elif kind == "ask":
            answer_ask(reply[1], reply[2], reply[3])
        elif kind == "screen":
            answer_screen(reply[1])
        elif kind == "enroll":
            enroll_voice()
        elif kind == "codered":
            code_red()
        elif kind == "confirm":
            if confirm(reply[2]):
                run_action(reply[1])
            else:
                say("Cancelled.")
    elif isinstance(reply, list):
        for sentence in reply:
            say(sentence)
    else:
        say(reply)


def brain_error_detail(error):
    """What the AI server actually said was wrong (short)."""
    try:
        body = error.read().decode("utf-8", errors="replace")
    except Exception:
        body = ""
    return (body or str(error)).strip()[:300]


def process_command(command):
    """Run one command, spoken or typed. Returns False when the chat ends."""
    command = expand_phrase(command)
    try:
        memory_observe(command)
    except Exception as error:
        print("Memory note skipped:", error)
    if (ends_with_phrase(command, SHUTDOWN_PHRASES, 3)
            and not any(w in command.split() for w in PC_WORDS)):
        say(farewell())
        wait_speech()
        quit_all()
    if is_end(command):
        say(farewell())
        wait_speech()
        return False
    reply_epoch["n"] = stop_epoch["n"]   # a later stop cancels THIS reply
    working["on"] = True
    try:
        reply = run_with_timeout(do_command, (command,), 45)
        handle_reply(reply, command)
    except urllib.error.HTTPError as error:
        if history and history[-1]["role"] == "user":
            history.pop()
        detail = brain_error_detail(error)
        print("Brain error %s: %s" % (error.code, detail))   # the real reason
        if error.code == 404:
            say("My brain model is missing. Please run ollama pull "
                + OLLAMA_MODEL)
        elif "memory" in detail.lower():
            say("My offline brain ran out of memory, %s. Close a few apps "
                "and ask me again." % USER_NAME)
        else:
            say("My brain hit a snag. Please try that again.")
    except urllib.error.URLError as error:
        if history and history[-1]["role"] == "user":
            history.pop()
        print("Brain connection error:", error)
        say("My offline brain isn't answering, %s. I tried to wake it, "
            "so please give it a moment and ask again." % USER_NAME)
    except Exception as error:
        print("Something went wrong:", repr(error))
        say("Sorry, something went wrong.")
    wait_speech()
    working["on"] = False
    return True


if __name__ == "__main__":
    if "--make-shortcut" in sys.argv:
        load_settings()
        ensure_logo_pack()
        for kind, where in (("Desktop", "the desktop"),
                            ("Programs", "the Start menu")):
            try:
                create_shortcut(kind)
                print("Optimus icon added to %s." % where)
            except Exception as error:
                print("Couldn't add the icon to %s: %s" % (where, error))
        sys.exit(0)
    if "--import-logos" in sys.argv:
        load_settings()
        try:
            picture = sys.argv[sys.argv.index("--import-logos") + 1]
            found = split_logo_sheet(picture)
            print("Imported %d logos: %s" % (len(found), ", ".join(
                label for label, rel in found)))
        except Exception as error:
            print("Couldn't import the logo sheet:", error)
        sys.exit(0)
    if "--memory" in sys.argv:
        memory_cli(sys.argv[sys.argv.index("--memory") + 1:])
        sys.exit(0)
    if "--setup-email" in sys.argv:
        setup_email()
        sys.exit(0)
    if "--store-secrets" in sys.argv:
        store_secrets()
        sys.exit(0)
    if "--latency" in sys.argv:
        latency_report()
        sys.exit(0)
    if "--voice-test" in sys.argv:
        import wave
        load_settings()
        print("Loading the voice...")
        tts = load_kokoro()
        style = current_style()
        voice, vlang, vspeed = VOICE_STYLES[style]
        vspeed *= float(settings.get("voice_speed", 1.0))
        lines = ["Good evening. All systems are running smoothly.",
                 "The weather outside is clear, and the temperature is a "
                 "comfortable twenty six degrees.",
                 "Let me know if there is anything else you need."]
        pieces, rate_ = [], 24000
        total_time = total_audio = 0.0
        for line in lines:
            started = time.time()
            samples_, rate_ = tts.create(line, voice=resolve_voice(voice),
                                         speed=vspeed, lang=vlang)
            took = time.time() - started
            samples_ = tidy_clip(samples_, rate_)
            total_time += took
            total_audio += len(samples_) / float(rate_)
            pieces.append(samples_)
            pieces.append(np.zeros(int(rate_ * 0.2), dtype=np.float32))
        everything = np.concatenate(pieces)
        path = os.path.join(BASE_DIR, "voice_test.wav")
        with wave.open(path, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate_)
            f.writeframes((np.clip(everything, -1, 1) * 32767).astype(
                "<i2").tobytes())
        print("Voice: %s" % VOICE_PACKS[style][4])
        print("Making the voice took %.1f s for %.1f s of speech "
              "(%.2f x; below 1.0 is fast enough)." % (
                  total_time, total_audio, total_time / max(total_audio, 0.1)))
        print("Saved the clean sound to:", path)
        print("Now playing it through the live speaker path...")
        player.add(everything, rate_)
        player.wait_idle()
        time.sleep(0.8)
        print("Done. Audio output used:", player.api)
        print("If voice_test.wav sounds clean in Windows Media Player but the "
              "live playback flickered, the problem is the audio device "
              "(see the tips). If voice_test.wav itself flickers, tell me the "
              "'x' number above.")
        sys.exit(0)
    threading.excepthook = lambda a: log_problem(
        "background task " + str(getattr(a.thread, "name", "")),
        (a.exc_type, a.exc_value, a.exc_traceback))
    if already_running():
        if not tell_running_copy():
            show_message("Optimus looks like it is already running, but it "
                         "is not answering.\n\nRight-click its tray icon "
                         "(near the clock) and choose Quit, or end "
                         "'pythonw.exe' / 'python.exe' in Task Manager, then "
                         "start Optimus again.")
        sys.exit(0)
    stop_other_copies()         # an older Optimus must not keep running
    load_settings()
    ensure_logo_pack()
    threading.Thread(target=refresh_shortcuts, daemon=True).start()
    threading.Thread(target=ipc_server, daemon=True).start()
    threading.Thread(target=hotkey_loop, daemon=True).start()
    threading.Thread(target=overlay_loop, daemon=True).start()
    threading.Thread(target=ensure_logo_pack, daemon=True).start()
    start_memory()
    start_vitals(on_unlock=lambda: orb_cmds.put(("hud", "unlock", None)))
    start_tray()

    try:       # the voice is time-critical: keep Optimus ahead of background apps
        import psutil
        psutil.Process().nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass
    try:       # 1 ms timer ticks: steadier audio hand-over
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:
        pass
    print("Loading the voice...")
    try:
        tts = load_kokoro()
        STARTUP["tts"] = True
    except Exception as error:
        STARTUP["tts"] = False
        print("Natural voice unavailable, using the basic voice:", error)
    threading.Thread(target=synth_worker, daemon=True).start()
    threading.Thread(target=play_worker, daemon=True).start()
    threading.Thread(target=interrupt_watcher, daemon=True).start()
    say(greeting())  # plays while the rest of Optimus loads

    print("Loading the ears...")
    model = load_whisper()
    STARTUP["stt"] = True
    if WAKE_MODEL:
        try:
            wake_model = WhisperModel(WAKE_MODEL, device="cpu",
                                      compute_type="int8")
        except Exception as error:
            print("Quick wake model unavailable:", error)
    load_speaker()

    print("Finding your apps...")
    APPS = load_apps()
    load_cache()
    load_alarms()
    load_shots()
    threading.Thread(target=refresh_index, daemon=True).start()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    threading.Thread(target=warm_up, daemon=True).start()
    threading.Thread(target=news_loop, daemon=True).start()
    load_plugins()
    threading.Thread(target=summary_loop, daemon=True).start()
    threading.Thread(target=briefing_loop, daemon=True).start()
    threading.Thread(target=nudge_loop, daemon=True).start()
    threading.Thread(target=ollama_watchdog, daemon=True).start()
    threading.Thread(target=battery_loop, daemon=True).start()
    threading.Thread(target=telegram_loop, daemon=True).start()

    wait_speech()
    select_microphone()
    print("Waiting for the microphone...")
    wait_for_microphone()
    print("Stay quiet for a moment...")
    THRESHOLD = MIC_THRESHOLD or calibrate()
    print("Mic sensitivity:", round(THRESHOLD, 4))

    if (speaker["extractor"] is not None and speaker["print"] is None
            and not settings.get("lock_hint_given")):
        save_setting("lock_hint_given", True)
        say("When you're ready, say: learn my voice, and I'll answer only "
            "to you.")
        wait_speech()
    today = datetime.now().strftime("%Y-%m-%d")
    if (AUTO_BRIEFING and 5 <= datetime.now().hour < 12
            and settings.get("last_briefing") != today):
        lines = run_with_timeout(briefing_lines, (), 45)
        if isinstance(lines, list):
            for line in lines:
                say(line)
            wait_speech()

    active = True  # the greeting asked a question, so listen for the answer
    last_reject = 0.0
    force_listen = False
    while True:
        process_announcements()
        if not wake_queue.empty():
            while True:
                try:
                    wake_queue.get_nowait()
                except queue.Empty:
                    break
            state["muted"] = False
            stop_speaking()
            say("Yes, " + USER_NAME + "?")
            wait_speech()
            active = True
            force_listen = True
            continue
        if not typed_queue.empty():
            # a command typed in the control panel: same path as your voice
            try:
                typed_text, typed_speak = typed_queue.get_nowait()
            except queue.Empty:
                typed_text, typed_speak = "", True
            typed_command = typed_to_command(typed_text)
            if typed_command:
                stop_speaking()
                state["quiet"] = (not typed_speak) or state["muted"]
                try:
                    active = process_command(typed_command)
                finally:
                    state["quiet"] = False
            continue
        if state["muted"]:
            set_orb("muted")
            active = False
            time.sleep(0.3)
            continue
        ptt_down = ptt_pressed()
        if state["ptt_only"] and not ptt_down and not force_listen:
            set_orb("idle")
            time.sleep(0.1)
            continue
        force_listen = False
        set_orb("idle")
        try:
            if ptt_down:
                audio = record_while_key(ptt_vk())
            else:
                audio = record_until_silence(
                    wait_seconds=(FOLLOWUP_SECONDS
                                  if active and not dictation["on"]
                                  else None),
                    interrupt=lambda: (not announce_queue.empty()
                                       or not wake_queue.empty()
                                       or not typed_queue.empty()
                                       or state["muted"]
                                       or state["ptt_only"]
                                       or ptt_pressed()))
        except Exception as error:
            print("Microphone problem:", error)
            try:
                sd._terminate()
                sd._initialize()
            except Exception:
                pass
            time.sleep(3)
            continue
        if audio is None:
            if not ptt_down:
                active = False
            continue
        direct = ptt_down or active or dictation["on"]
        lat["t0"] = time.time()
        if not direct and len(audio) < SAMPLE_RATE * 0.3:
            lat["t0"] = None
            continue          # too short to hold the wake word: skip Whisper
        if not direct and wake_model is not None:
            quick, _ = transcribe(wake_model, audio, prompt="Optimus.",
                                  beam=1, strict=False)
            if find_wake_word(quick.split()) == -1:
                continue
        if not speaker_ok(audio):
            if not direct and time.time() - last_reject > 20:
                last_reject = time.time()
                say("Voice not recognised.")
                wait_speech()
            continue
        set_orb("thinking")
        text, raw = transcribe(model, audio)
        lat["stt"] = time.time() - (lat["t0"] or time.time())
        if not text:
            lat["t0"] = None
            continue
        print("Heard:", text)
        log_event("heard", text)
        if dictation["on"]:
            handle_dictation(raw, text)
            continue
        words = text.split()
        i = find_wake_word(words)
        if i != -1:
            words = words[:i] + words[i + 1:]
        elif not direct:
            continue
        command = " ".join(words)
        if not command:
            say("Yes, " + USER_NAME + "?")
            wait_speech()
            active = True
            continue
        active = process_command(command)
