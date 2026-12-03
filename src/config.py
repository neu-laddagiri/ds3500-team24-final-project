"""Reads config/config.yaml once, so every file uses the same settings."""
import logging
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"
LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s — %(message)s"

with open(CONFIG_PATH, encoding="utf-8") as config_file:
    CONFIG = yaml.safe_load(config_file)


def project_path(relative_path):
    """Turn a path from config.yaml (like "data/app.db") into a full path inside the
    project folder, so it works no matter which folder you run commands from."""
    return PROJECT_ROOT / relative_path


def setup_logging():
    """Same log format as our MPs."""
    logging.basicConfig(level=CONFIG["logging"]["level"], format=LOG_FORMAT)
