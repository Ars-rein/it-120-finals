# Demo video script

Covers all 17 items in section VI of the brief. Say it in your own words; the lines below are what each part has to get across. Parts follow the group roles:

- **Axcel Rey Necesito (driver):** runs every command and records the screen. Suggested narrator for the system and the design pattern, which the roles do not assign.
- **Charmie Rafols:** Dockerfile, Compose file, environment variables and volumes.
- **Lavieen Alvarez:** container lifecycle, endpoint testing and the decoupling experiment.

Each speaker should be able to answer questions about the whole project.

**Before recording**
- Docker Desktop is running. `.env` is filled in, and **closed**: never show it on screen.
- Run `docker compose down`, so the build and start happen on camera.
- The sample documents are already loaded. Have one PDF of your own ready to upload.
- Make the terminal font large. Open the project in VS Code.

## Axcel: the system and its features

**1. Introduce the system** (show the library page)
- OrgDocs is where members of an organization keep shared documents, so nobody has to ask who has the latest copy.
- Upload a PDF with a folder and tags. Open its preview and download it.
- Search for a word, then filter by type. Open a folder and point at its board.
- Edit the title. Move it to the trash and restore it.

**8. Containerization and why Docker** (show the architecture diagram)
- A container packages the app with everything it needs, and shares the host's kernel. A virtual machine carries a whole operating system.
- With Docker, every member runs the same Python and PostgreSQL versions without installing either.

## Axcel: the design pattern

**2 and 3. Pattern, purpose, why it fits**
- We used the Repository pattern. It keeps data access away from the business rules.
- Finding documents is the heart of this system, so all the query code deserves one home.

**4. Diagram** (show the pattern diagram)
- Routes call services. Services call an abstract repository. Two classes implement it.

**5. The code**, in this order
- `app/repositories/base.py`: the abstract `DocumentRepository`. It says what can be done, not how.
- `app/repositories/postgres.py`: `search()`, written in SQL. This is the only file with SQL.
- `app/repositories/memory.py`: the same `search()`, with plain Python.
- `app/services/document_service.py`: the constructor receives a `DocumentRepository`. There is no SQL in this file.
- `app/__init__.py`: the one place that chooses which repository to use.

**6. Show it working: the decoupling experiment (Lavieen)**

```
docker run -d --name orgdocs-memory -p 8001:8000 -e SECRET_KEY=demo-only -e REPOSITORY_BACKEND=memory orgdocs-web:1.0
```

- Open `localhost:8000/health`, then `localhost:8001/health`. The repository name is different; the image and services are the same.
- Register on 8001 and upload a file. It works with no database.
- Clean up with `docker rm -f orgdocs-memory`.
- This needs the image, so record it after item 10, or build the image beforehand.

**7. What it improves**
- Organization: SQL is in one file. Flexibility: storage can be swapped. Maintainability: rules are tested without a database.
- Limitation: more files and an extra layer. A very small app may not need it.

## Charmie and Lavieen: Docker

**9. Dockerfile (Charmie)**, line by line
- Base image, dependencies before code so the layer is cached, non-root user, exposed port, health check, start command.

**10. Build the image (Charmie)**

```
docker --version
docker compose version
docker build -t orgdocs-web:1.0 .
docker images
```

**11 and 12. Start the services and list them (Charmie)**

- Show `compose.yaml` and `.env.example`. Explain that the real values are in `.env`, which is never committed.

```
docker compose up --build -d
docker compose ps
docker ps
```

- Two services: `web` and `db`. `web` waits until `db` is healthy.

**13. Port mapping and endpoint testing (Lavieen)**
- Open `localhost:8000/health`. It answers `ok` only if the database does.
- Point at `0.0.0.0:8000->8000/tcp`, then open `localhost:8000`.
- The database shows `5432/tcp` with no host port, so it is not reachable from outside.

**14. Volumes and persistence (Charmie)**

```
docker volume ls
docker compose down
docker compose up -d
```

- Refresh the page. The documents are still there: the records are in `db_data`, the files are in `uploads`.
- Do **not** use `down -v`. It deletes both.

**15. Container lifecycle (Lavieen)**

```
docker create --name lifecycle-demo -p 8002:8000 -e SECRET_KEY=demo-only -e REPOSITORY_BACKEND=memory orgdocs-web:1.0
docker start lifecycle-demo
docker ps
docker logs lifecycle-demo
docker inspect lifecycle-demo
docker stop lifecycle-demo
docker ps -a
docker start lifecycle-demo
docker stop lifecycle-demo
docker rm lifecycle-demo
```

**16. The app and database communicate (Lavieen)**

```
docker compose exec db psql -U orgdocs -d orgdocs -c "SELECT id, title, original_name FROM documents ORDER BY id DESC LIMIT 5;"
```

- The document uploaded in the browser is in the table.
- `docker compose logs web --tail 20` shows the browser's requests.

**17. Advantages and limitations (everyone, one point each)**
- Advantages: the same setup on every computer, one command to start, data separate from containers.
- Limitations: needs memory and disk space, there is a learning curve, and volumes still need backups.

**After recording:** upload to YouTube as Public or Unlisted, then open the link in a private window to make sure it plays.
