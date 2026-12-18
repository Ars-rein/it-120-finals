"""The same services and the same tests, on both repositories."""
import io

import pytest

from app.models import DocumentQuery
from app.services.document_service import IncomingFile
from app.services.errors import NotAllowed, NotFound, ServiceError


def file(name, data=b"hello"):
    return IncomingFile(name, io.BytesIO(data))


def titles(found):
    return [d.title for d in found]


def test_register_and_log_in(auth):
    user = auth.register("Ana Cruz", "Ana", "password-1")
    assert user.password_hash != "password-1"
    assert auth.log_in("ana", "password-1").id == user.id
    with pytest.raises(ServiceError, match="incorrect"):
        auth.log_in("ana", "wrong")
    with pytest.raises(ServiceError, match="taken"):
        auth.register("Other", "ana", "password-2")


def test_upload_saves_details_and_file(documents, folders, ana):
    folder = folders.create("Letters", ana.id)
    [saved] = documents.upload([file("request.txt")], ana.id, "Venue request",
                               "For the assembly", folder.id, "Venue, #Letters, venue")
    found = documents.open(saved.id, ana.id)
    assert (found.title, found.folder_name, found.uploader_name) == (
        "Venue request", "Letters", "Ana Cruz")
    assert found.tags == ["venue", "letters"]
    assert documents.file_path(found).read_bytes() == b"hello"
    assert folders.open(folder.id).document_count == 1


def test_bad_file_stops_the_whole_upload(documents, ana, storage):
    for bad in (file("run.exe"), file("fake.pdf", b"not a pdf"), file("empty.txt", b"")):
        with pytest.raises(ServiceError, match="Nothing was uploaded"):
            documents.upload([file("good.txt"), bad], ana.id)
    assert documents.search(DocumentQuery()) == []
    assert list(storage.path(".").iterdir()) == []


def test_search_filter_and_sort(documents, folders, ana):
    reports = folders.create("Reports", ana.id)
    documents.upload([file("b.txt", b"12345")], ana.id, "Budget 100%", tags="finance",
                     folder_id=reports.id)
    documents.upload([file("a.csv", b"1")], ana.id, "Attendance", "General assembly")
    search = documents.search
    assert titles(search(DocumentQuery())) == ["Attendance", "Budget 100%"]
    assert titles(search(DocumentQuery(sort="oldest"))) == ["Budget 100%", "Attendance"]
    assert titles(search(DocumentQuery(sort="largest"))) == ["Budget 100%", "Attendance"]
    assert titles(search(DocumentQuery(text="ASSEMBLY attend"))) == ["Attendance"]
    assert titles(search(DocumentQuery(text="finance"))) == ["Budget 100%"]
    assert titles(search(DocumentQuery(text="%"))) == ["Budget 100%"]
    assert titles(search(DocumentQuery(text="_"))) == []
    assert titles(search(DocumentQuery(folder_id=reports.id))) == ["Budget 100%"]
    assert titles(search(DocumentQuery(unfiled=True))) == ["Attendance"]
    assert titles(search(DocumentQuery(extensions=("csv",)))) == ["Attendance"]
    assert titles(search(DocumentQuery(tag="finance"))) == ["Budget 100%"]
    assert documents.tags() == ["finance"]
    assert documents.count_by_folder() == {reports.id: 1, None: 1}


def test_edit_details(documents, folders, ana):
    folder = folders.create("Letters", ana.id)
    [saved] = documents.upload([file("a.txt")], ana.id)
    documents.edit(saved.id, ana.id, "New title", "Text", folder.id, "one, two")
    found = documents.open(saved.id, ana.id)
    assert (found.title, found.folder_id, found.tags) == ("New title", folder.id, ["one", "two"])
    with pytest.raises(ServiceError, match="title"):
        documents.edit(saved.id, ana.id, "  ", "", None, "")


def test_only_the_uploader_can_change_a_document(documents, ana, ben):
    [saved] = documents.upload([file("a.txt")], ana.id)
    assert documents.open(saved.id, ben.id)
    with pytest.raises(NotAllowed):
        documents.edit(saved.id, ben.id, "Mine now", "", None, "")
    with pytest.raises(NotAllowed):
        documents.move_to_trash(saved.id, ben.id)


def test_trash_restore_and_delete(documents, ana, ben):
    [saved] = documents.upload([file("a.txt")], ana.id)
    path = documents.file_path(saved)
    with pytest.raises(ServiceError, match="trash"):
        documents.delete_forever(saved.id, ana.id)
    documents.move_to_trash(saved.id, ana.id)
    assert documents.search(DocumentQuery()) == []
    assert titles(documents.trash_of(ana.id)) == ["a"]
    assert documents.trash_of(ben.id) == []
    with pytest.raises(NotFound):
        documents.open(saved.id, ben.id)
    documents.restore(saved.id, ana.id)
    assert titles(documents.search(DocumentQuery())) == ["a"]
    documents.move_to_trash(saved.id, ana.id)
    documents.delete_forever(saved.id, ana.id)
    assert not path.exists()
    with pytest.raises(NotFound):
        documents.open(saved.id, ana.id)


def test_folders_get_the_least_used_colour(folders, ana):
    first, second, third = (folders.create(n, ana.id) for n in "abc")
    folders.delete(first.id, ana.id)
    assert folders.create("d", ana.id).color == first.color
    assert len({first.color, second.color, third.color}) == 3


def test_folder_rules(documents, folders, ana, ben):
    folder = folders.create("Letters", ana.id)
    with pytest.raises(ServiceError, match="already exists"):
        folders.create("letters", ben.id)
    with pytest.raises(NotAllowed):
        folders.rename(folder.id, ben.id, "Mine")
    folders.rename(folder.id, ana.id, "Official letters")
    assert folders.open(folder.id).name == "Official letters"
    [saved] = documents.upload([file("a.txt")], ana.id, folder_id=folder.id)
    documents.move_to_trash(saved.id, ana.id)
    with pytest.raises(ServiceError, match="still has documents"):
        folders.delete(folder.id, ana.id)
    documents.delete_forever(saved.id, ana.id)
    folders.delete(folder.id, ana.id)
    assert folders.list_all() == []
