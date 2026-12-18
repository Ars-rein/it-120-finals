from flask import Blueprint, flash, g, redirect, request, url_for

from app.routes.common import login_required, services
from app.services.errors import ServiceError

bp = Blueprint("folders", __name__, url_prefix="/folders")


@bp.post("")
@login_required
def create():
    try:
        folder = services().folders.create(request.form.get("name", ""), g.user.id)
    except ServiceError as error:
        flash(str(error), "error")
        return redirect(url_for("documents.library"))
    flash(f"Folder {folder.name} created.", "success")
    return redirect(url_for("documents.library", folder=folder.id))


@bp.post("/<int:folder_id>/rename")
@login_required
def rename(folder_id):
    try:
        services().folders.rename(folder_id, g.user.id, request.form.get("name", ""))
        flash("Folder renamed.", "success")
    except ServiceError as error:
        flash(str(error), "error")
    return redirect(url_for("documents.library", folder=folder_id))


@bp.post("/<int:folder_id>/delete")
@login_required
def delete(folder_id):
    try:
        folder = services().folders.delete(folder_id, g.user.id)
    except ServiceError as error:
        flash(str(error), "error")
        return redirect(url_for("documents.library", folder=folder_id))
    flash(f"Folder {folder.name} deleted.", "success")
    return redirect(url_for("documents.library"))
