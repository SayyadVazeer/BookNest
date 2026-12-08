# BookNest — Digital Library Microservices

A small, good-looking library app built for practising **Docker, Compose, Docker
Swarm stacks and a Jenkins CI/CD pipeline**. Five services talk to each other
over a private network: a Flask frontend, an auth service, a books catalog, a
borrow service and MySQL.

| Service          | Folder      | Port | Responsibility                                   |
| ---------------- | ----------- | ---- | ------------------------------------------------ |
| `frontend`       | `.`         | 5000 | Jinja UI, sessions, calls the services           |
| `auth_service`   | `auth/`     | 5001 | Sign up / sign in, password hashing              |
| `book_service`   | `book/`     | 5002 | Catalog, search, per-title availability          |
| `borrow_service` | `borrow/`   | 5003 | Borrow, my shelf, return (row-locked copies)     |
| `db`             | `database/` | 3306 | MySQL 8.4 with schema + 12 seeded books          |

Each service has its own `Dockerfile`, runs as a non-root user (except MySQL),
and exposes a `/health` endpoint used by health checks and the deploy stage.

Default branch: **master**.

## Run it locally with Compose

```bash
docker compose up -d --build
docker compose ps
```

Open <http://127.0.0.1:5000>, create an account, and borrow a book. MySQL is
seeded automatically the first time the volume is created.

Stop everything:

```bash
docker compose down          # keep the database volume
docker compose down -v       # also delete the data
```

Follow logs for a single service:

```bash
docker compose logs -f frontend
```

The Compose file builds images named `booknest-<service>:latest` by default. To
build with a different tag:

```bash
IMAGE_PREFIX=youruser/booknest IMAGE_TAG=dev docker compose up -d --build
```

## Deploy the Docker stack

`docker-stack.yml` is the Swarm version of the same app. Stack files cannot
build, so the images must be built and pushed first — which is exactly what the
Jenkins pipeline does.

```bash
docker swarm init                                  # once per machine
docker login
docker compose build
IMAGE_PREFIX=youruser/booknest IMAGE_TAG=1 docker compose push
IMAGE_PREFIX=youruser/booknest IMAGE_TAG=1 \
  docker stack deploy --with-registry-auth -c docker-stack.yml booknest
docker stack services booknest
```

Update a running stack by deploying again with a new tag. Remove it with:

```bash
docker stack rm booknest
```

## Jenkins pipeline

`Jenkinsfile` is a declarative pipeline with the stages below.

| Stage         | What it does                                                        |
| ------------- | ------------------------------------------------------------------- |
| Code          | Prints repository, branch and commit, lists tracked files            |
| CQA           | Runs `flake8` over the Python services in a container                |
| Image         | `docker compose build` for all five images                           |
| Scan          | Trivy scans every image, JSON reports written to `reports/`          |
| Quality Gate  | `ci/quality_gate.py` fails on HIGH/CRITICAL findings in app images   |
| Registry      | `docker login` with a Jenkins credential, then `docker compose push` |
| Deploy        | `docker stack deploy` + waits for `http://127.0.0.1:5000/health`     |

### One-time setup

1. On the Jenkins agent, install Docker + Compose v2 and run `docker swarm init`.
2. Add a **Username with password** credential for Docker Hub with the ID
   `dockerhub-credentials` (change `DOCKERHUB_CREDENTIALS` in the Jenkinsfile if
   you use another ID).
3. Create a Pipeline job pointing at this repository, branch `master`,
   script path `Jenkinsfile`.
4. Run the job with `IMAGE_PREFIX` set to `<your-dockerhub-user>/booknest`.
   The `Image` stage stops early if you leave the placeholder value.

`GATE_SEVERITY` controls how strict the quality gate is. `db` is reported as
advisory because it is a vendor base image, not code you build.

If you only want to build, scan and push without deploying, tick `SKIP_DEPLOY`.

## Project layout

```text
app.py                frontend service
templates/            Jinja pages (landing, auth, catalog, my shelf)
static/               stylesheet and small JS enhancements
auth/                 auth service + Dockerfile
book/                 catalog service + Dockerfile
borrow/               borrow service + Dockerfile
database/             MySQL image + schema and seed data
ci/quality_gate.py    Trivy report gate used by Jenkins
compose.yml           local development (builds images)
docker-stack.yml      Swarm stack (uses registry images)
Jenkinsfile           CI/CD pipeline
```

## Image security

- Application images use `python:3.12-slim` (3.9 is end-of-life) and run as the
  non-root `appuser`.
- Dependencies are pinned, and images are built with `--no-cache-dir` and no
  compilers left behind.
- `database/` builds on MySQL 8.4 LTS; MySQL 8.0 reached end of life in April 2026.
- The Scan stage runs Trivy with `--ignore-unfixed`, and the quality gate blocks
  fixable HIGH/CRITICAL findings in the four application images. `db` is
  reported as advisory because it is a vendor base image.
- On Docker Desktop for Windows the Trivy container cannot mount
  `/var/run/docker.sock`, so scan image tarballs there instead:
  `docker save booknest-frontend:latest -o frontend.tar` then
  `trivy image --input frontend.tar`. On a Linux Jenkins agent the Jenkinsfile
  works as written.

## Notes

- Passwords are stored as Werkzeug hashes, not plain text.
- A book cannot be borrowed twice by the same user, and copies are counted from
  active loans. Returns free a copy immediately.
- `db_data` is a named volume, so recreating containers keeps accounts and loans.
- For real deployments, move database credentials and `SECRET_KEY` into Docker
  secrets or environment variables instead of the values in the stack file.
