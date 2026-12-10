# tg-ytdlp-bot: a Telegram chat member with a character

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![yt-dlp](https://img.shields.io/badge/yt--dlp-latest-red.svg)](https://github.com/yt-dlp/yt-dlp)
[![License](https://img.shields.io/badge/License-GPL--3.0-yellow.svg)](LICENSE)

A Telegram bot for group chats that downloads videos from links **and** takes part in the chat as a member
with its own personality. It watches the videos people share, answers when someone talks to it, remembers
the chat's running jokes, sends stickers, GIFs, memes and voice messages, and does not need a single
command to be useful.

The download part grew out of [chelaxian/tg-ytdlp-bot](https://github.com/chelaxian/tg-ytdlp-bot) (yt-dlp
and gallery-dl, 1500+ sites). Everything AI-related, the group features and the hosting setup are this fork.

> Every bot built from this code is its own character: who it is, its name, voice and jokes come from a
> persona you write. The code only knows how to behave in a chat, not who to be.

---

## What it does

### Downloads
- A link in an allowed group: the video comes back as a reply, no quality menu, short caption.
- YouTube, TikTok, Instagram, X, Reddit, Facebook and 1500+ other sites through yt-dlp; images through gallery-dl.
- `/menu`: downloads on/off, quality (480p / 720p / 1080p / max), short captions, sites not to download.
- "stop downloading from insta" said in the chat works too.
- `/catchup` downloads links sent while the bot was offline. `/pause` gives it a break; `/links off` keeps
  it chatting only, for example when another bot downloads.
- Private chats keep the full upstream downloader: formats, subtitles, cookies, proxies, direct links.

### The chat member (optional, needs an AI key)
- **Talks like a person.** It answers when it is mentioned, called by name or nickname, or replied to, then
  stays in the conversation for a while. Now and then it "picks up the phone", reads what is new and
  sometimes adds a line or a reaction. Feelings show the way people type (CAPS, "!!!", bold), never as
  stage directions.
- **Watches videos.** For videos it downloads or someone sends, it looks at a contact sheet of frames and
  turns the speech into text. Links that another bot downloads get a small private copy, watched and
  cached per video. Hits (many views or likes) and links the chat answers or reacts to get a look anyway.
- **Sees pictures.** Photos, stickers and GIFs are described once and cached, so it knows what people send
  and picks its own stickers and GIFs by meaning.
- **Remembers.** It keeps notes about the chat, nicknames and "world info" (entries pulled into the prompt
  only when their keywords come up), and reworks its memory while the chat is quiet. It learns how people
  here phrase things and keeps a short communication-style profile of each member. No personal data:
  "forget me" and "forget everything" ask for confirmation and can be undone for 30 days.
- **Starts a talk itself** after hours of silence (an unfinished story, a running joke).
- **Speaks.** Voice messages and round video messages, on request or on its own when a spoken line is
  funnier, with a mood and cues like laughing or shouting. It picks its own voice to fit its character.
  Providers: Gemini TTS, edge-tts (no key), any OpenAI-compatible speech API, Qwen TTS (no key).
- **Understands voice messages** (speech to text).
- **Does things on request:** "grab the last 5 links", polls, dice, memes (Imgflip), GIFs (GIPHY), posting
  to a group from a private chat. An agent with a sandbox (WebAssembly, or Docker at home) runs small
  tasks that need code.
- **In private** it can talk about anything and anyone from every group the person shares with it.
- **Grows slowly.** It appends a line to its own persona when something really changes, a few a day at most.

Any OpenAI-compatible provider works (Groq, OpenRouter, NVIDIA, OpenAI, local Ollama), and so does
Anthropic. Vision and speech can use a separate key (Gemini, Groq, OpenRouter, OpenAI, Mistral), so
pictures do not eat the chat model's budget. Without any AI key the bot is a plain downloader and
nothing breaks.

---

## Quick start

### 1. Telegram
1. Create a bot with [@BotFather](https://t.me/BotFather). For groups, turn **off** Group Privacy (Bot
   Settings → Group Privacy), so the bot sees ordinary messages.
2. Get `API_ID` and `API_HASH` at [my.telegram.org](https://my.telegram.org).
3. Add the bot to your group as an **admin**: it then also sees reactions, and `/catchup` can read old messages.

### 2. Settings
Everything is set with environment variables; no config file is needed. Copy `.env.local.example` to
`.env.local` and fill in at least:

| Variable | Meaning |
|---|---|
| `API_ID`, `API_HASH`, `BOT_TOKEN`, `BOT_NAME` | Telegram credentials, bot username without `@` |
| `OWNER_ID` | your Telegram user id (the admin) |
| `LOG_GROUP` | chat id for logs |
| `ALLOWED_GROUP` | ids of the groups the bot serves (`-100…`) |
| `DATABASE_URL` | MongoDB (free Atlas M0 is enough): settings, memory and caches survive restarts |

For the chat member, also set `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL` and, for providers other than OpenAI,
`AI_BASE_URL`. Optional: `AI_PERSONA_DOC` (a Google Doc with the character), `AI_PERSONA_NAME`,
`GEMINI_API_KEY` (pictures and voice), `GIPHY_API_KEY`, `IMGFLIP_API_KEY`.

The full list, with every default, is in **[docs/RENDER.md](docs/RENDER.md)**.

### 3. Run it

**Docker (home server or VPS):**
```bash
docker compose -f docker-compose.local.yml up -d --build
```

**Windows, without Docker:** Python 3.10+, `ffmpeg` in PATH, then
```powershell
python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
.\start-home.ps1             # runs the bot hidden and restarts it if it exits
.\install-autostart.ps1      # optional: start at logon
.\restart-home.ps1           # restart; -Stop to stop, -Status to check
```

**Linux, without Docker:** `pip install -r requirements.txt`, export the variables, `python magic.py`.

**Render (free plan):** create a Docker web service from `render.yaml`, put the variables in the
dashboard and set `LIGHT_MODE=1`. See [docs/RENDER.md](docs/RENDER.md).

### Home + cloud failover
Run it at home as `BOT_ROLE=primary` and on Render as `BOT_ROLE=standby` with the same `DATABASE_URL`.
Only one of them is connected at a time (a lease in MongoDB); the standby takes over within a minute
when the home machine is down and hands back when it returns. Links missed during the switch can be
fetched with `/catchup`.

---

## The persona

Write who the bot is in a Google Doc (`AI_PERSONA_DOC`, shared with a service account) or in a file
(`AI_PERSONA_FILE`, or the git-ignored `CONFIG/ai_persona.txt`): name, age, manner, what it likes, how it
jokes. Edits reach the bot within minutes. Keep a persona built from real chats out of git.

## Commands

| Command | Where | What |
|---|---|---|
| `/menu` | group / private | settings with buttons: downloads, AI chattiness, reactions, memes, break, language |
| `/catchup [N]` | group | download links from the last N messages that got no video |
| `/pause [30 / 2h / 1d]`, `/resume` | group | break from downloading (or just say it in the chat) |
| `/links on/off` | group | downloads on, or chat only |
| `/lang` | any | language: English, Українська, Русский, العربية, हिन्दी, 中文, 日本語 |
| a link | any | download it |

Private chats also have the upstream commands (`/format`, `/audio`, `/subs`, `/cookie`, `/proxy`, `/link`,
`/list`, `/args`, ...); see [docs/commands](docs/commands).

---

## Privacy

- The bot does not collect personal data for training. Member profiles describe only how people talk and
  joke. Addresses, phones, health and the like are never noted.
- Private things someone mentions stay in that conversation.
- Cookies are never stored in the database. Logs mask tokens and passwords.
- `.env.local`, the persona file and service-account keys are git-ignored.

## Resources

On a 512 MB Render instance the bot uses about 260 MB at rest. Watching long videos with ffmpeg is the
heaviest part; lower `AI_VIDEO_MAX_MB` if the host restarts it for memory.

## License

GPL-3.0, see [LICENSE](LICENSE).

Download core: original author [upekshaip](https://github.com/upekshaip), main developer
[chelaxian](https://github.com/chelaxian). Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp),
[gallery-dl](https://github.com/mikf/gallery-dl) and [PyroTGFork](https://telegramplayground.github.io/pyrogram/).
