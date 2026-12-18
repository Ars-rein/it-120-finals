"""Application factory: reads the settings and connects the layers.

routes -> services -> repositories -> PostgreSQL (or memory)
"""
from dataclasses import dataclass

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError, CSRFProtect

from app import formatting
from app.config import load_config
from app.db import open_pool
from app.repositories import memory_repositories, postgres_repositories
from app.services.auth_service import AuthService
from app.services.document_service import DocumentService
from app.services.errors import NotAllowed, NotFound
from app.services.folder_service import FolderService
from app.services.storage import FileStorage


@dataclass
class Services:
    auth: AuthService
    folders: FolderService
    documents: DocumentService


def create_app(config=None, repositories=None):
    app = Flask(__name__)
    app.config.update(config or load_config())
    CSRFProtect(app)

    # This is the only place that decides which repository is used.
    if repositories is None:
        if app.config["REPOSITORY_BACKEND"] == "memory":
            repositories = memory_repositories()
        else:
            repositories = postgres_repositories(open_pool(app.config["DATABASE"]))

    app.extensions["services"] = Services(
        auth=AuthService(repositories.users),
        folders=FolderService(repositories.folders),
        documents=DocumentService(repositories.documents, repositories.folders,
                                  FileStorage(app.config["UPLOAD_DIR"])),
    )

    from app.routes import auth, documents, folders
    from app.seed import seed_command
    app.register_blueprint(auth.bp)
    app.register_blueprint(documents.bp)
    app.register_blueprint(folders.bp)
    app.cli.add_command(seed_command)
    formatting.register(app)

    @app.get("/health")
    def health():
        name = type(repositories.folders).__name__
        try:
            repositories.folders.list_all()
        except Exception:
            app.logger.exception("Health check could not reach the data store")
            return jsonify(status="error", repository=name, data="unreachable"), 503
        return jsonify(status="ok", repository=name, data="connected")

    _register_errors(app)
    return app


def _register_errors(app):
    def page(code, heading, message):
        if request.accept_mimetypes.best == "application/json":
            return jsonify(error=message), code
        return render_template("error.html", heading=heading, message=message), code

    @app.errorhandler(NotFound)
    def not_found(error):
        return page(404, "Not found", str(error))

    @app.errorhandler(404)
    def no_page(_):
        return page(404, "Not found", "There is no page at this address.")

    @app.errorhandler(NotAllowed)
    def not_allowed(error):
        return page(403, "Not allowed", str(error))

    @app.errorhandler(413)
    def too_large(_):
        limit = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return page(413, "Upload too large",
                    f"One upload can be up to {limit} MB. Choose fewer or smaller files.")

    @app.errorhandler(CSRFError)
    def expired(_):
        return page(400, "Form expired", "Go back, reload the page and try again.")

    @app.errorhandler(500)
    def broken(_):
        return page(500, "Something went wrong",
                    "The server could not finish that. Try again in a moment.")

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'self'; base-uri 'none'; frame-ancestors 'self'")
        return response
