# Deno binary for yt-dlp's YouTube challenge solver (copied into the image below)
ARG DENO_VERSION=2.5.6
FROM denoland/deno:bin-${DENO_VERSION} AS deno

FROM python:3.10-slim

ARG TZ=Europe/Kyiv
ENV TZ="$TZ"

# System dependencies:
# - git, ffmpeg, mediainfo, rsync (README: base deps + FFmpeg)
# - font packages for Arabic/Asian and emoji support (README: optional fonts)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ffmpeg \
    mediainfo \
    rsync \
    fonts-noto-core \
    fonts-noto-extra \
    #fonts-kacst \
    fonts-kacst-one \
    fonts-noto-cjk \
    fonts-indic \
    fonts-noto-color-emoji \
    fontconfig \
    libass9 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Optional: install Amiri Arabic font (as in README)
RUN git clone https://github.com/aliftype/amiri.git /tmp/amiri \
    && mkdir -p /usr/share/fonts/truetype/amiri \
    && cp /tmp/amiri/fonts/*.ttf /usr/share/fonts/truetype/amiri/ \
    && fc-cache -fv \
    && rm -rf /tmp/amiri

# Deno: JavaScript runtime for yt-dlp's YouTube n/sig challenge solver (yt-dlp-ejs).
# Without a JS runtime YouTube only offers images/storyboards, so downloads fail.
COPY --from=deno /deno /usr/local/bin/deno

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# The OpenAI-compatible client is what almost every AI setup uses (Groq, OpenRouter, NVIDIA, Gemini...):
# baked into the image, so a restart of a cloud instance does not download it again. The rest of
# requirements-optional.txt (anthropic, wasmtime) is installed on first use.
ARG PREINSTALL="openai>=1.60,<4"
RUN if [ -n "$PREINSTALL" ]; then pip install --no-cache-dir "$PREINSTALL"; fi

COPY . .

# The AI agent's sandbox runtime and the AI client libraries are fetched on first use (HELPERS/lazy_pip.py)

# Copy and make the entrypoint executable
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

CMD ["/usr/local/bin/docker-entrypoint.sh"]
