from pathlib import Path

from decouple import AutoConfig

config = AutoConfig(search_path=str(Path(__file__).resolve().parents[3]))


def csv(name, default=""):
    return [value.strip() for value in config(name, default=default).split(",") if value.strip()]
