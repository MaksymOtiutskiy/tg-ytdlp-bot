# Deno binary for yt-dlp's YouTube challenge solver (copied into the image below)
ARG DENO_VERSION=2.5.6
FROM denoland/deno:bin-${DENO_VERSION} AS deno

FROM python:3.10-slim

ARG TZ=Europe/Kyiv
ENV TZ="$TZ"

# System dependencies: ffmpeg, mediainfo, rsync, basic fonts with emoji for subtitles.
# Fonts for burning Arabic, Chinese/Japanese/Korean and Indian subtitles into videos are several hundred
# MB; build with --build-arg EXTRA_FONTS=1 if your chats need them.
ARG EXTRA_FONTS=0
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    mediainfo \
    rsync \
    fonts-noto-core \
    fonts-noto-color-emoji \
    fontconfig \
    libass9 \
    ca-certificates \
    && if [ "$EXTRA_FONTS" = "1" ]; then \
        apt-get install -y --no-install-recommends git fonts-noto-extra fonts-kacst-one fonts-noto-cjk fonts-indic \
        && git clone --depth 1 https://github.com/aliftype/amiri.git /tmp/amiri \
        && mkdir -p /usr/share/fonts/truetype/amiri \
        && cp /tmp/amiri/fonts/*.ttf /usr/share/fonts/truetype/amiri/ \
        && rm -rf /tmp/amiri; \
    fi \
    && fc-cache -f \
    && rm -rf /var/lib/apt/lists/*

# Deno: JavaScript runtime for yt-dlp's YouTube n/sig challenge solver (yt-dlp-ejs).
# Without a JS runtime YouTube only offers images/storyboards, so downloads fail.
COPY --from=deno /deno /usr/local/bin/deno

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# The OpenAI-compatible client (almost every AI setup: Groq, OpenRouter, NVIDIA, Gemini...) and the small
# voice library are baked into the image, so a restart of a cloud instance does not download them again.
# The rest of requirements-optional.txt (anthropic, wasmtime, google-auth) is installed on first use.
# Space-separated list; empty = install everything on first use.
ARG PREINSTALL="openai>=1.60,<4 edge-tts>=7"
# unquoted on purpose: split into separate requirements (expansion never turns "<" into a redirection)
RUN if [ -n "$PREINSTALL" ]; then pip install --no-cache-dir $PREINSTALL; fi

COPY . .

# The AI agent's sandbox runtime and the AI client libraries are fetched on first use (HELPERS/lazy_pip.py)

# Copy and make the entrypoint executable
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

CMD ["/usr/local/bin/docker-entrypoint.sh"]
