# tg-ytdlp-bot (branch feature/ai-companion)

Telegram downloader bot (Pyrogram fork `pyrotgfork`, yt-dlp, gallery-dl) plus an AI persona that lives in
group chats. Python 3.14 in `.venv`. Entry point: `magic.py`. Settings: `CONFIG/config_env.py` (env) with
`/setup` values layered on top by `HELPERS/bot_settings.py`.

## Read less: where things are

Do not open whole big files. `grep -n` for the function, then read 40-80 lines around it.

| Area | Files |
|---|---|
| AI persona: group/private flow, replies, actions, links, videos | `HELPERS/ai_buddy.py` (~2500 lines, sections marked `# ----`) |
| All prompt texts (English, short constants) | `HELPERS/ai_prompts.py` |
| Model calls, fallback, deep model, token budget | `HELPERS/ai_client.py` |
| Chat memory (history, summary, lore; MongoDB) | `HELPERS/ai_memory.py` |
| Style profiles, lore building | `HELPERS/ai_learn.py` |
| Pictures/videos understanding (contact sheet, speech) | `HELPERS/ai_vision.py` |
| Voice out (Gemini TTS, edge-tts, circles), voice in (STT) | `HELPERS/voice_out.py`, `HELPERS/voice_stt.py` |
| Persona text source (Google Doc / file / /setup) | `HELPERS/persona_store.py` |
| /setup wizard, stored settings | `HELPERS/setup_wizard.py`, `HELPERS/bot_settings.py` |
| Group status message, permissions, pause | `HELPERS/group_helpers.py`, `HELPERS/chat_settings.py` |
| "Agent" (bot tries another way when a download fails) | `HELPERS/agent.py` |
| Download pipeline | `DOWN_AND_UP/down_and_up.py` (video), `down_and_audio.py`, `always_ask_menu.py` (quality menu) |
| URL routing | `URL_PARSERS/video_extractor.py`, `url_extractor.py` |
| UI texts (one key per language file) | `CONFIG/LANGUAGES/messages_{UA,RU,EN,...}.py` - edit UA/RU/EN, grep the key |
| On-demand pip installs | `HELPERS/lazy_pip.py` |

Key functions in `ai_buddy.py`: `observe_group_message`, `observe_private_message`, `_respond` (one answer:
think, filter, send, actions), `_think` (prompt + model), `_run_actions` (`[[markers]]` from the model),
`remember_video` / `after_video` (hooks from the downloader), `_link_metadata` / `_watch` (look at a link),
`_transcript` (history shown to the model).

## Never read (noise, big, or not ours)

`_backup/` (old 8600-line copy), `logs/` and `bot.log` (only `grep`/`tail` them), `dump.json`,
`TXT/supported_sites.txt`, `CONFIG/LANGUAGES/messages_{AR,IN,JA,ZH,...}.py`, `web/static/`,
`__pycache__/`, `.venv/`, `users/`, `magic.session*`, `agent/`, `.claude/worktrees/`.

## Commands

- Run Python with `.env.local` loaded (stdin script): `Get-Content x.py | .\dev\py.ps1` or
  `@'...'@ | .\dev\py.ps1` - prints without the Watchdog/httpx noise.
- Restart the home bot and show whether it became the leader: `.\dev\restart.ps1`
- Syntax check: `.venv/Scripts/python.exe -m py_compile <files>`
- Log of the running bot: `logs/home.log`. Useful greps: `\[AI\]`, `INBOUND`, `\[VOICE\]`, `\[STT\]`,
  `\[VISION\]`, `Traceback`. Find the last restart with `grep -n "is the leader now"`.

## Rules

- Commits: no co-author or tool attribution lines. Never commit `.env.local`, `CONFIG/ai_persona.txt`,
  `CONFIG/google_service_account.json`, `google_service_account.json`, `agent/`, `.claude/`, `CLAUDE.local.md`,
  `CONFIG/.command_limits.json`, `CONFIG/.cooldowns.json`, `CONFIG/.rate_limits.json`, `dump.json`.
- Never print or commit key values. No chat ids, user ids or people's names in code, docs or commits:
  every owner sets up their own bot.
- The persona does not collect personal data about users (communication style profiles are fine).
- Comments and docstrings: plain English, say why, short.
- Restart the bot after changing its code, then push `origin feature/ai-companion` (the standby host builds
  from it).
