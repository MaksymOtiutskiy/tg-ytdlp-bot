"""
Python sandbox for the AI agent: CPython compiled to WebAssembly, run by wasmtime.

What the code inside can reach:
  - /work  = agent/workspace (read and write), the only folder of the real disk it sees
  - /lib   = the Python standard library of the sandbox (read only)
Nothing else: no other files, no network, no starting programs, no environment variables of the bot
(so no tokens or keys). CPU time and memory are capped, output is cut.

The runtime (agent/runtime/python) is not in git: start-home / the Dockerfile fetch it, see
ensure_runtime(). Without it run_python() just reports that the sandbox is unavailable.
"""
import os
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE = os.path.join(ROOT, "agent", "workspace")
RUNTIME = os.path.join(ROOT, "agent", "runtime", "python")
RUNTIME_URL = "https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.2/python-3.15.2-wasi_sdk-33.zip"
RUNTIME_SHA256 = "b8a63559c56760bbdc310dedb74fd69d10bcbafae26b705bea0ad353ad256888"

TIME_LIMIT = 20          # seconds of running code
# sandbox memory: smaller on 512 MB hosts (LOW_MEMORY, set by LIGHT_MODE on Render)
MEMORY_LIMIT = int(os.environ.get("AGENT_PY_MEMORY_MB") or (96 if os.environ.get("LOW_MEMORY") in ("1", "true") else 256)) << 20
OUTPUT_LIMIT = 6000      # characters returned to the model

_engine = None
_module = None
_lock = threading.Lock()


def available(prepare: bool = False) -> bool:
    """Can code run here? With `prepare`, first fetch what is missing: the runtime (about 30 MB, once,
    checksummed) and the wasmtime package (lazy_pip). Without it, only whether that could work."""
    from HELPERS import lazy_pip
    runtime = os.path.join(RUNTIME, "python.wasm")
    if prepare:
        if not os.path.isfile(runtime):
            try:
                ensure_runtime()
            except Exception as e:
                from HELPERS.logger import logger
                logger.warning(f"[SANDBOX] runtime not fetched: {e}")
        return os.path.isfile(runtime) and lazy_pip.need("wasmtime")
    return lazy_pip.present("wasmtime") or lazy_pip.enabled()


def ensure_runtime() -> bool:
    """Download the pinned CPython WASI build once (checked by SHA-256). Used by the Docker build."""
    if os.path.isfile(os.path.join(RUNTIME, "python.wasm")):
        return True
    import hashlib
    import io
    import urllib.request
    import zipfile
    data = urllib.request.urlopen(RUNTIME_URL, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != RUNTIME_SHA256:
        raise RuntimeError("sandbox runtime checksum mismatch")
    zipfile.ZipFile(io.BytesIO(data)).extractall(RUNTIME)
    return True


def _load():
    global _engine, _module
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("wasmtime")
    import wasmtime
    if _module is None:
        config = wasmtime.Config()
        config.epoch_interruption = True
        config.cache = True
        _engine = wasmtime.Engine(config)
        _module = wasmtime.Module.from_file(_engine, os.path.join(RUNTIME, "python.wasm"))
    return _engine, _module


def run_python(code: str, time_limit: int = TIME_LIMIT) -> str:
    """Run code in the sandbox; returns stdout+stderr (cut) and the exit status."""
    if not available(prepare=True):
        return "sandbox unavailable"
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("wasmtime")
    import wasmtime
    os.makedirs(WORKSPACE, exist_ok=True)
    with _lock:
        engine, module = _load()
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(WORKSPACE, ".run.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(code)
        out_path = os.path.join(tmp, "out.txt")
        wasi = wasmtime.WasiConfig()
        wasi.argv = ["python", "-I", "-S", "/work/.run.py"]
        wasi.env = [("PYTHONHOME", "/"), ("PYTHONDONTWRITEBYTECODE", "1"), ("HOME", "/work")]
        wasi.preopen_dir(os.path.join(RUNTIME, "lib"), "/lib", False)
        wasi.preopen_dir(WORKSPACE, "/work", True)
        wasi.stdout_file = out_path
        wasi.stderr_file = out_path
        store = wasmtime.Store(engine)
        store.set_wasi(wasi)
        store.set_limits(memory_size=MEMORY_LIMIT)
        store.set_epoch_deadline(1)
        linker = wasmtime.Linker(engine)
        linker.define_wasi()
        timer = threading.Timer(time_limit, engine.increment_epoch)
        timer.start()
        status = "ok"
        started = time.time()
        try:
            instance = linker.instantiate(store, module)
            instance.exports(store)["_start"](store)
        except wasmtime.ExitTrap as e:
            status = f"exit {e.code}" if e.code else "ok"
        except wasmtime.Trap as e:
            status = "time limit" if time.time() - started >= time_limit - 0.5 else f"stopped: {str(e).splitlines()[0][:120]}"
        except Exception as e:
            status = f"error: {e}"[:200]
        finally:
            timer.cancel()
            try:
                os.remove(script)
            except OSError:
                pass
        try:
            with open(out_path, encoding="utf-8", errors="replace") as f:
                output = f.read()
        except OSError:
            output = ""
    if len(output) > OUTPUT_LIMIT:
        output = output[:OUTPUT_LIMIT // 2] + "\n...\n" + output[-OUTPUT_LIMIT // 2:]
    from HELPERS.logger import logger
    logger.info(f"[AGENT] python {status}, {len(output)} chars")
    return f"[{status}]\n{output}"


if __name__ == "__main__":
    ensure_runtime()
    print("sandbox runtime ready:", available())
