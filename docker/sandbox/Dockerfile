# Image for the AI agent's Docker sandbox (HELPERS/sandbox_docker.py), built once as tg-bot-sandbox.
# Python 3.12 + ffmpeg + a few everyday tools; runs as an unprivileged user with /work as the folder.
FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg curl ca-certificates jq unzip xz-utils file \
 && rm -rf /var/lib/apt/lists/* \
 && useradd -u 10001 -M -d /tmp -s /bin/bash sandbox
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/work/.pkgs PIP_NO_CACHE_DIR=1
USER 10001
WORKDIR /work
