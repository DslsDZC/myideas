import os
import json

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".saber")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

DEFAULT_CONFIG = {"lang": "zh_cn"}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return DEFAULT_CONFIG.copy()
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(config):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

def get_lang():
    # 环境变量优先
    env_lang = os.environ.get("SABER_LANG")
    if env_lang:
        return env_lang
    cfg = load_config()
    return cfg.get("lang", "zh_cn")

def set_lang(lang_name):
    cfg = load_config()
    cfg["lang"] = lang_name
    save_config(cfg)