"""Checks the pages through HTTP, on both repositories."""
import io
import re

import pytest

from app import create_app


@pytest.fixture
def app(repositories, tmp_path):
    return create_app({"SECRET_KEY": "test", "REPOSITORY_BACKEND": "memory", "TESTING": True,
                       "UPLOAD_DIR": tmp_path, "MAX_CONTENT_LENGTH": 1024 * 1024,
                       "WTF_CSRF_ENABLED": False}, repositories)


def member(app, username):
    client = app.test_client()
    response = client.post("/register", data={
        "full_name": username.title(), "username": username, "password": "password-1"})
    assert response.status_code == 302
    return client


def upload(client, name="notes.txt", data=b"hello", **fields):
    return client.post("/upload", data={"files": (io.BytesIO(data), name), **fields})


def test_pages_need_a_login(app):
    client = app.test_client()
    for path in ("/", "/upload", "/trash", "/documents/1", "/documents/1/download"):
        response = client.get(path)
        assert response.status_code == 302 and "/login" in response.location
    assert client.post("/documents/1/trash").status_code == 302


def test_login_does_not_redirect_to_other_sites(app):
    member(app, "ana")
    client = app.test_client()
    response = client.post("/login?next=//evil.example", data={
        "username": "ana", "password": "password-1"})
    assert response.location == "/"


def test_upload_view_download(app):
    ana = member(app, "ana")
    response = upload(ana, title="<b>Notes</b>", tags="minutes")
    page = ana.get(response.location).get_data(as_text=True)
    assert "&lt;b&gt;Notes&lt;/b&gt;" in page and "<b>Notes</b>" not in page
    download = ana.get(response.location + "/download")
    assert download.data == b"hello"
    assert "attachment" in download.headers["Content-Disposition"]
    assert download.headers["X-Content-Type-Options"] == "nosniff"
    assert "minutes" in ana.get("/?q=notes&tag=minutes&type=text").get_data(as_text=True)


def test_rejected_uploads(app):
    ana = member(app, "ana")
    assert upload(ana, "page.html", b"<script>").status_code == 400
    assert upload(ana, "big.txt", b"x" * (1024 * 1024 + 1)).status_code == 413


def test_other_members_cannot_change_a_document(app):
    ana, ben = member(app, "ana"), member(app, "ben")
    location = upload(ana).location
    assert ben.get(location).status_code == 200
    assert "Edit details" not in ben.get(location).get_data(as_text=True)
    assert ben.post(location + "/edit", data={"title": "x"}).status_code == 403
    assert ben.post(location + "/trash").status_code == 403
    ana.post(location + "/trash")
    for path in (location, location + "/download"):
        assert ben.get(path).status_code == 404


def test_trash_pages(app):
    ana = member(app, "ana")
    location = upload(ana).location
    ana.post(location + "/trash")
    assert "notes.txt" in ana.get("/trash").get_data(as_text=True)
    assert ana.post(location + "/restore").status_code == 302
    assert "notes.txt" in ana.get("/").get_data(as_text=True)


def test_folder_pages(app):
    ana = member(app, "ana")
    location = ana.post("/folders", data={"name": "Letters"}).location
    assert "Letters" in ana.get(location).get_data(as_text=True)
    assert ana.get("/?folder=999").status_code == 404
    folder_id = location.split("=")[1]
    ana.post(f"/folders/{folder_id}/delete")
    assert ana.get(location).status_code == 404


def test_forms_need_a_csrf_token(app):
    app.config["WTF_CSRF_ENABLED"] = True
    client = app.test_client()
    data = {"full_name": "Ana", "username": "ana", "password": "password-1"}
    assert client.post("/register", data=data).status_code == 400
    page = client.get("/register").get_data(as_text=True)
    data["csrf_token"] = re.search(r'name="csrf_token" value="([^"]+)"', page)[1]
    assert client.post("/register", data=data).status_code == 302


def test_health_names_the_repository(app, repositories):
    body = app.test_client().get("/health").get_json()
    assert body == {"status": "ok", "data": "connected",
                    "repository": type(repositories.folders).__name__}


def test_forms_offer_the_folders_and_keep_the_current_one(app):
    ana = member(app, "ana")
    folder_id = ana.post("/folders", data={"name": "Letters"}).location.split("=")[1]
    chosen = f'<option value="{folder_id}" selected>Letters</option>'
    assert chosen in ana.get(f"/upload?folder={folder_id}").get_data(as_text=True)
    location = upload(ana, folder=folder_id).location
    assert chosen in ana.get(location).get_data(as_text=True)
