"""
Docker sandbox for the AI agent: any shell command in a throwaway Linux container.

What the command inside can reach:
  - /work  = the job folder (read and write), the only folder of the real disk it sees
  - /tmp   = an empty in-memory folder (256 MB)
Nothing else: the rest of the container is read only, no network (unless AGENT_DOCKER_NETWORK=on), no
environment variables of the bot (so no tokens or keys), no capabilities, not root, 512 MB of memory,
one CPU, at most 256 processes. The container is removed after each command.

Image: AGENT_DOCKER_IMAGE, default tg-bot-sandbox, built from docker/sandbox/Dockerfile the first time
it is needed (python:3.12-slim + ffmpeg). Where Docker is not available (Render) available() is False and
the agent keeps the WASI sandbox (HELPERS/agent_sandbox.py).
"""
import os
import subprocess
import threading
import time
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.path.join(ROOT, "docker", "sandbox")
DEFAULT_IMAGE = "tg-bot-sandbox"
OUTPUT_LIMIT = 6000          # characters returned to the model
_CHECK_AGAIN = 300           # seconds before a failed "is Docker there?" check is repeated

_state = {"ok": None, "checked": 0.0, "image_ready": set()}
_lock = threading.Lock()
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _setting(name, default=""):
    try:
        from CONFIG.config import Config
        value = getattr(Config, name, None)
    except Exception:
        value = None
    if value in (None, ""):
        value = os.environ.get(name)
    return default if value in (None, "") else str(value)


def image() -> str:
    return _setting("AGENT_DOCKER_IMAGE", DEFAULT_IMAGE)


def network_on() -> bool:
    return _setting("AGENT_DOCKER_NETWORK", "off").lower() in ("1", "on", "true", "yes")


def _docker(args, timeout):
    return subprocess.run(["docker", *args], capture_output=True, timeout=timeout, creationflags=_NO_WINDOW)


def available() -> bool:
    """The docker CLI is installed and its daemon answers (cached; a failure is re-checked every 5 minutes)."""
    now = time.time()
    if _state["ok"] or (_state["ok"] is False and now - _state["checked"] < _CHECK_AGAIN):
        return bool(_state["ok"])
    try:
        ok = _docker(["version", "--format", "{{.Server.Version}}"], 20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    _state.update(ok=ok, checked=now)
    return ok


def _ensure_image(name) -> str:
    """'' when the image is there (or will be pulled by docker run), else the build error."""
    if name in _state["image_ready"]:
        return ""
    with _lock:
        if name in _state["image_ready"]:
            return ""
        if _docker(["image", "inspect", name], 30).returncode != 0 and name == DEFAULT_IMAGE:
            from HELPERS.logger import logger
            logger.info(f"[AGENT] building the Docker sandbox image {name}")
            try:
                proc = _docker(["build", "-t", name, BUILD_DIR], 900)
            except subprocess.TimeoutExpired:
                return "sandbox image build timed out"
            if proc.returncode != 0:
                return "sandbox image build failed: " + proc.stderr.decode(errors="replace")[-500:]
        _state["image_ready"].add(name)
    return ""


def _user():
    # on Linux the job folder belongs to the bot's user: run as that (non-root) user so files stay writable;
    # Docker Desktop (Windows/macOS) maps the bind mount for any user
    if hasattr(os, "getuid") and os.getuid() != 0:
        return f"{os.getuid()}:{os.getgid()}"
    return "10001:10001"


def run(job_dir: str, command: str, timeout: int = 120) -> str:
    """Run `sh -c command` in a fresh container with job_dir at /work; returns '[status]\\noutput' (cut)."""
    if not available():
        return "docker sandbox unavailable"
    name = image()
    error = _ensure_image(name)
    if error:
        return error
    container = "agent-sbx-" + uuid.uuid4().hex[:12]
    args = ["run", "--rm", "--name", container, "--pull", "missing",
            "--mount", f"type=bind,source={os.path.abspath(job_dir)},target=/work",
            "--workdir", "/work", "--read-only", "--tmpfs", "/tmp:rw,exec,nosuid,size=256m",
            "--network", "bridge" if network_on() else "none",
            "--memory", "512m", "--memory-swap", "512m", "--cpus", "1", "--pids-limit", "256",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", _user(),
            "--hostname", "sandbox",
            # fixed values only: nothing from the bot's own environment goes in
            "-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONUNBUFFERED=1",
            "-e", "PYTHONPATH=/work/.pkgs",
            name, "sh", "-c", command]
    started = time.time()
    timed_out = False
    try:
        proc = subprocess.run(["docker", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, timeout=timeout, creationflags=_NO_WINDOW)
        output = proc.stdout.decode(errors="replace")
        status = "ok" if proc.returncode == 0 else f"exit {proc.returncode}"
        if proc.returncode == 137:
            status = "killed (out of memory?)"
    except subprocess.TimeoutExpired as e:
        output = (e.output or b"").decode(errors="replace")
        status = "time limit"
        timed_out = True
    except OSError as e:
        _state.update(ok=False, checked=time.time())
        return f"docker sandbox unavailable: {e}"[:200]
    finally:
        # stopping the docker CLI does not stop the container: remove it by name (no-op if already gone)
        if timed_out:
            try:
                _docker(["rm", "-f", container], 30)
            except Exception:
                pass
    if len(output) > OUTPUT_LIMIT:
        output = output[:OUTPUT_LIMIT // 2] + "\n...\n" + output[-OUTPUT_LIMIT // 2:]
    from HELPERS.logger import logger
    logger.info(f"[AGENT] docker {status} in {time.time() - started:.1f}s, {len(output)} chars")
    return f"[{status}]\n{output}"


def run_python(job_dir: str, code: str, timeout: int = 120) -> str:
    """Python 3 in the container (compiled packages work); the code is a temporary file in the job folder."""
    script = os.path.join(job_dir, ".run.py")
    with open(script, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        return run(job_dir, "python3 .run.py", timeout=timeout)
    finally:
        try:
            os.remove(script)
        except OSError:
            pass


if __name__ == "__main__":
    import sys
    import tempfile
    print("docker available:", available(), "image:", image(), "network:", network_on())
    if available():
        with tempfile.TemporaryDirectory() as tmp:
            print(run(tmp, " ".join(sys.argv[1:]) or "id; python3 --version; ffmpeg -version | head -1"))
