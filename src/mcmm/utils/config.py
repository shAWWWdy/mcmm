import os
import tomllib
from pathlib import Path

DEFAULT_CONFIG = {
    "general": {
        "cache_dir": "~/.mcmm/cache",
        "default_limit": 10,
        "default_jobs": 4,
    },
    "modrinth": {
        "api_url": "https://api.modrinth.com/v2",
        "user_agent": "mcmm/0.1.0 (https://github.com/shAWWWdy/mcmm)",
    },
    "manifest": {
        "fields": ["id", "slug", "name", "version", "loader", "mc", "side", "file", "sha512"],
    },
}


def load_config() -> dict:
    config = DEFAULT_CONFIG.copy()

    global_path = Path.home() / ".mcmm" / "config.toml"
    if global_path.exists():
        with open(global_path, "rb") as f:
            config.update(tomllib.load(f))

    if env_cache := os.getenv("MCMM_CACHE_DIR"):
        config["general"]["cache_dir"] = env_cache
    if env_ua := os.getenv("MCMM_USER_AGENT"):
        config["modrinth"]["user_agent"] = env_ua

    return config


_config = None


def get_config() -> dict:
    global _config
    if _config is None:
        _config = load_config()
    return _config
