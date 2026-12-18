"""Helpers shared by the route files."""
from functools import wraps

from flask import current_app, g, redirect, request, url_for


def services():
    return current_app.extensions["services"]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            target = request.full_path.rstrip("?") if request.method == "GET" else None
            return redirect(url_for("auth.log_in", next=target))
        return view(*args, **kwargs)
    return wrapped


def safe_next(target):
    """Only follow links inside this site."""
    if target and target.startswith("/") and not target.startswith(("//", "/\\")):
        return target
    return url_for("documents.library")


def folder_id_from(value):
    return int(value) if value and value.isdecimal() else None
