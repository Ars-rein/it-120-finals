"""Small display helpers for the templates."""
import os
from zoneinfo import ZoneInfo

from app.services.file_types import KINDS

_ZONE = ZoneInfo(os.environ.get("APP_TIMEZONE", "Asia/Manila"))


def date(value):
    local = value.astimezone(_ZONE)
    return f"{local:%b} {local.day}, {local.year}"


def date_time(value):
    local = value.astimezone(_ZONE)
    return f"{date(value)}, {local:%I:%M %p}".replace(", 0", ", ")


def size(number):
    if number < 1024:
        return f"{number} B"
    if number < 1024 * 1024:
        return f"{number / 1024:.0f} KB"
    return f"{number / (1024 * 1024):.1f} MB"


def register(app):
    app.add_template_filter(date, "date")
    app.add_template_filter(date_time, "date_time")
    app.add_template_filter(size, "size")
    app.jinja_env.globals["kinds"] = {key: label for key, (label, _) in KINDS.items()}
