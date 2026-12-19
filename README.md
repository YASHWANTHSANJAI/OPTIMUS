<div align="center">

# OPTIMUS

**A Windows voice assistant with a fully customisable Qt "Command Deck" dashboard.**

Local speech recognition · natural voices · long-term memory · live laptop vitals · screen-time analytics

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0b0f14?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-0b0f14?style=flat-square)
![Runs locally](https://img.shields.io/badge/runs-locally-0b0f14?style=flat-square)
![Licence](https://img.shields.io/badge/licence-MIT-0b0f14?style=flat-square)

<img src="docs/dashboard.png" alt="Optimus Command Deck" width="100%">

<sub>The Command Deck (sample data). Colours, fonts, backgrounds, panel frames and the centre core all change live.</sub>

</div>

---

<p align="center"><img src="docs/demo.gif" alt="Optimus start-up animation and Command Deck" width="720"></p>

## At a glance

| | |
|---|---|
| 🎙️ **Voice** | Say "Optimus", ask anything. Speech-to-text and voices run on your own PC. |
| 🧠 **Memory** | Remembers what you told it yesterday, after restarts. Learns lasting facts about you. |
| 🖥️ **Command Deck** | Windowed or fullscreen HUD: radar, pie charts, segmented gauges, graphs for CPU, GPU, RAM, temperatures, network, disk, screen time, apps. |
| 🎨 **Style Studio** | 26 themes + custom colours, 10 backgrounds (or your own image), 6 frame styles, 8 centre cores, any installed font plus 27 bundled. |
| ⌨️ **All in one window** | Console, voice, orb and settings pages next to the dashboard. |
| 🔒 **Private** | Nothing leaves your laptop unless you add an API key or ask for the weather or news. |
| ⚡ **Smooth** | Cached layers, anti-aliased Qt painting, its own process, 30 or 60 fps. |

---

## The Command Deck

Panels on both sides, a ring of ten sectors in the middle. Hover for values, **click any panel or sector** for a detail view with facts and history.

<table>
<tr>
<td width="50%"><img src="docs/detail-processor.png" alt="Processor detail"><br><sub><b>Processor</b> · load, per-core bars, clock, history</sub></td>
<td width="50%"><img src="docs/detail-apps.png" alt="App usage detail"><br><sub><b>App usage</b> · pie chart and per-app time</sub></td>
</tr>
</table>

### Start-up system scan
On start-up Optimus checks eight parts of your PC one by one (processor, memory, graphics, storage, network, audio, voice engine, brain), then shows **ALL SYSTEMS NOMINAL**. If something is wrong it says how many parts need attention. It always uses your Command Deck colours.

### Orb & Effects (Ctrl+6)
Every orb setting (orbit sparks, comet tails, voice waves, rings, dust/stars/embers, logo spin, bounce, opacity), the start-up animation choice with previews, and on/off switches for the deck's own animations.

<img src="docs/effects.png" alt="Orb and Effects page" width="100%">

### Style Studio (Ctrl+S)

<img src="docs/style-studio.png" alt="Style Studio" width="100%">

| Setting | Options |
|---|---|
| Colour theme | 26 themes, or **Custom** (any two colours) |
| Background | Blueprint grid, Theme gradient, Radial glow, Circuit, Hex lattice, Starfield, Aurora blobs, Scanlines, Deep black, **your own image** |
| Fonts | Any installed font for text, numbers and code, plus 27 bundled fonts; text size 80 – 140% |
| Panel frames | Tech frame, Chamfer, Box, Glass, Brackets, Minimal |
| Centre core | Segmented, Optimus, Reactor, Radar, Orbit, Pulse, Readout, Minimal |
| Effects | Line weight, glow, panel fill, animation speed, ring segments |
| Layout | Left / right columns, top ruler, edge rulers, fullscreen / maximised / windowed |

<img src="docs/themes.png" alt="Six example looks" width="100%">

<sub>Six combinations of the options above (sample data).</sub>

<img src="docs/cores.png" alt="The eight centre cores" width="100%">

<sub>The eight centre cores.</sub>

<table>
<tr>
<td width="50%"><img src="docs/console.png" alt="Console page"></td>
<td width="50%"><img src="docs/voice-orb.png" alt="Voice and orb page"></td>
</tr>
</table>

<img src="docs/settings.png" alt="Settings and subtitle customisation" width="100%">

<sub>Settings: fully customisable subtitles (font, size, colour, effect, position, animation).</sub>

<img src="docs/orb.png" alt="The floating orb in four states" width="100%">

<sub>The floating orb: idle, listening, thinking and speaking.</sub>

<img src="docs/startup-intro.png" alt="Start-up system scan" width="100%">

<sub>The start-up "All systems nominal" animation (three moments).</sub>

---

## How it works

```mermaid
flowchart LR
    MIC([Microphone]) --> VAD[Voice detection]
    VAD --> STT[faster-whisper<br/>speech to text]
    STT --> LOCK{Voice lock<br/>optional}
    LOCK --> ROUTER[Command router]
    ROUTER -->|built-in skills| SKILLS[Time · apps · files · timers<br/>screenshots · media · system]
    ROUTER -->|otherwise| BRAIN[Brain<br/>Ollama local or Claude online]
    MEM[(Long-term memory)] <--> BRAIN
    SKILLS --> TTS[Kokoro<br/>text to speech]
    BRAIN --> TTS
    TTS --> SPK([Speakers])
    TTS -.audio level.-> UI[Orb · Command Deck]
```

The assistant is `optimus.py`. The interface is a separate Qt program, `optimus_deck.py`, started by the assistant and connected over a local socket, so its animation never competes with the voice. If PySide6 is missing, Optimus falls back to its older built-in dashboard.

---

## Features

<details open>
<summary><b>Voice and brain</b></summary>

- Wake word ("Optimus") or a hold-to-talk key; stop it mid-sentence by tapping the talk key
- Local speech recognition (faster-whisper), natural voices (Kokoro, 36 voice packs plus blends, gapless streaming playback)
- Optional **voice lock**: only your voice is accepted (sherpa-onnx speaker model)
- Local AI through Ollama, or the online brain with Claude (add an API key file)
- Skills: time, weather, timers and alarms, to-do list, notes, screenshots + "what's on my screen?" (OCR), battery and system status, opening apps and files, media and volume control, web search and news
</details>

<details open>
<summary><b>Long-term memory</b></summary>

- Every chat is saved on your own PC, so Optimus remembers what you said yesterday, after restarts and new days
- Learns lasting facts about you (studies, plans, deadlines, preferences) and uses them in answers
- Ask "what did I tell you yesterday?" or "what do you remember about me?"; say "forget everything" to wipe it
</details>

<details>
<summary><b>Floating orb, emblems and effects</b></summary>

- Always-on-top logo orb (smooth 60 fps, drawn by the Qt interface) you can drag and resize; reacts to idle, listening, thinking, speaking and muted
- Voice waves, orbit sparks, particles, ripples; 14 colour themes, a drifting Spectrum theme and Custom colours
- Use your own PNG/JPG emblem, or import a whole sheet of logos and it cuts them apart automatically
- Cinematic full-screen start-up / "Assemble" scenes in your orb colours (smooth, anti-aliased)
- Customisable subtitles: font, size, colour, outline/glow/box effects, position and animation (Settings page)
- Emblems page to pick the orb and tray logo
- Optional pointer and trail effects
</details>

<details>
<summary><b>Control panel, hotkeys and automation</b></summary>

- Classic control panel pages: Console, Emblems, Orb, Cursor, Voice, Hotkeys, Presets, Settings (the new Command Deck also has Console, Voice & Orb and Settings pages)
- Global hotkeys, custom missions (a key combination runs any command), custom phrases, one-click presets
- Desktop, Start menu and startup shortcuts from inside the panel
- Launching it a second time simply opens the running copy
</details>

---

## Quick start

**Requirements:** Windows 10/11 · Python 3.10+ (tick "Add Python to PATH") · microphone and speakers · about 3 GB free for models · optional NVIDIA GPU · optional [Ollama](https://ollama.com)

```bash
git clone https://github.com/YASHWANTHSANJAI/OPTIMUS.git
cd OPTIMUS
pip install -r requirements.txt
python optimus.py
```

1. Download the voice files `kokoro-v1.0.onnx` (or the smaller `kokoro-v1.0.int8.onnx`) and `voices-v1.0.bin` from the kokoro-onnx releases page and put them next to `optimus.py`
2. *(Optional)* Local brain: install Ollama, then `ollama pull llama3.2`
3. *(Optional)* Voice lock: put a speaker model named `speaker_model.onnx` next to the program and enrol your voice
4. The first start downloads the speech model, so give it a minute. The Command Deck opens, then say **"Optimus, what time is it?"**

Preview the interface alone with sample data: `python optimus_deck.py --demo`

| Command line option | What it does |
|---|---|
| `--panel` | Opens the classic control panel on start |
| `--make-shortcut` | Adds Desktop and Start menu shortcuts, then exits |
| `--import-logos "<path>"` | Cuts a sheet of logos into separate emblems, then exits |
| `--latency` | Prints median and p90 timings from `latency_log.csv` |
| `--memory` | Lists what Optimus remembers (`--memory delete 3`, `--memory add "text"`) |
| `--store-secrets` | Moves the API key and Telegram files into Windows Credential Manager |
| `--setup-email` | Connects a read-only mailbox (IMAP app password) |
| `--voice-test` | Measures voice speed and writes a test clip |

Keyboard in the deck: `F11` fullscreen · `Ctrl+S` Style Studio · `Ctrl+1..4` pages · `Esc` close a detail view.

---

## Modes, briefing and tools

- **Work modes**: say "study mode", "coding mode", "gaming mode" or "night mode" (or pick one on the Voice & Orb page). Each switches theme, voice, answer style and break nudges together; "normal mode" restores your earlier settings
- **Personality**: "be terse", "be playful", "be formal"
- **Morning briefing**: "brief me" gives time, weather, calendar, reminders and your to-do list; it also plays once each morning
- **Break nudges**: a gentle reminder after a long stretch at the laptop (off in gaming and night mode)
- **Calendar and email (read-only)**: put a private iCal link in `settings.json` as `calendar_ics`; run `--setup-email` for unread mail. Nothing is ever written or sent
- **Smart routing**: short chat stays on the local model, harder questions go to Claude when an API key exists (`brain_route`: `auto`, `local` or `online`). The Claude model is the `online_model` setting
- **Tool calling**: with an API key, Claude can call a small set of tools (time, weather, to-do, timers, calendar, unread mail, remember a fact) instead of relying on phrase matching. Turn it off with `"tools": false`
- **Memory**: facts and past chats are searched with SQLite full-text ranking, old days are condensed into short summaries, and `--memory` lets you view, add and delete items

### Plugins

Drop a file into `plugins/`. A plugin has a `NAME`, a `handle(text, words)` function that returns a reply or `None`, and optionally `TOOLS` that Claude can call. See `plugins/dice.py` and `plugins/unit_convert.py`.

### Security notes

- Telegram control only answers the paired chat; five wrong pairing attempts lock pairing for 15 minutes, and every command is logged to `telegram_audit.log`. `/unpair` revokes access
- `--store-secrets` keeps the API key, Telegram token and email password in Windows Credential Manager instead of text files
- Shutdown, restart, sleep and recycle ask for a spoken yes in your voice first

### Latency

Every spoken reply is timed from the end of your speech to the first word. After a few chats run `python optimus.py --latency` to see your own numbers; they depend on your CPU, GPU and models, so none are quoted here.

### Tests

`pip install pytest PySide6-Essentials` then `pytest -q`. Continuous integration runs the same tests on every push.

---

## Try saying


> "Optimus, what's the weather?" · "set a timer for ten minutes" · "take a screenshot" then "what's on my screen?" · "open Chrome" · "volume up" · "remind me to call home at six" · "change your voice to Nova" · "open dashboard" · "how long have I used the screen today?" · "what did I tell you yesterday?"

---

## Hotkeys

| Action | Shortcut | Action | Shortcut |
|---|---|---|---|
| **Open / close the dashboard** | `Ctrl+Alt+D` | Open the control panel | `Ctrl+Alt+O` |
| Wake Optimus | `Ctrl+Alt+W` | Stop speaking | `Ctrl+Alt+S` |
| Mute / unmute | `Ctrl+Alt+M` | Screenshot | `Ctrl+Alt+P` |
| Flying cursor | `Ctrl+Alt+F` | Voice lock on / off | `Ctrl+Alt+L` |
| Assemble animation | `Ctrl+Alt+A` | Hold-to-talk | Right `Ctrl` |

All changeable in the panel.

---

<details>
<summary><b>Optional extras (API key, Telegram)</b></summary>

Create these plain-text files next to `optimus.py`. **Never commit them to Git.** They are already in `.gitignore`.

| File | Purpose |
|---|---|
| `api_key.txt` | Your Claude API key, to use the online brain |
| `telegram_token.txt` | Bot token for remote control by Telegram |
| `telegram_secret.txt` | A pairing secret, so only you can pair your Telegram account |

With Telegram set up you can send `/battery`, `/status`, `/screenshot`, `/lock` and `/say` from your phone.
</details>

<details>
<summary><b>Files Optimus creates</b></summary>

| File / folder | Contents |
|---|---|
| `settings.json` | Your settings, including the dashboard style |
| `memory.json`, `todo.json`, `alarms.json` | Notes, to-dos and alarms |
| `conversation_log.json`, `facts.json` | Saved chats and learned facts (local only) |
| `usage_log.json` | Screen time, locked time and app usage (local only) |
| `voiceprint.npy` | Your enrolled voice for the voice lock |
| `logos/` | Emblem images |
| `optimus.log` | Log output when run without a console |
| `index_cache.json` | Cached index of your files for fast "open X" |
</details>

<details>
<summary><b>Troubleshooting</b></summary>

- **It doesn't hear me:** raise the microphone sensitivity in the Voice page and check Windows' default input device
- **It hears itself:** use headphones and turn on headphones mode
- **Robotic or no voice:** make sure the two Kokoro files are next to `optimus.py`
- **Ollama errors:** start Ollama first and check `ollama list`
- **Dashboard stutters:** keep the laptop plugged in, set Windows power mode to *Best performance*, and in Settings turn on *Show frame rate* to see the real FPS. Choose 30 FPS if needed
- **Old dashboard appears instead of the new one:** run `pip install PySide6-Essentials`. Errors are written to `deck.log`
- **A second copy won't start:** only one copy runs; launching again opens the running one. To restart, right-click the tray icon and choose Quit
- **Anything else:** look at `optimus.log`
</details>

---

## Privacy

- Speech recognition, voices and the default brain run on your computer
- Nothing is sent online unless you add an API key (Claude), turn on Telegram, or ask for something that needs the internet (weather, news)
- Settings, memory, chat history, screen-time data and voiceprint stay in the program folder and are excluded from Git

## Roadmap

- [x] Plugins, tool calling, smart routing, read-only calendar and email
- [x] Tests and continuous integration
- [ ] Split the program into modules (voice, brain, orb, dashboard, hotkeys)
- [ ] Real wake-word engine and echo cancellation
- [ ] Tested one-click installer (`build_windows.bat` is experimental)
- [ ] Automatic model download on first run

## Credits and licence

Built by Yashwanth. Powered by [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Ollama](https://ollama.com), [Pillow](https://python-pillow.org), [pystray](https://github.com/moses-palmer/pystray) and Tkinter. Released under the [MIT licence](LICENSE).

<sub>Personal project, not affiliated with or endorsed by Marvel or Disney. Marvel names and artwork are not included in the public version. Screenshots show sample data. Bundled fonts are under the SIL Open Font License (see `fonts/FONTS-LICENSE.txt`).</sub>
