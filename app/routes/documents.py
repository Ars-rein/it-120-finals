from flask import (
    Blueprint, abort, flash, g, jsonify, redirect, render_template, request, send_file, url_for)

from app.models import DocumentQuery
from app.routes.common import folder_id_from, login_required, services
from app.services import file_types
from app.services.document_service import IncomingFile
from app.services.errors import ServiceError

bp = Blueprint("documents", __name__)

SORTS = {"newest": "Newest", "oldest": "Oldest",
         "title": "Title", "largest": "Largest"}
TEXT_PREVIEW_BYTES = 64 * 1024


@bp.app_context_processor
def rail():
    """Every signed-in page shows the folder list."""
    if not g.get("user"):
        return {}
    counts = services().documents.count_by_folder()
    return {"all_folders": services().folders.list_all(),
            "total_count": sum(counts.values()), "unfiled_count": counts.get(None, 0)}


@bp.get("/")
@login_required
def library():
    args = request.args
    kind = args.get("type", "") if args.get("type") in file_types.KINDS else ""
    sort = args.get("sort") if args.get("sort") in SORTS else "newest"
    unfiled = args.get("folder") == "none"
    folder_id = folder_id_from(args.get("folder"))
    folder = services().folders.open(folder_id) if folder_id else None
    query = DocumentQuery(
        text=args.get("q", "").strip(), folder_id=folder_id, unfiled=unfiled,
        extensions=file_types.KINDS[kind][1] if kind else (),
        tag=args.get("tag", ""), sort=sort)
    found = services().documents.search(query)

    # The "via" line lists the tags used in the place that is open.
    place = DocumentQuery(folder_id=folder_id, unfiled=unfiled)
    here = found if query == place else services().documents.search(place)
    place_tags = sorted({tag for d in here for tag in d.tags})
    return render_template(
        "library.html", documents=found, folder=folder, unfiled=unfiled, query=query,
        kind=kind, sorts=SORTS, place_tags=place_tags, place_total=len(here),
        filtered=bool(query.text or kind or query.tag))


@bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "GET":
        return _upload_form({"folder": request.args.get("folder", "")})
    wants_json = request.accept_mimetypes.best == "application/json"
    form = request.form
    folder_id = folder_id_from(form.get("folder"))
    files = [IncomingFile(f.filename, f.stream) for f in request.files.getlist("files")]
    try:
        saved = services().documents.upload(
            files, g.user.id, form.get("title", ""), form.get("description", ""),
            folder_id, form.get("tags", ""))
    except ServiceError as error:
        if wants_json:
            return jsonify(error=str(error)), 400
        return _upload_form(form, str(error)), 400
    if len(saved) == 1:
        flash(f"{saved[0].title} uploaded.", "success")
        target = url_for("documents.show", document_id=saved[0].id)
    else:
        flash(f"{len(saved)} documents uploaded.", "success")
        target = url_for("documents.library", folder=folder_id)
    return jsonify(redirect=target) if wants_json else redirect(target)


def _upload_form(form, error=None):
    accept = ",".join(f".{ext}" for ext in sorted(file_types.ALLOWED))
    return render_template("upload.html", form=form, error=error, accept=accept)


@bp.get("/documents/<int:document_id>")
@login_required
def show(document_id):
    return _document_page(services().documents.open(document_id, g.user.id))


def _document_page(document, error=None, form=None):
    preview, text, truncated = file_types.preview_kind(document.extension), None, False
    if preview == "text":
        with open(services().documents.file_path(document), "rb") as file:
            data = file.read(TEXT_PREVIEW_BYTES + 1)
        truncated = len(data) > TEXT_PREVIEW_BYTES
        text = data[:TEXT_PREVIEW_BYTES].decode("utf-8-sig", errors="replace")
    return render_template(
        "document.html", document=document, preview=preview, text=text, truncated=truncated,
        mine=document.uploader_id == g.user.id, error=error, form=form)


@bp.get("/documents/<int:document_id>/preview")
@login_required
def preview(document_id):
    document = services().documents.open(document_id, g.user.id)
    mime = file_types.INLINE_MIME.get(document.extension)
    if mime is None:
        abort(404)
    return send_file(services().documents.file_path(document), mimetype=mime,
                     download_name=document.original_name)


@bp.get("/documents/<int:document_id>/download")
@login_required
def download(document_id):
    document = services().documents.open(document_id, g.user.id)
    return send_file(services().documents.file_path(document), as_attachment=True,
                     download_name=document.original_name)


@bp.post("/documents/<int:document_id>/edit")
@login_required
def edit(document_id):
    form = request.form
    document = services().documents.open(document_id, g.user.id)
    try:
        services().documents.edit(
            document_id, g.user.id, form.get("title", ""), form.get("description", ""),
            folder_id_from(form.get("folder")), form.get("tags", ""))
    except ServiceError as error:
        if document.uploader_id != g.user.id:
            raise
        return _document_page(document, error=str(error), form=form), 400
    flash("Details saved.", "success")
    return redirect(url_for("documents.show", document_id=document_id))


@bp.post("/documents/<int:document_id>/trash")
@login_required
def trash(document_id):
    document = services().documents.move_to_trash(document_id, g.user.id)
    flash(f"{document.title} moved to your trash.", "success")
    return redirect(url_for("documents.library", folder=document.folder_id))


@bp.get("/trash")
@login_required
def trash_list():
    return render_template("trash.html", documents=services().documents.trash_of(g.user.id))


@bp.post("/documents/<int:document_id>/restore")
@login_required
def restore(document_id):
    document = services().documents.restore(document_id, g.user.id)
    flash(f"{document.title} restored.", "success")
    return redirect(url_for("documents.show", document_id=document_id))


@bp.post("/documents/<int:document_id>/delete")
@login_required
def delete_forever(document_id):
    try:
        document = services().documents.delete_forever(document_id, g.user.id)
        flash(f"{document.title} deleted for good.", "success")
    except ServiceError as error:
        flash(str(error), "error")
    return redirect(url_for("documents.trash_list"))
