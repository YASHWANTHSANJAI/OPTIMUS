import json
import os
import re
import sys
import tempfile
import threading
import time
import http.server
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from helpers import ROOT, load_block  # noqa: E402


def test_everything_compiles():
    import py_compile
    for name in ("optimus.py", "optimus_deck.py"):
        py_compile.compile(os.path.join(ROOT, name), doraise=True)


def test_split_stream_speaks_the_first_clause_early():
    ns = load_block("def split_stream", "def local_chunks", re=re)
    text = "Today the weather in Madurai is warm, with a light wind from the east. Bring water."
    chunks = (text[i:i + 6] for i in range(0, len(text), 6))
    out = list(ns["split_stream"](chunks, []))
    assert out[0] == "Today the weather in Madurai is warm,"
    assert out[-1] == "Bring water."


def test_work_profiles_switch_and_restore():
    settings = {"theme": "Cyan", "voice_style": "jarvis", "mode": "normal"}
    ns = load_block("WORK_PROFILES = {", "def morning_briefing", re=re, time=time,
                    settings=settings, orb_state={}, USER_NAME="sir",
                    save_setting=settings.__setitem__)
    assert "Gaming mode on" in ns["profile_command"]("switch to gaming mode", [])
    assert settings["mode"] == "gaming" and settings["profile"] == "gaming"
    ns["profile_command"]("exit gaming mode", [])
    assert settings["theme"] == "Cyan" and settings["mode"] == "normal"
    assert ns["profile_command"]("what time is it", []) is None


def test_router_keeps_easy_chat_local_and_hard_questions_online():
    settings = {}
    ns = load_block("HARD_CUES =", "def ask_brain", settings=settings)
    assert ns["brain_prefers_local"]("tell me a joke", "")
    assert not ns["brain_prefers_local"]("explain how a transformer works", "")
    settings["brain_route"] = "online"
    assert not ns["brain_prefers_local"]("hi", "")


def make_tools_ns(tmp, facts=None, turns=None, ics=""):
    store = {"facts": facts or [], "turns": turns or []}
    settings = {}
    return load_block(
        "# ======================== plugins, tools, memory index", "def quick_reply(t, words):",
        re=re, time=time, os=os, json=json, datetime=datetime, timedelta=timedelta,
        timezone=timezone, urllib=urllib, threading=threading, BASE_DIR=tmp,
        settings=settings, USER_NAME="sir", TODO_FILE=os.path.join(tmp, "todo.json"),
        FACTS_FILE=os.path.join(tmp, "facts.json"), mem_lock=threading.RLock(),
        load_json=lambda p, d: json.load(open(p)) if os.path.exists(p) else d,
        save_json=lambda p, d: json.dump(d, open(p, "w")),
        load_facts=lambda: store["facts"], load_turns=lambda: store["turns"],
        _atomic_save=lambda p, d: None,
        _keywords=lambda t: set(re.findall(r"[a-z]{4,}", (t or "").lower())),
        secret_get=lambda n, p=None: "pw", key_text=lambda: "k",
        weather_report=lambda c, t: "Sunny.", add_alarm=lambda *a: None,
        save_setting=settings.__setitem__, http_get=lambda url, timeout=8: ics,
        online_ready=lambda: False, ONLINE_MODEL="m", stream_anthropic=None,
        local_chunks=None, load_settings=lambda: None)


def test_plugins_load_and_answer(tmp_path):
    ns = make_tools_ns(str(tmp_path))
    ns["PLUGIN_DIR"] = os.path.join(ROOT, "plugins")
    ns["load_plugins"]()
    names = [m.NAME for m in ns["plugins"]]
    assert "dice" in names and "unit_convert" in names
    assert "6.21 miles" in ns["plugin_command"]("convert 10 kilometers to miles", [])
    assert "convert_units" in [t["name"] for t in ns["all_tools"]()]


def test_calendar_reads_events_and_recurring_rules(tmp_path):
    now = datetime.now()
    soon = (now + timedelta(hours=2)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:%s\nSUMMARY:VLSI lab\\, block B\nEND:VEVENT\n"
           "BEGIN:VEVENT\nDTSTART:20250101T040000Z\nRRULE:FREQ=DAILY\nSUMMARY:Standup\nEND:VEVENT\n"
           "END:VCALENDAR\n" % soon)
    ns = make_tools_ns(str(tmp_path), ics=ics)
    ns["settings"]["calendar_ics"] = "http://example/cal.ics"
    text = ns["calendar_summary"]("today")
    assert "VLSI lab, block B" in text and "Standup" in text
    ns["settings"].pop("calendar_ics")
    ns["secret_get"] = lambda n, p=None: ""
    assert "isn't connected" in ns["calendar_summary"]("today")


def test_memory_search_ranks_by_meaning_words(tmp_path):
    facts = [{"f": "my exam is on 5 January", "t": 1.0}, {"f": "I like green tea", "t": 2.0}]
    ns = make_tools_ns(str(tmp_path), facts=facts)
    assert ns["memory_rank"]("when is my exam") == [("fact", 0)]


def test_tools_change_state(tmp_path):
    ns = make_tools_ns(str(tmp_path))
    ns["run_tool"]("add_todo", {"item": "buy cable"})
    assert "buy cable" in ns["run_tool"]("read_todo", {})
    assert ns["run_tool"]("nope", {}) == "Unknown tool."
    assert "between" in ns["run_tool"]("set_timer", {"minutes": 99999})


def sse(*events):
    return "".join("data: %s\n\n" % json.dumps(e) for e in events).encode()


def test_tool_calling_loop_with_a_fake_claude(tmp_path):
    ns = make_tools_ns(str(tmp_path))
    turn, seen = [0], []

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()
            if turn[0] == 0:
                self.wfile.write(sse(
                    {"type": "content_block_start", "content_block": {"type": "tool_use", "id": "t1", "name": "add_todo"}},
                    {"type": "content_block_delta", "delta": {"type": "input_json_delta", "partial_json": '{"item": "call mom"}'}},
                    {"type": "content_block_stop"},
                    {"type": "message_delta", "delta": {"stop_reason": "tool_use"}}))
            else:
                self.wfile.write(sse(
                    {"type": "content_block_start", "content_block": {"type": "text"}},
                    {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Done."}},
                    {"type": "content_block_stop"},
                    {"type": "message_delta", "delta": {"stop_reason": "end_turn"}}))
            turn[0] += 1

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    ns["ANTHROPIC_URL"] = "http://127.0.0.1:%d/v1" % server.server_port
    out = "".join(ns["stream_with_tools"](
        {"model": "m", "max_tokens": 50, "stream": True, "system": "s",
         "messages": [{"role": "user", "content": "add call mom"}]}))
    server.shutdown()
    assert "Done." in out
    assert "call mom" in ns["run_tool"]("read_todo", {})
    assert [m["role"] for m in seen[1]["messages"]] == ["user", "assistant", "user"]
