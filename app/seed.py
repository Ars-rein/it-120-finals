"""flask seed: adds made-up sample documents, so the demo does not start empty."""
import io

import click
from flask import current_app
from flask.cli import with_appcontext

from app.services.document_service import IncomingFile
from app.services.errors import ServiceError

NOTE = "SAMPLE DATA for the IT 120 demo. Names and figures are made up."

SAMPLES = [
    # folder, filename, title, tags, text
    ("Meetings", "ga-minutes-november.pdf", "Minutes, November general assembly",
     "minutes, general assembly", ["Attendance was checked at 1:05 PM.",
                                   "Intramurals committee heads were confirmed.",
                                   "Next assembly: second week of January."]),
    ("Meetings", "officers-meeting-notes.txt", "Notes, officers meeting",
     "minutes, officers", ["Agenda: booth schedule, shirt orders, reports due."]),
    ("Letters", "venue-request.pdf", "Letter, venue request for the general assembly",
     "general assembly, venue", ["We request the use of the function hall for our assembly."]),
    ("Letters", "sponsorship-letter.md", "Letter, intramurals sponsorship",
     "intramurals, sponsors", ["Draft letter for local businesses."]),
    ("Reports", "shirt-orders.csv", "Organization shirt orders", "shirts, finance",
     ["Size,Orders", "Small,14", "Medium,23", "Large,17"]),
    ("Reports", "semester-accomplishment-report.pdf", "Accomplishment report, first semester",
     "report, semester", ["Activities held this semester are listed here."]),
    ("", "booth-schedule.txt", "Booth schedule", "intramurals", ["Morning shift, afternoon shift."]),
]


def _pdf(lines):
    """Build a minimal one-page PDF without any extra library."""
    text = "BT /F1 14 Tf 72 760 Td 24 TL " + " ".join(
        "({}) Tj T*".format(l.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)"))
        for l in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R"
        " /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = "%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    start = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
    return out.encode("latin-1")


@click.command("seed")
@click.password_option("--password", help="Password for the sample account.")
@with_appcontext
def seed_command(password):
    """Add the sample account and sample documents."""
    if current_app.config["REPOSITORY_BACKEND"] == "memory":
        raise click.ClickException("Sample data needs the PostgreSQL repository.")
    services = current_app.extensions["services"]
    try:
        user = services.auth.register("Sample Member", "sample", password)
        folders = {name: services.folders.create(name, user.id).id
                   for name in ("Meetings", "Letters", "Reports")}
        for folder, filename, title, tags, lines in SAMPLES:
            lines = [title, *lines, NOTE]
            data = _pdf(lines) if filename.endswith(".pdf") else "\n".join(lines).encode()
            services.documents.upload(
                [IncomingFile(filename, io.BytesIO(data))], user.id, title=title,
                description=NOTE, folder_id=folders.get(folder), tags=tags)
    except ServiceError as error:
        raise click.ClickException(str(error)) from None
    click.echo(f"Added {len(SAMPLES)} sample documents. Log in with the username 'sample'.")
