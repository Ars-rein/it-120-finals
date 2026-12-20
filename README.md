# OrgDocs: Document Management System

A web app where members of a student organization upload, organize and find their shared documents. Built with Flask and PostgreSQL, and run with Docker Compose.

IT 120 Final Project, Caraga State University, 1st Semester 2026-2027.

By Axcel Rey Necesito, Charmie Rafols and Lavieen Alvarez. Full documentation: [docs/OrgDocs_Documentation.pdf](docs/OrgDocs_Documentation.pdf).

## Features

- Register, log in and log out
- Upload one or several files (PDF, Word, spreadsheet, slides, image, text)
- Organize with folders and tags
- Search, filter by folder, type or tag, and sort
- Preview PDF, image and text files; download anything
- Edit details, move to trash, restore, delete for good
- Every member can read and download. Only the uploader can change a document.

## What you need

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows or macOS) or Docker Engine with the Compose plugin (Linux)
- Git

Python and PostgreSQL do not need to be installed. They run inside the containers.

## Run it

1. Get the code.

   ```
   git clone https://github.com/Ars-rein/it-120-finals.git
   cd it-120-finals
   ```

2. Create your settings file.

   ```
   copy .env.example .env
   ```

   On macOS or Linux, use `cp .env.example .env`.

3. Open `.env` and replace both `CHANGE_ME` values with two different random strings. This command prints one each time you run it:

   ```
   docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_hex(32))"
   ```

4. Build and start both containers.

   ```
   docker compose up --build -d
   ```

5. Check that both show `healthy`.

   ```
   docker compose ps
   ```

6. Open <http://localhost:8000> and create an account.

To add made-up sample documents, run this and choose a password of at least 8 characters. Then log in as `sample`.

```
docker compose exec web flask --app wsgi seed
```

## Stop it

| Command | Containers | Documents and accounts |
|---|---|---|
| `docker compose stop` | Stopped | Kept |
| `docker compose down` | Removed | Kept, because they are in volumes |
| `docker compose down -v` | Removed | **Deleted for good** |

## How it fits together

```
Browser --> localhost:8000 --> web container (Flask, port 8000) --> db container (PostgreSQL, port 5432)
                                   |                                    |
                                uploads volume                      db_data volume
```

The database has no published port. Only the web container can reach it, over the Compose network, using the name `db`.

### Settings in `.env`

| Name | Meaning |
|---|---|
| `SECRET_KEY` | Signs the login cookie. Required. |
| `POSTGRES_PASSWORD` | Database password. Required. Takes effect only when the database volume is first created. |
| `POSTGRES_DB`, `POSTGRES_USER` | Database name and user |
| `WEB_PORT` | Port on your computer. Change it if 8000 is already used. |
| `MAX_UPLOAD_MB` | Largest size of one upload |

`.env` is ignored by Git and by the image build.

## Design pattern: Repository

```
routes  -->  services  -->  repositories/base.py (abstract)
                               |-- postgres.py   all the SQL
                               `-- memory.py     Python dictionaries
```

The services use only the abstract classes. `app/__init__.py` is the one place that chooses an implementation. To see the swap, run the same image without a database. Do this after step 4 of **Run it**, because that step builds the `orgdocs-web:1.0` image:

```
docker run -d --name orgdocs-memory -p 8001:8000 -e SECRET_KEY=demo-only -e REPOSITORY_BACKEND=memory orgdocs-web:1.0
```

Open <http://localhost:8001>. The app works the same, and <http://localhost:8001/health> names the memory repository. Its data is lost when the container is removed:

```
docker rm -f orgdocs-memory
```

## Tests

The service and page tests run on both repositories, using a throwaway database:

```
docker compose -f compose.test.yaml run --build --rm tests
docker compose -f compose.test.yaml down
```

## If something goes wrong

| Problem | Fix |
|---|---|
| `Cannot connect to the Docker daemon` | Start Docker Desktop and wait until it says it is running. |
| `set SECRET_KEY` or `set POSTGRES_PASSWORD` | Create `.env` (step 2). |
| `port is already allocated` | Set `WEB_PORT=8080` in `.env`, run `docker compose up -d`, open port 8080. |
| `password authentication failed` | The database volume was made with another password. Put the old one back in `.env`. If you do not need the data, run `docker compose down -v` and start again. |

## Folders

```
app/repositories/   the Repository pattern
app/services/       the rules: uploads, permissions, trash, accounts
app/routes/         the web addresses
app/templates/      the pages
db/init.sql         the database tables
tests/              automated tests
```

The bundled Barlow and Passion One fonts use the SIL Open Font License; see `app/static/fonts`.
