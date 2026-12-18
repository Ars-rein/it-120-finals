from flask import Blueprint, g, redirect, render_template, request, session, url_for

from app.routes.common import safe_next, services
from app.services.errors import ServiceError

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_user():
    g.user = None
    if request.endpoint not in (None, "static", "health"):
        g.user = services().auth.get(session.get("user_id"))


def _start_session(user):
    session.clear()
    session["user_id"] = user.id


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("documents.library"))
    if request.method == "GET":
        return render_template("register.html", form={})
    form = request.form
    try:
        user = services().auth.register(
            form.get("full_name", ""), form.get("username", ""), form.get("password", ""))
    except ServiceError as error:
        return render_template("register.html", form=form, error=str(error)), 400
    _start_session(user)
    return redirect(url_for("documents.library"))


@bp.route("/login", methods=["GET", "POST"])
def log_in():
    if g.user:
        return redirect(url_for("documents.library"))
    if request.method == "GET":
        return render_template("login.html", form={})
    form = request.form
    try:
        user = services().auth.log_in(form.get("username", ""), form.get("password", ""))
    except ServiceError as error:
        return render_template("login.html", form=form, error=str(error)), 400
    _start_session(user)
    return redirect(safe_next(request.args.get("next")))


@bp.post("/logout")
def log_out():
    session.clear()
    return redirect(url_for("auth.log_in"))
