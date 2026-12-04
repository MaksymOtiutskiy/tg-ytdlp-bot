# CONFIG package
# This file makes the CONFIG directory a Python package

# When there is no CONFIG/config.py (it holds secrets and is not committed),
# fall back to CONFIG/config_env.py, which builds the configuration from
# environment variables. `from CONFIG.config import Config` keeps working.
import os as _os
import sys as _sys

if not _os.path.exists(_os.path.join(_os.path.dirname(__file__), "config.py")):
    from CONFIG import config_env as _config_env
    _sys.modules[__name__ + ".config"] = _config_env
    config = _config_env
