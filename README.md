# Sentrel

[![Tests](https://github.com/abdulrahmontim/sentrel/actions/workflows/tests.yml/badge.svg)](https://github.com/abdulrahmontim/sentrel/actions/workflows/tests.yml)

**A security camera that recognises what it sees and sends a photo to your phone.**

Sentrel watches a live camera, draws a box around the people and objects it detects, and alerts you when a person, vehicle, bag or animal stays in view. It runs on your own computer and doesn't need a graphics card.

- **Live detection:** the video plays in your browser, with boxes that follow people as they move.
- **Photo alerts:** each alert saves a snapshot, shows it on the page and sends it to Telegram.
- **Fewer false alarms:** something must stay in view for 2 seconds before it counts.
- **Activity log:** see when the camera started, the backend disconnected or an alert fired.

## Motivation

A plain camera records everything and tells you nothing. You either watch it all day or search through hours of video after something has already happened.

Sentrel does the watching for you. It only speaks up when something you care about stays in view, and it sends the photo, so you can tell at a glance whether it matters.

## Quick Start

You need [Git](https://git-scm.com), [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3 and a webcam. These steps are tested on Ubuntu, including under Windows (WSL).

**1. Get the code and install it**

```bash
git clone https://github.com/abdulrahmontim/sentrel.git
cd sentrel/backend
uv sync
cp .env.example .env
```

**2. Start the backend**

```bash
uv run fastapi dev app/main.py --reload-dir app
```

The first start downloads the YOLOv8n model (about 6 MB). Loading it can take half a minute on a slow computer.

**3. Start the page** in a second terminal, from the `sentrel` folder

```bash
python3 -m http.server 5500 --directory frontend
```

**4.** Open <http://localhost:5500>, press **Start** and allow the camera. Stay in view for 2 seconds to see your first alert.

## Usage

### Telegram alerts

1. In Telegram, message [@BotFather](https://t.me/BotFather), send `/newbot` and copy the token it gives you.
2. Put the token in `backend/.env` as `TELEGRAM_BOT_TOKEN`.
3. Open your new bot, press **Start** and send it a message.
4. From the `backend` folder, run this to find your chat ID:

   ```bash
   uv run python -c "import httpx; from app.config import Settings; print([u['message']['chat']['id'] for u in httpx.get(f'https://api.telegram.org/bot{Settings().telegram_bot_token}/getUpdates').json()['result'] if 'message' in u])"
   ```

5. Put the number in `backend/.env` as `TELEGRAM_CHAT_ID`.

Keep the token private: anyone who has it can control your bot. Leave both settings empty to turn Telegram off.

### Settings

These go in `backend/.env`:

| Setting | Default | What it does |
|---|---|---|
| `SMOOTH_PLAYBACK` | `1` | From 0 to 1. Higher is smoother but further behind real life. At 0 the video is choppier, but every box matches its picture exactly |
| `TELEGRAM_BOT_TOKEN` | empty | The token from @BotFather |
| `TELEGRAM_CHAT_ID` | empty | The chat that receives the alerts |

### What triggers an alert

| Alert | Objects |
|---|---|
| Person | person |
| Vehicle | car, truck, motorcycle, bus, bicycle |
| Bag | backpack, handbag, suitcase |
| Animal | dog, cat, cow, sheep, horse |

Each type alerts at most once every 30 seconds. Change the groups in [`threats.py`](backend/app/threats.py).

### Monitoring

Sentrel reports how it is doing at `/metrics`, and [Prometheus](https://prometheus.io/download/) can watch it for you. Unpack Prometheus, then run this from its folder, with the path to your copy of Sentrel:

```bash
./prometheus --config.file="$HOME/sentrel/monitoring/prometheus.yml" --web.listen-address=127.0.0.1:9090
```

Open <http://localhost:9090/alerts> to see the alerts:

| Alert | When it fires |
|---|---|
| `CameraQuiet` | No picture for over a minute, or none within 2 minutes of the backend starting |
| `BackendDown` | The backend can't be reached for a minute |
| `TelegramFailing` | In the last 10 minutes, Telegram refused an alert, or kept being unreachable |

They only show on that page for now. `CameraQuiet` expects the camera to be always on, and `TelegramFailing` also fires if you leave Telegram turned off.

After changing the rules in [`alerts.yml`](monitoring/alerts.yml), test them from the `monitoring` folder with `promtool test rules alerts_test.yml`. `promtool` comes with Prometheus.

### How it works

```
webcam → browser → WebSocket → FastAPI → YOLOv8 → alert rules → page + Telegram
```

The browser sends one picture at a time and waits for the result before sending the next, so a slow computer never builds up a queue. The video plays slightly late, which gives each box time to arrive before its picture is shown.

### Good to know

- **There is no login yet.** Keep Sentrel on your own computer, because anyone who can reach the backend can open the snapshots.
- Snapshots are saved in `backend/snapshots` and are never deleted automatically.
- If Telegram can't be reached, Sentrel keeps trying for up to an hour. Up to 20 alerts wait in memory, so restarting Sentrel loses them, but their photos are still saved.

### Roadmap

- [x] Send failed alerts again
- [ ] Login
- [ ] ESP32 camera in place of the webcam

## Contributing

Issues and pull requests are welcome. Make a branch, then run the same checks as GitHub from the `backend` folder:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

The default tests don't need a camera, the YOLO model or Telegram. To test with the real model, run `uv run pytest -m slow`.

## License

Sentrel's own code is under the [MIT license](LICENSE). It uses [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics), which has its own license (AGPL-3.0).
