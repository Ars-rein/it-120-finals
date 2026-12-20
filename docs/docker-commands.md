# Docker commands cheat sheet

The commands we use to build, run and manage OrgDocs. Run them from the project folder.

## Check the setup

| Command | What it does |
|---|---|
| `docker --version` | Shows the installed Docker version |
| `docker compose version` | Shows the installed Docker Compose version |

## Build

| Command | What it does |
|---|---|
| `docker build -t orgdocs-web:1.0 .` | Builds the web image from the Dockerfile and names it `orgdocs-web`, version `1.0` |
| `docker images` | Lists the images on this computer |

## Run with Docker Compose

| Command | What it does |
|---|---|
| `docker compose up --build -d` | Builds if needed and starts the web and db containers in the background |
| `docker compose ps` | Shows the Compose services and whether they are healthy |
| `docker compose logs web --tail 20` | Shows the last 20 log lines of the web container |
| `docker compose exec db psql -U orgdocs -d orgdocs` | Opens the PostgreSQL shell inside the db container |
| `docker compose stop` | Stops the containers but keeps them |
| `docker compose down` | Stops and removes the containers. Data stays in the volumes |
| `docker compose down -v` | Removes the containers **and the volumes. All data is deleted** |

## Containers

| Command | What it does |
|---|---|
| `docker ps` | Lists running containers and their port mappings |
| `docker ps -a` | Lists all containers, including stopped ones |
| `docker create --name NAME IMAGE` | Creates a container without starting it |
| `docker start NAME` | Starts a container |
| `docker stop NAME` | Stops a running container |
| `docker logs NAME` | Shows what a container printed |
| `docker inspect NAME` | Shows every detail of a container: state, settings, ports |
| `docker rm NAME` | Removes a stopped container |
| `docker rm -f NAME` | Stops and removes a container in one step |

## Volumes

| Command | What it does |
|---|---|
| `docker volume ls` | Lists volumes. Ours are `db_data` (database) and `uploads` (files) |

## Repository pattern demo

Runs a second copy of the app on port 8001 with no database:

```
docker run -d --name orgdocs-memory -p 8001:8000 -e SECRET_KEY=demo-only -e REPOSITORY_BACKEND=memory orgdocs-web:1.0
docker rm -f orgdocs-memory
```