# Running on Render (free plan)

The bot can run on a free Render **web service** (512 MB RAM, 0.1 CPU, ephemeral disk).
No `CONFIG/config.py` and no secret files are needed: when `CONFIG/config.py` is missing,
`CONFIG/config_env.py` builds the configuration from environment variables.

## Service settings

The image is built without the big Arabic / Chinese-Japanese-Korean / Indian fonts (only needed to burn
such subtitles into videos); add `--build-arg EXTRA_FONTS=1` (Render: Docker build args) if you need them.
The web dashboard's libraries are installed the first time the dashboard starts.

- Runtime: Docker, `./Dockerfile`, leave **Docker Command empty** (the image runs `docker-entrypoint.sh`).
- Or create it from `render.yaml` (Blueprint).

## Environment variables

Keep here only secrets and identity. Everything about behaviour (downloads, quality, captions, skipped
sites, AI chattiness, memes, smoke break, language) is changed in the bot with `/menu` and kept in the
database. The optional variables below only change the starting defaults.

Minimal set for Render with the AI buddy: `API_ID`, `API_HASH`, `BOT_TOKEN`, `BOT_NAME`, `OWNER_ID`,
`LOG_GROUP`, `ALLOWED_GROUP`, `DATABASE_URL`, `LIGHT_MODE`, `BOT_ROLE`, `INSTANCE_NAME`, `AI_PROVIDER`,
`AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`, plus `AI_PERSONA_DOC`, `AI_PERSONA_NAME`, `GIPHY_API_KEY`,
`IMGFLIP_API_KEY` if you use them.

| Variable | Required | Meaning |
|---|---|---|
| `API_ID`, `API_HASH` | yes | from https://my.telegram.org |
| `BOT_TOKEN` | yes | from @BotFather |
| `BOT_NAME` | yes | bot username without `@` |
| `OWNER_ID` | yes | your Telegram user id (admin). Several admins: `ADMIN_IDS=1,2` |
| `LOG_GROUP` | yes | chat id used for all log channels |
| `ALLOWED_GROUP` | for groups | comma-separated group ids the bot serves (supergroups start with `-100`) |
| `LIGHT_MODE` | recommended | `1`: no dashboard, tiny health server on `$PORT`, keep-alive ping, low-memory limits, one download at a time |
| `DEFAULT_LANGUAGE` | no | `en` (default), `uk`, `ru`, ... for chats that have not chosen a language with `/lang` |
| `REPLY_KEYBOARD_DEFAULT` | no | `OFF` (default): no `/clean /cookie /settings` buttons in private chats; `1x3`, `2x3`, `FULL` to show them. Users can still change it with `/keyboard` |
| `SUBSCRIBE_CHANNEL`, `SUBSCRIBE_CHANNEL_URL` | no | channel users must join to use the bot in private chat (defaults to `LOG_GROUP`) |
| `MAX_CONCURRENT_DOWNLOADS` | no | `0` unlimited, `1` one by one (light mode default) |
| `GROUP_AUTO_DOWNLOAD` | no | `1` (default): in groups send the video right away, without the quality menu |
| `GROUP_DEFAULT_FORMAT` | no | yt-dlp format for automatic group downloads (default: up to 720p) |
| `GROUP_IGNORE_UNSUPPORTED` | no | `1` (default): stay silent on links nothing can download |
| `GROUP_COMPACT_CAPTION` | no | `1` (default): video captions in groups are only title, description (if it says more) and link |
| `GROUP_PROGRESS_INTERVAL` | no | seconds between progress edits in groups (default `10`) |
| `COMPACT_STATUS` | no | `1` (default): one status message per download, edited through all stages; in groups it is deleted when the file arrives |
| `PROCESS_PENDING_UPDATES` | no | `1` (default): handle links sent while the bot was offline (works while the session file survives) |
| `CATCHUP_DEFAULT`, `CATCHUP_MAX` | no | `/catchup` window: default `20`, maximum `200` messages |
| `KEEPALIVE`, `KEEPALIVE_URL`, `KEEPALIVE_INTERVAL` | no | keep-alive ping; URL defaults to `RENDER_EXTERNAL_URL`, interval `300` s; `KEEPALIVE=0` disables |
| `DASHBOARD_ENABLED` | no | `1` to also run the web dashboard in light mode (uses ~100 MB more RAM) |
| `NSFW_AI` | no | `auto` (default): a downloaded video is blurred (spoiler) when the platform marked it adult (age limit 18, Reddit over 18, X sensitive media) or when the vision model sees nudity in its frames; the frame check runs when pictures have their own key (`GEMINI_API_KEY`), adds about 3 s per video; `on` forces it, `off` keeps only the platform marks and the word lists. `/nsfw` in a chat turns the blur off there |
| `BOT_STATUS` | no | `on` (default): the bot's profile description starts with 🟢 online (🟡 when the standby took over) and 😴 resting after a clean stop; `BOT_STATUS_ONLINE` / `BOT_STATUS_RESTING` change the words |
| `AUTO_INSTALL` | no | `1` (default): the AI client library of your provider (openai / anthropic), voice replies (edge-tts), the Google Docs login (google-auth) and the agent's sandbox runtime (wasmtime) are installed on first use; `0` = install `requirements-optional.txt` yourself |
| `AI_VOICE` | no | `on` (default) / `off`: voice notes from the persona at all (also in `/setup`) |
| `GROUP_SETTINGS_BY` | no | `all` (default): anyone in a group may `/pause`, `/resume`, `/nsfw` (`/links` stays with the bot's admins); `admins`: only the bot's admins and the group's admins, also for asking the AI in words |
| `BOT_COMMANDS` | no | `on`: at start the bot sets the command hints Telegram shows on "/" from `TXT/commands.txt`; `off` removes them; unset leaves them as set in BotFather |
| `AI_PERSONA_TEXT` | no | the persona's character as plain text (normally sent in `/setup`); wins over `AI_PERSONA_DOC` and the persona file |
| `CFG_<NAME>` | no | override any `Config` attribute with a Python literal, e.g. `CFG_MAX_PLAYLIST_COUNT=20` |

## First setup in Telegram: `/setup`

The owner can set most of the above in Telegram: `/setup` in a private chat asks the questions one by one
(language, groups, AI provider, key and model with a live check, Gemini key, NVIDIA key, persona name and
character, voice, NSFW blur, status, group permissions, command hints). The bot offers it the first time the
owner writes and once after a start. Without `OWNER_ID`/`ADMIN_IDS` it writes a one-time code to the log at
start: `/setup <code>` in private makes the sender the owner. `/setup` in a group adds that group.

The answers are kept in `users/bot_settings.json` and in MongoDB (key `bot_settings`), so they survive a
restart of a cloud instance, and they win over the environment variables. Keys sent in the chat are deleted
right away and shown masked. `/setup` → "Reset everything" goes back to the environment.

## Settings menu: `/menu`

In a group `/menu` shows the bot's settings with buttons; anyone can look, bot admins and group
administrators can change:

- 🔗 Downloads: on/off (off = only chat, e.g. when another bot downloads), quality 480p / 720p / 1080p / max,
  short captions, sites not downloaded (tap one to download from it again);
- 🤖 Chat (AI): on/off, chattiness quiet / normal / chatty, reactions, GIFs and memes on its own;
- ☕ Smoke break: 30 min, 1 h, 3 h, until called, back to work;
- 🌐 Language of the group.

In private `/menu` (bot admins) lets you pick one of the bot's groups, and has private options:
the AI in private and the bottom buttons.

Sites can also be skipped in words: "Bob, stop downloading from insta" / "download tiktok again". The AI understands
it from the chat and answers; the list is in `/menu` -> Downloads.

## Missed links: `/catchup`

In an allowed group, a bot admin can send `/catchup` (or `/catchup 50`) to re-check the last messages
for links that never got a video reply (for example, posted while the bot was offline or restarting)
and download them one by one. Telegram does not let bots read chat history, so the bot fetches the
messages by id right before the command. A thumbnail with quality buttons does not count as an answer.

## Smoke break: `/pause`, `/resume`

`/pause` stops downloading links in the group until `/resume`; `/pause 30`, `/pause 2h`, `/pause 1d` for a while (`CFG_PAUSE_DEFAULT_MINUTES=60` gives a bare `/pause` a length).
With the AI buddy you can also just say it in chat ("Bob, go have a smoke", "back to work"): it pauses or
resumes itself and stays quiet on the break unless addressed directly. Without a time it takes `AI_PAUSE_DEFAULT_MINUTES`
(30) and comes back by itself. Links sent during a break get a 😴 reaction, so people see the bot is resting, not broken.
The pause survives restarts with `DATABASE_URL`. Explicit commands like `/catchup` still work during a break.

## Only chat: `/links off`, `/links on`

When another bot downloads links in the group, `/links off` (bot admins: `OWNER_ID` / `ADMIN_IDS`; in `/menu` group admins can too) makes this one ignore links and only chat;
`/links on` turns downloads back on, `/links` shows the state. Kept in the database with `DATABASE_URL`.

## AI buddy in groups (optional)

A chat member with a character, there for fun. It is off until you set a provider, a key and a model;
there is no default provider. In allowed groups it:

- links from sites another bot downloads: it watches a small copy of the video and sometimes comments;
  every link left without a word raises the chance for the next one, a hit (many views or likes) or a link
  the chat answers or reacts to is looked at anyway, and a link someone asks it about is always watched first;
- sometimes (`AI_COMMENT_PROBABILITY`) drops a line about a video it just sent, using the title, uploader,
  description, tags and top comments; after several downloads at once (`/catchup`, or "download the last 5"
  in chat) it gives at most one summary instead of commenting on each video;
- answers when someone mentions `@BotName` (or its `AI_PERSONA_NAME`) or replies to it, then keeps listening
  for `AI_CONVERSATION_MINUTES` and joins in when it wants, links included;
- shows "typing..." while the model writes;
- reuses stickers and GIFs people sent in the chat, puts reactions on messages it finds remarkable;
- behaves like a person who has the chat open now and then: each message not meant for it is a chance it
  "picks up the phone" later (sooner and more often when it talked recently or the chat is busy), reads
  everything new at once and usually just reads on; sometimes it reacts or drops a line, also as a reply to
  an older message (quoting the words it picks on). It takes a moment to "type" a reply (`AI_TYPING_CPS`) and keeps `AI_QUIET_HOURS`;
- notices when it is called by its name in any form or by a nickname the chat gave it, and when someone
  answers its own latest message; when addressed it never just ignores (at least a reaction);
- remembers: after a conversation it writes short notes about the chat (running jokes, plans, what it was
  asked for; never addresses, phones, health and the like), learns nicknames, and may grow a trait;
  "forget about X" drops X from the notes. "Forget me" (that person's profile) and "forget everything" (in
  private, or by a bot admin) first ask to confirm and can be undone for 30 days ("bring it back"). In private
  it knows the notes of every group the person is in, the latest talk of the liveliest one and its impression
  of anyone the person names there, so anything from the groups can be discussed; it can also post to a group
  when asked ("drop a meme there");
- keeps "world info" (`AI_LORE`), reworks its memory while the chat is quiet (`AI_SLEEP_MINUTES`) and may
  start a talk itself after hours of silence (`AI_PROACTIVE_HOURS`); feelings show in the text the way people
  type (CAPS, "!!!", stretched letters, bold), never as stage directions;
- sees photos, stickers, GIFs and video thumbnails: each file is described once by a vision model (four
  frames of a GIF in one picture) and the description is cached, so it knows what people send and what it
  sends itself, and picks stickers and GIFs by meaning (`AI_VISION`, `AI_VISION_MODEL`);
- understands videos: for a comment on a video it downloaded (or a video someone sent and it answers) it looks
  at four frames in one picture and reads the first `AI_VIDEO_AUDIO_SECONDS` (600) seconds of the sound with
  the same speech-to-text as voice messages; samples are cut while the file is on disk, only when it is
  going to comment;
- learns the chat: every `AI_LEARN_EVERY` (25) messages one request picks up how people here phrase things
  (it borrows a few of those turns of phrase) and keeps a short profile of each person for talking with them:
  how they talk and joke, what they like and what annoys them, never personal data; profiles stay in that
  group (`AI_LEARN_PROFILES=off` turns them off);
- knows where it is: the group's name and who is in it; messages of bot admins are marked, it follows their
  direct instructions and keeps their standing rules for the chat ("from now on...");
- picks its own voice: without `TTS_VOICE` it reads its character once and chooses an edge-tts voice (also
  multilingual ones), speed and pitch, kept in MongoDB;
- starts polls and throws dice when the chat argues or chooses;
- can talk: a voice message or a round video message ("say it", or on its own when a spoken line is
  funnier), see "Voice replies" below;
- runs bot actions on request ("hey, grab the last videos"): download a link, the last N links, audio
  only, catch-up. The command list is not sent with every request: the model asks for it with `[[help]]`
  first, so ordinary replies stay small;
- grows its character slowly: when something in it really changes, it appends one line to its persona
  (the Google Doc itself, see below); at most `AI_TRAITS_PER_DAY` (5) lines a day, never personal data;
- can send a GIF found on GIPHY for a query (`GIPHY_API_KEY`) and make captioned memes from popular
  Imgflip templates (`IMGFLIP_API_KEY`);
- stays in character, also when asked whether it is a bot.

| Variable | Meaning |
|---|---|
| `AI_PROVIDER` | `openai` (any OpenAI-compatible API) or `anthropic` |
| `AI_API_KEY` | key for that provider |
| `AI_MODEL` | model id as the provider spells it |
| `AI_BASE_URL` | for OpenAI-compatible providers other than OpenAI: NVIDIA `https://integrate.api.nvidia.com/v1`, OpenRouter `https://openrouter.ai/api/v1`, Groq `https://api.groq.com/openai/v1`, local Ollama `http://host:11434/v1` |
| `AI_TEMPERATURE` | `0.7`, OpenAI-compatible only |
| `AI_EXTRA_BODY` | extra JSON for the request, e.g. a model's switch to turn thinking off |
| `AI_EFFORT` | Anthropic only, for models that support it |
| `AI_COMMENT_PROBABILITY` / `AI_COMMENT_COOLDOWN` | `0.3` / `120` s for unprompted video comments |
| `AI_REACT_PROBABILITY` | `0.1`: base chance that an ordinary message makes it glance at the chat later |
| `AI_GLANCE_DELAY` | `20-150` s: how long until it looks (shorter while it is attentive) |
| `AI_QUIET_HOURS` | e.g. `1-8`: no unprompted glances in these hours (local time) |
| `AI_TYPING_CPS` | `12`: typing speed in characters per second, the pause before a reply is sent (`0` = none) |
| `AI_LANGUAGE` | fallback language of the persona (it answers in the chat's language); default `DEFAULT_LANGUAGE` |
| `AI_WORDS_DOWNLOAD`, `AI_WORDS_PROMISE`, `AI_WORDS_HANDOVER`, `AI_WORDS_SITES` | extra keywords (regex alternatives) for languages other than English, Ukrainian and Russian: a download request, a promised meme, "here you go", talk about sites |
| `AI_CONVERSATION_MINUTES` | `5` |
| `AI_CONVERSATION_COOLDOWN` | `90` s: in a conversation, when not addressed, at most one reply per this time |
| `AI_MEMBER_NAMES` | names people use for each other, e.g. `Max,Ann`: "Max, ..." is for Max, not for the bot |
| `AI_PAUSE_DEFAULT_MINUTES` | `30`: smoke break length when no time is said |
| `AI_SUMMARY_IDLE_MINUTES` | `20`: when the chat is quiet this long, the persona folds the new messages into its notes about the chat (kept in MongoDB with the recent history, so restarts lose nothing) and may write a trait |
| `AI_SUMMARY_EVERY` | `30`: ...or after this many new messages; `AI_SUMMARY_MIN_MESSAGES` (`6`) is the least worth a note |
| `AI_CONTEXT_MESSAGES` | `20`: latest messages sent with every request; the notes cover the rest |
| `AI_GROUP_CONTEXT_MESSAGES` | `12`: in a private chat with a member of an allowed group the persona also sees the group's notes and this many of its latest messages |
| `AI_CHAT_MAX_TOKENS` | `700`: answer length limit for chat replies |
| `AI_TPM` | `0`: tokens per minute the provider allows (Groq free tier: 6000-8000); spontaneous remarks wait while more than 60% of it is used |
| `AI_FALLBACK_MODEL` | empty: a model tried when the main one is rate limited (limits are per model), e.g. `openai/gpt-oss-120b` on Groq |
| `AI_REASONING` | empty: reasoning effort; for qwen on Groq it is `none` by default, since thinking used most of the token budget (`default` keeps the provider's) |
| `AI_VISION` | `on`: describe photos, stickers and GIFs with a vision model (about 1300 tokens a picture on qwen, each file once, only while the token budget allows); `off` = only "[photo]" labels |
| `AI_VISION_MODEL` | empty: the model that looks at pictures; empty = the provider's default above, or `AI_MODEL` when there is no separate service |
| `AI_VISION_API_KEY` | empty: key of a separate OpenAI-compatible vision service, so pictures don't use the chat model's token budget. The provider is guessed from the key (`AIza…` Gemini, `gsk_…` Groq, `sk-or-…` OpenRouter, `sk-…` OpenAI) or set with `AI_VISION_PROVIDER`; `GEMINI_API_KEY` works too |
| `AI_VISION_PROVIDER` | empty: `gemini` (`gemini-flash-lite-latest`), `groq` (`qwen/qwen3.8-27b`), `openrouter` (`openrouter/free`), `openai` (`gpt-4.1-mini`), `mistral` (`mistral-small-latest`, no key prefix, so set this) |
| `AI_VISION_BASE_URL` | empty: any other OpenAI-compatible endpoint; overrides the preset's address (use with `AI_VISION_MODEL`) |
| `AI_VIDEO_AUDIO_SECONDS` | `600`: seconds of a video's sound turned into text (`0` = none); the model sees the start and the end of a long speech |
| `AI_VIDEO_FRAMES` / `AI_VIDEO_FRAME_PX` | `16` / `256`: a video is shown to the model as one contact sheet: frames about every second (denser for short clips), near-duplicates dropped, each labelled with its time |
| `AI_LINK_WATCH` | `on`: a link from a site another bot downloads is watched too (small copy, frames and speech, cached per video) |
| `AI_HYPE_VIEWS` / `AI_HYPE_LIKES` / `AI_HYPE_COMMENTS` | `1000000` / `100000` / `2000`: such a link is looked at even when the dice said no |
| `AI_HYPE_REPLIES` | `2`: same when this many messages answer the link (0 = off) |
| `AI_HYPE_REACTIONS` | `2`: same when the link gets this many reactions (the bot must be a group admin to see them; 0 = off) |
| `AI_REASONING_ADDRESSED` | `default`: when someone talks to the bot directly the model thinks first (short thinking on Groq's qwen, about 150-400 tokens more), so it gets hints and references; `off` = never |
| `AI_DEEP_MODEL` | optional stronger model for direct questions and videos the bot watched, e.g. `nvidia/nemotron-3-ultra-550b-a55b` on NVIDIA's free tier (6-15 s, gets hints and references much better); chat chatter stays on the fast main model, and if the deep one fails or takes longer than `AI_DEEP_TIMEOUT` (60 s) the main model answers |
| `AI_DEEP_API_KEY` / `NVIDIA_API_KEY` | key for the deep model (free at build.nvidia.com); `AI_DEEP_BASE_URL` for another OpenAI-compatible provider |
| `INSTAGRAM_COOKIE_URL`, `TIKTOK_COOKIE_URL`, `TWITTER_COOKIE_URL`, `FACEBOOK_COOKIE_URL`, `VK_COOKIE_URL`, `YOUTUBE_COOKIE_URL` | cookies per site, an http(s) URL or a file path (Netscape format, best from a spare account), used for downloads and when the AI watches a link: age- or region-limited posts are shown only to a logged-in account. Keep the files in the git-ignored `cookies/` folder |
| `AI_VIDEO_MAX_MB` | `100`: a video someone sent is looked at in full up to this size, otherwise by its thumbnail |
| `AI_STALE_SECONDS` | `180`: messages missed while the bot was down are remembered but not answered |
| `AI_LORE` / `AI_LORE_MAX` | `on` / `30`: "world info": short entries about the chat (people's stories, running jokes, the chat's own words), each with keywords; an entry goes into the prompt only when one of its keywords is in the latest messages, so the bot can know a lot and pay tokens only for what comes up |
| `AI_SLEEP_MINUTES` | `90`: after this much silence the bot reworks its memory in the background (notes, then the lore), so answering later costs nothing extra; `0` = never |
| `AI_PROACTIVE_HOURS` / `AI_PROACTIVE_WINDOW` | `3` / `10-23`: after this many hours of silence the bot may start a talk itself (an unfinished story, a running joke), at most once per two such periods and never twice in a row; `0` = never |
| `GEMINI_API_KEY` | empty: a Google AI Studio key; pictures then go to Gemini (`gemini-flash-lite-latest`) and voice messages use Gemini speech, with a voice and manner the persona picks for itself (`TTS_PROVIDER`, `TTS_GEMINI_MODEL`, `TTS_GEMINI_VOICE`); edge-tts stays the fallback |
| `AI_PRIVATE_USERS` | who can chat with the persona in private: empty = admins (`OWNER_ID`/`ADMIN_IDS`), `123,456`, `all`, or `off` |
| `AI_MAX_REPLIES_PER_HOUR` | `0` = no limit |
| `AI_HISTORY_SIZE` | `40` recent messages as context and style |
| `AI_PERSONA_NAME` | the name it calls itself and answers to (no `@` needed); several comma separated, the first is its name: `Robo, Rob` |
| `AI_PERSONA_DOC` | Google Docs URL or id of the persona (see "Persona in Google Docs") |
| `AI_PERSONA_FILE` | character file when there is no Google Doc; also read from the Render secret file `ai_persona.txt` or the git-ignored `CONFIG/ai_persona.txt` |
| `AI_PERSONA_REFRESH` | `300` s: how often edits in the document reach the bot |
| `AI_TRAITS_PER_DAY` | `5`: how many lines a day it may add to its persona |
| `AI_TRAITS_HEADING` | heading above the lines it adds (default `How I change (I add these myself):`); set it to the heading your document already uses |
| `GIPHY_API_KEY`, `GIPHY_RATING` | GIF search (developers.giphy.com, API key, not SDK); rating `g`/`pg`/`pg-13`/`r` (default `r`) |
| `IMGFLIP_API_KEY` | captioned memes (imgflip.com/api, free account) |
| `AI_ENABLED` | `0` switches it off without removing the key |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | used when `AI_API_KEY` is empty (the SDKs' own variable names) |
| `AI_EXTRA_PROMPT` | extra notes about the chat added to the persona's instructions |
| `AI_MAX_TOKENS` | `2000`: answer length limit for agent and long answers (chat replies use `AI_CHAT_MAX_TOKENS`) |
| `AI_TOOL_STEPS` | `2`: model calls per answer when it looks up the bot's commands |
| `AI_NOTES_MAX` | `30`: notes the persona keeps about its own character |
| `AI_LEARN_MAX_STYLES` | `60`: phrasing habits kept per chat (the rarest are dropped) |
| `AI_STICKER_COOLDOWN` | `4`: a sticker sent within the last N stickers is less likely to be picked again |
| `AGENT_PY_MEMORY_MB` | memory limit of the agent's Python sandbox: `256`, or `96` with `LOW_MEMORY=1` |
| `CAPTION_EDITOR` | `1`: in private chats a text reply to a video re-sends it with that text as the caption (upstream behaviour); default off, a reply is a remark the persona reads |

Keep a character built from real chats out of git. The prompts in `HELPERS/ai_prompts.py` only say how to
behave in a chat; who the bot is, its name, voice and jokes all come from the persona.

### Persona in Google Docs

One shared document you both edit; the bot reads it every `AI_PERSONA_REFRESH` seconds and appends
new traits to it under "Як я змінююсь (дописую сам):".

1. Create a Google Doc and paste the persona text. Put its URL into `AI_PERSONA_DOC`.
2. To let the bot write into it: in Google Cloud Console create a project, enable **Google Docs API**,
   create a **service account**, add a **JSON key**. Share the document with the service account
   e-mail as **Editor**. Give the key to Render as a Secret File `google_service_account.json`
   (or the JSON text in `GOOGLE_SERVICE_ACCOUNT_JSON`).
3. Without a service account the document may be shared "anyone with the link: viewer": the bot then
   only reads it, and new traits are kept in MongoDB and added to the prompt.
`<think>...</think>` blocks that some open models print are removed. Nothing is stored except the RAM history
and the self-notes; what the provider does with requests is set by its own terms.

### Voice messages

Voice messages and video notes are turned into text with any OpenAI-compatible `/audio/transcriptions` API
(Groq Whisper, OpenAI, a local whisper server). The bot replies with the text, and the AI buddy reads it
as if it was typed. In private chats with the persona (`AI_PRIVATE_USERS`) voices are answered like text.

| Variable | Meaning |
|---|---|
| `STT_BASE_URL` | e.g. `https://api.groq.com/openai/v1`. Not needed when the AI runs on Groq: its key and Groq Whisper are used |
| `STT_API_KEY` | key for that service (defaults to the Groq `AI_API_KEY`) |
| `STT_MODEL` | default `whisper-large-v3-turbo` on Groq |
| `STT_LANGUAGE` | optional hint, e.g. `uk` |
| `STT_REPLY` | `1`: reply with the text; `0`: only feed it to the AI buddy |
| `STT_MAX_SECONDS` | `600`: longer voices are skipped |

### Voice replies

The persona can answer with a voice message (`[[voice ...]]`) or a round video message (`[[circle ...]]`),
and the agent can voice a long text. Speech comes from [edge-tts](https://pypi.org/project/edge-tts/)
(free, no key; installed on first use from `requirements-optional.txt`, already in the Docker image) or any OpenAI-compatible `/audio/speech` API. ffmpeg makes the
Opus voice and the 384×384 circle (the bot's profile photo with a sound wave).

| Variable | Meaning |
|---|---|
| `TTS_VOICE` | voice name, e.g. `uk-UA-OstapNeural`, `en-US-GuyNeural` (edge-tts) or `alloy` (OpenAI); empty: by the language of the text |
| `TTS_RATE`, `TTS_PITCH` | edge-tts speed and pitch, e.g. `+10%`, `-5Hz` |
| `TTS_BASE_URL`, `TTS_API_KEY`, `TTS_MODEL` | an OpenAI-compatible speech API instead of edge-tts |
| `TTS_PROVIDER` | `auto`: first speech engine to try: `auto` (Gemini when a key is set, else edge-tts), `gemini`, `edge`, `openai`, `qwen`; the others are fallbacks |
| `TTS_GEMINI_MODEL` | Gemini speech models in order: the lite one answers in about 3 s; `gemini-2.5-flash-preview-tts` speaks Ukrainian better but takes 30-60 s |
| `TTS_GEMINI_TIMEOUT` | `25`: seconds one Gemini speech model may take before the next engine is tried |
| `TTS_QWEN_SPACE`, `TTS_QWEN_SPEAKER`, `HF_TOKEN` | `qwen`: Qwen3-TTS through its public Hugging Face Space, no key; shared and rate-limited, no Ukrainian; a token raises the quota |

The persona can say a line in a mood, `[[voice angry | text]]`, with cues inside: `[laughs]`, `[shouting]`,
`[whispers]`, `[pause]`, CAPS words. Gemini acts them out; edge-tts only shifts speed and pitch.
| `CIRCLE_IMAGE` | picture for circles instead of the profile photo |

### Agent sandbox

The AI agent runs code in a sandbox that sees only its own task folder (never the bot's code, `.env.local`,
cookies or the rest of the disk, and none of the bot's environment variables).

- **WASI** (`HELPERS/agent_sandbox.py`, used on Render, where Docker is not available): CPython compiled to
  WebAssembly, pure Python only (`run_python`, `install_package` for pure-Python wheels), no network.
- **Docker** (`HELPERS/sandbox_docker.py`, at home with Docker Desktop or Docker Engine): every call is a fresh
  container with only the task folder mounted at `/work`, read-only root, `/tmp` in memory, no network,
  512 MB / 1 CPU / 256 processes, no capabilities, non-root. The agent gets `run_shell` (any command) and
  `run_python` runs real CPython there, so compiled packages and CLI tools work. The image `tg-bot-sandbox`
  (python:3.12-slim + ffmpeg, `docker/sandbox/Dockerfile`) is built the first time it is needed.

| Variable | Meaning |
|---|---|
| `AGENT_SANDBOX` | `auto` (default): Docker when the docker CLI reaches a daemon, else WASI without `run_shell`; `docker`: the same, with a warning when Docker is missing; `wasi`: never Docker |
| `AGENT_DOCKER_IMAGE` | image for the container, default `tg-bot-sandbox` (built locally); any other name is pulled |
| `AGENT_DOCKER_NETWORK` | `on` gives the container internet (pip/apt inside it); default off (`--network none`). With it on, code in the container can also reach your home network |

On Windows the user running the bot must be in the `docker-users` group (sign out and in after adding it).

## Persistent state (MongoDB)

With `DATABASE_URL` (MongoDB, e.g. the free Atlas M0) the bot keeps across restarts:

- chat settings in `users/<chat>/` (language, format, keyboard, subtitles, args, ...) and the video cache `dump.json`:
  restored before start, saved every `STATE_SYNC_INTERVAL` (300) seconds and on shutdown; cookies are never stored;
- the AI buddy's sticker and GIF pools, and its persona traits when there is no writable Google Doc.

Database name: `MONGO_DB` (default `tg_ytdlp_bot`).

## Local machine + Render failover

Run the bot at home as the main instance and keep Render as a standby that takes over only when the
home machine is down. Only one of them is connected to Telegram at a time (a lease in MongoDB), so
links are never handled twice.

| Variable | Home machine | Render |
|---|---|---|
| `BOT_ROLE` | `primary` | `standby` |
| `INSTANCE_NAME` | e.g. `home-pc` | e.g. `render` |
| `DATABASE_URL` | the same MongoDB | the same MongoDB |

- The primary takes over whenever it is up; the standby waits until the primary has not been seen for
  `LEADER_TTL` (45) seconds and hands back as soon as it returns. Heartbeat every `LEADER_BEAT` (15) s.
  A switch takes about 15-60 s; links sent in that gap can be fetched with `/catchup`.
- Settings, the video cache, sticker pools and the pause state are shared through MongoDB; the instance
  that takes over loads the latest copy (synced every `STATE_SYNC_INTERVAL` seconds and on hand-over).
  The standby never writes its own stale copy.
- Home machine (Windows: Docker Desktop): copy `.env.local.example` to `.env.local`, fill it in, then
  `docker compose -f docker-compose.local.yml up -d --build`. It restarts with Docker.
  Without Docker: Python 3.10+, `ffmpeg` in PATH, `pip install -r requirements.txt`, set the same
  variables, `python magic.py`.
- Render keeps `LIGHT_MODE=1` (health port and keep-alive), so the standby stays awake to take over.
- Without `BOT_ROLE` failover is off and the bot just runs.

## Limits on the free plan

- The instance sleeps after 15 minutes without inbound HTTP; the keep-alive ping prevents it.
  750 free hours per month cover one service running 24/7.
- The disk is ephemeral: without `DATABASE_URL` user settings and the cache reset on every restart or deploy
  (cookies always do). Use `DEFAULT_LANGUAGE` for the language you want after a restart.
- YouTube often blocks datacenter IPs ("Sign in to confirm you're not a bot"); Instagram and TikTok work better.
