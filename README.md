# 🤖 tg-ytdlp-bot: a Telegram chat member with a character

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![yt-dlp](https://img.shields.io/badge/yt--dlp-latest-red.svg)](https://github.com/yt-dlp/yt-dlp)
[![gallery-dl](https://img.shields.io/badge/gallery--dl-latest-orange.svg)](https://github.com/mikf/gallery-dl)
[![License](https://img.shields.io/badge/License-GPL--3.0-yellow.svg)](LICENSE)
[![Size](https://img.shields.io/badge/dependencies-~250%20MB-brightgreen.svg)](#-light-by-design)

> 🎥 **Drops the video for every link in your group, then has an opinion about it.**

A Telegram bot that downloads videos, audio and images from **1500+ sites** and also lives in your
chat as a member with its own personality. It watches what people share, jokes back, remembers the
chat's running gags, sends stickers, GIFs, memes and voice messages. Add it to a group, give it a key,
and it just works: **plug & play**, no commands to learn.

---

## ✨ Features

### 📥 Downloader
- 🎬 **1500+ platforms**: YouTube, TikTok, Instagram, X/Twitter, Reddit, Facebook, VK and many more
- ⚡ **Zero-click in groups**: a link comes back as a video reply, no menus, short clean caption
- 🖼️ **Images and albums** via gallery-dl (Imgur, Pinterest, Instagram posts, Reddit galleries...)
- 🎯 **Smart format selection**: H.264 / AV1 / VP9, MP4 or MKV, quality from 480p to 8K
- 📱 **Interactive menus** in private chats: Always Ask quality picker with live filtering
- 🔗 **Direct links** for VLC, MX Player, Infuse, IINA, mpv
- 💬 **Subtitles** with language detection, 🏷️ **tags**, 📊 **usage stats**
- 🍪 **Cookies per site** for private and age-limited posts, 🌐 **proxy** support
- 🚀 **PO token provider** to get past YouTube's "confirm you're not a bot"
- 🔞 **NSFW** detection with blurred (spoiler) previews
- 🔁 **`/catchup`** fetches links posted while the bot was offline
- ⏱️ **Flood-wait protection** and rate limits

### 🧠 The chat member (optional, any AI key)
- 💬 **Talks like a person.** It answers when mentioned, called by name or nickname, or replied to, then
  stays in the conversation. Now and then it "picks up the phone", reads what's new and drops a line or a
  reaction. Emotion shows the way people type: CAPS, "!!!", stretched letters. It thinks before
  answering a direct question, so it gets hints and in-jokes.
- 👀 **Watches videos.** For every video it looks at a contact sheet of frames and listens to the speech.
  Links another bot downloads? It watches a private copy, cached per video. Viral hits and links the
  chat replies to or reacts to get a look even when it was going to stay quiet.
- 🖼️ **Sees pictures.** Photos, stickers and GIFs are described once and cached, so it knows what people
  send and picks its own stickers and GIFs by meaning.
- 🗂️ **Remembers.** Notes about the chat, nicknames, "world info" entries pulled in only when their
  keywords come up. It tidies its memory while the chat sleeps and learns how people here talk.
- 🎙️ **Speaks.** Voice messages and round videos with a mood ("lazy", "shouting", [laughs]) in a voice it
  picks to fit its character, plus effects: 📻 walkie-talkie, ☎️ phone, 📢 megaphone, 🤖 robot,
  🏔️ echo, 🌊 underwater, 🎈 helium, 😈 demon. It also understands voice messages.
- 🎲 **Does things:** "grab the last 5 links", polls, dice, Imgflip memes, GIPHY GIFs, posting to a group
  from a private chat, small coding tasks in a locked-down sandbox.
- 🌅 **Starts a talk itself** after hours of silence: an unfinished story, a running joke.
- 🔒 **Respects people.** No personal data is collected for training. Member profiles describe only
  how people talk and joke. "Forget me" asks to confirm and can be undone for 30 days.
- 🌱 **Grows.** It adds a line to its own persona when something really changes, a few a day at most.

Works with **any OpenAI-compatible provider** (Groq, OpenRouter, NVIDIA, Gemini, OpenAI, local Ollama)
or **Anthropic**. Pictures and voice can use a separate key, so they don't eat the chat model's budget.
No key at all? It's a plain downloader, and nothing breaks.

### 🛠️ Built to run anywhere
- 🔌 **Plug & play:** environment variables only; settings live in the chat (`/menu`)
- 🏠 **Home + cloud failover:** run it on your PC; a cloud copy takes over within a minute when the PC is
  off and hands back when it returns
- 🟢 **Online status** in the bot's profile: 🟢 online, 🟡 backup instance, 😴 resting
- 💾 **MongoDB** (free tier is enough) keeps settings, memory and caches across restarts and hosts
- 🌍 **7 languages:** English, Українська, Русский, العربية, हिन्दी, 中文, 日本語

---

## 🪶 Light by design

| | Before | Now |
|---|---|---|
| Python dependencies | ~490 MB | **~250 MB** |
| Memory at rest | | **~260 MB**, fits a 512 MB instance |

Unused libraries are gone (moviepy and its own ffmpeg copy, numpy, aiofiles); all video work goes
through one system ffmpeg. The AI client (openai / anthropic), voice (edge-tts), the Google Docs login
(google-auth) and the agent's sandbox (wasmtime) are **installed on first use**, only if your setup needs
them (`AUTO_INSTALL=0` to install `requirements-optional.txt` yourself); the Docker image already has openai
and edge-tts. The web dashboard's libraries load only when the dashboard runs. Firebase is
optional. The Docker image skips the several-hundred-MB Arabic / CJK / Indian subtitle fonts unless you
build it with `--build-arg EXTRA_FONTS=1`.

---

## 🚀 Quick start

### 1. Telegram
1. Create a bot with [@BotFather](https://t.me/BotFather) and turn **off** Group Privacy (Bot Settings →
   Group Privacy), so it sees ordinary messages in groups.
2. Get `API_ID` and `API_HASH` at [my.telegram.org](https://my.telegram.org).
3. Add the bot to your group as an **admin**: it can then see reactions. Links missed while it was offline
   are fetched with `/catchup` (bot admins).

### 2. Settings
Copy `.env.local.example` to `.env.local` and fill in:

| Variable | What |
|---|---|
| `API_ID`, `API_HASH`, `BOT_TOKEN`, `BOT_NAME` | Telegram credentials, bot username without `@` |
| `OWNER_ID` | your Telegram user id |
| `LOG_GROUP` | a chat for logs |
| `ALLOWED_GROUP` | the groups it serves (`-100…`) |
| `DATABASE_URL` | MongoDB, recommended (free Atlas M0 works) |

Only the Telegram credentials are required. Everything else can be set in Telegram itself (next
section), or here: for the chat member add `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL` (and `AI_BASE_URL` for non-OpenAI
providers). Nice extras: `AI_PERSONA_DOC` (its character in a Google Doc), `GEMINI_API_KEY` (pictures
and voice), `GIPHY_API_KEY`, `IMGFLIP_API_KEY`. Every option is in **[docs/RENDER.md](docs/RENDER.md)**.

### 3. Run

🐳 **Docker:**
```bash
docker compose -f docker-compose.local.yml up -d --build
```

🪟 **Windows** (Python 3.10+, ffmpeg in PATH):
```powershell
python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
.\start-home.ps1             # runs hidden, restarts on exit
.\install-autostart.ps1      # optional: start at logon
.\restart-home.ps1           # restart; -Stop, -Status
```

🐧 **Linux:** `pip install -r requirements.txt`, export the variables, `python magic.py`.

☁️ **Cloud:** any Docker host. A free 512 MB web service is enough with `LIGHT_MODE=1`.

### 4. Set it up in Telegram: `/setup`
The bot asks, you answer: language, groups, AI provider and key (it checks that the model answers),
picture and voice key, a smarter model for direct questions, its name and character (text, a `.txt` file
or a Google Doc), voice notes, NSFW blur, the online status, who may change settings in a group, and
command hints. Anything can be skipped.

- **First use:** the bot offers the setup the first time its owner writes to it (and once after start).
- **No `OWNER_ID` set?** At start the bot writes a one-time code to its log; send `/setup <code>` in a
  private chat to become the owner. Only someone who sees the server's log can claim the bot.
- **Groups:** add the bot to a group and send `/setup` there; it serves that group from then on.
- **Later:** `/setup` again opens a menu of sections (or resets everything). The command is hidden from
  the command list and silent for everyone but the bot's admins.

Answers win over `.env.local` and are kept in `users/bot_settings.json` and in MongoDB (`DATABASE_URL`),
so a cloud host keeps them across restarts. Keys you send are deleted from the chat right away and only
ever shown masked.

### 🏠 + ☁️ Failover
Run it at home with `BOT_ROLE=primary` and in the cloud with `BOT_ROLE=standby`, same `DATABASE_URL`.
Only one is connected at a time. The standby takes over when home goes dark and hands back when it's
up again; links missed in between are fetched with `/catchup`.

---

## 🎭 The persona

Who the bot is lives in a Google Doc (`AI_PERSONA_DOC`) or a file (`AI_PERSONA_FILE`, or the git-ignored
`CONFIG/ai_persona.txt`): name, age, manner, what it likes, how it jokes. Edits reach it within minutes.
The code only knows *how* to behave in a chat; *who* to be is yours to write, so every bot is its own
character.

## 💬 Commands

| Command | Where | What |
|---|---|---|
| a link | anywhere | download it |
| `/menu` | group / private | downloads, quality, AI chattiness, reactions, memes, break, language |
| `/catchup [N]` | group, bot admins | download links from the last N messages that got no video |
| `/pause [30 / 2h / 1d]`, `/resume` | group | a break from downloading (or just say it) |
| `/stop` | group | stop the download queue |
| `/links on/off` | group, bot admins | downloads on, or chat only |
| `/nsfw on/off` | anywhere | `off` blurs 18+ previews, `on` = no blur |
| `/lang` | anywhere | interface language |

Or just ask in words: "grab the last 3 videos", "stop downloading from insta", "go rest for an hour".
Private chats keep the full downloader toolbox (`/format`, `/audio`, `/subs`, `/cookie`, `/proxy`,
`/link`, `/list`, `/args`...), see [docs/commands](docs/commands).

## 🔒 Privacy
- Nothing personal is collected for training; profiles cover only how people talk and joke.
- What someone shares in private stays in that conversation.
- Cookies never go to the database; logs mask tokens and passwords.
- Keys given in `/setup` are deleted from the chat at once and stored only in your own database and
  `users/bot_settings.json` (git-ignored); prefer `.env.local` if you do not want them in the database.
- `.env.local`, cookies, the persona file and service-account keys are git-ignored.

---

## 📄 License

GPL-3.0, see [LICENSE](LICENSE).

🙏 The downloader core comes from [chelaxian/tg-ytdlp-bot](https://github.com/chelaxian/tg-ytdlp-bot):
original author [upekshaip](https://github.com/upekshaip), main developer
[chelaxian](https://github.com/chelaxian). Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp),
[gallery-dl](https://github.com/mikf/gallery-dl) and [PyroTGFork](https://telegramplayground.github.io/pyrogram/).
