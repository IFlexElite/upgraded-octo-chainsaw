# Video → Audio Telegram Bot (ApyHub + MongoDB)

A Telegram bot that converts any video you send into an audio file
(MP3, WAV, AAC, OGG, or FLAC). Conversion is done by ApyHub's
**Extract Audio from Video** API — the bot just handles Telegram I/O and
logs usage to MongoDB.

## Features

- Send a video → pick a format with inline buttons → get the audio file back
- 5 output formats: `MP3` `WAV` `AAC` `OGG` `FLAC`
- Per-user usage tracking (`/stats`) and bot-wide stats for admins (`/admin`)
- MongoDB logging of every conversion attempt (success and failure)
- Unicode small-caps UI, no emojis
- File-size guard before download (configurable, default 20 MB)
- Built-in HTTP health endpoint so it deploys cleanly on Render as well as Railway
- Clear error messages instead of crashes when ApyHub rejects a file

## How it works

1. User sends a video (as a video or as a video-file document).
2. Bot checks the file size, then shows an inline keyboard with the 5 formats.
3. On format selection, the bot downloads the video from Telegram, uploads it
   to ApyHub's API, and streams the converted audio back to the user.
4. The attempt (success or failure) is logged to MongoDB; on success the
   user's `conversions_count` is incremented.

## Project structure

```
.
├── bot.py                # entry point: registers handlers, starts polling
├── config.py              # env var loading + validation
├── database.py             # MongoDB (Motor/async) access layer
├── apyhub_client.py         # ApyHub API client
├── utils.py                  # small-caps text, file size, temp file helpers
├── handlers/
│   ├── start.py                # /start, /help
│   ├── convert.py               # incoming video → format picker
│   ├── callbacks.py              # button presses → runs the conversion
│   └── admin.py                   # /stats, /admin
├── requirements.txt
├── .env.example
├── Procfile                # for Railway/Render worker processes
├── railway.json
├── nixpacks.toml
├── render.yaml
└── runtime.txt
```

## Setup

### 1. Get your credentials

- **Telegram bot token** — message [@BotFather](https://t.me/BotFather), `/newbot`, copy the token.
- **ApyHub API token** — sign up at [apyhub.com](https://apyhub.com), go to
  workspace settings → **API Keys**, generate one. There's a free tier for testing.
- **MongoDB connection string** — easiest is a free
  [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) cluster. Create a
  database user, allow network access from anywhere (`0.0.0.0/0`) for cloud
  deploys, and copy the `mongodb+srv://...` connection string.

### 2. Configure

```bash
cp .env.example .env
```

Fill in `.env`:

| Variable | Required | Description |
|---|---|---|
| `BOT_TOKEN` | yes | Telegram bot token from BotFather |
| `APYHUB_TOKEN` | yes | ApyHub API token |
| `MONGO_URI` | yes | MongoDB connection string |
| `MONGO_DB_NAME` | no | Database name (default `apyhub_bot`) |
| `ADMIN_IDS` | no | Comma-separated Telegram user IDs allowed to run `/admin` |
| `MAX_FILE_SIZE_MB` | no | Max video size accepted (default `20`) |
| `APYHUB_TIMEOUT` | no | Seconds to wait for ApyHub before giving up (default `120`) |
| `PORT` | no | Health-check server port (Railway/Render set this automatically) |

### 3. Run locally

```bash
pip install -r requirements.txt
python bot.py
```

You should see `bot started, polling for updates...` in the logs.

## Deploying

### Railway (recommended)

Raw video uploads and ApyHub's HTTPS API calls both work fine on Railway.
This repo includes `railway.json` and `nixpacks.toml` already configured.

1. Push this repo to GitHub (or use `railway up` from the CLI).
2. Create a new Railway project from the repo.
3. Add the environment variables from the table above in the Railway dashboard.
4. Deploy — Railway will use `nixpacks.toml` to install Python 3.11 and the
   dependencies, then run `python bot.py`.

### Render

`render.yaml` is included as a **worker** service (no public port needed,
since the bot uses long polling, not webhooks). Add the same environment
variables in the Render dashboard. If you prefer a **web** service instead,
that also works — the bot's built-in health server already binds to `$PORT`
and replies `200 OK`.

## Notes & limitations

- The standard Telegram Bot API only lets bots download files up to **20 MB**
  via `getFile`. To accept larger videos, run your own
  [local Bot API server](https://github.com/tdlib/telegram-bot-api) and raise
  `MAX_FILE_SIZE_MB` accordingly.
- This bot uses ApyHub's **synchronous** Extract Audio endpoint
  (`/extract/video/audio/file`), which is the simplest integration and works
  well for typical video lengths. ApyHub also offers a **Job API**
  (`/extract/video/audio/file/job`) with async polling for very large files —
  worth switching to if you raise the file-size limit significantly.
- Audio is streamed through memory (download → upload → send), nothing is
  written to MongoDB except the conversion's metadata — no video or audio
  bytes are ever stored in the database.

## Commands

| Command | Description |
|---|---|
| `/start` | Welcome message with Help/About buttons |
| `/help` | How to use the bot |
| `/stats` | Your personal conversion count |
| `/admin` | Bot-wide stats (restricted to `ADMIN_IDS`) |

## Credits

Built for **SayaProject**. Audio extraction powered by [ApyHub](https://apyhub.com).
