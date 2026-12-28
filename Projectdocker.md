# Project 08 — Containerized Application


## Problem Statement

The Job Board application from Project 04 currently requires every developer to manually install Python, Node.js, and PostgreSQL with specific versions and configurations. New team members take half a day to get the environment working. Production deployments require manual setup on the server.

Your task is to containerize the Job Board application (Project 04) so that:

- The entire application runs with a single command: `docker compose up`
- New developers can run the app immediately with no local installation of Python or Node
- The development and production environments are consistent
- Database data persists between container restarts

---

## Docker Fundamentals — Read Before You Build

### What is a container?

A container is a lightweight, isolated process that packages an application together with everything it needs to run: code, runtime, libraries, configuration. It shares the host operating system kernel but is isolated from other processes.

### Container vs Virtual Machine

| | Container | Virtual Machine |
|---|---|---|
| Boot time | Milliseconds | Minutes |
| Size | Megabytes | Gigabytes |
| OS | Shares host kernel | Has full guest OS |
| Isolation | Process-level | Hardware-level |
| Overhead | Very low | Higher |

### Image vs Container

- An **image** is a blueprint: a read-only template that describes what the container will contain
- A **container** is a running instance of an image — you can run multiple containers from the same image

### Layers

Every instruction in a Dockerfile creates a new layer. Layers are cached. If a layer has not changed, Docker reuses the cached version.

This means: put frequently-changing instructions (like `COPY . .`) near the bottom. Put rarely-changing instructions (like `pip install`) near the top. This keeps builds fast.

### Ports

A container runs in an isolated network. To access a service inside a container from your host machine, you must map a container port to a host port:

```
docker run -p 8000:8000 my-backend
```

This maps host port 8000 → container port 8000.

### Environment Variables

Never hardcode configuration in a Docker image. Pass configuration as environment variables at runtime:

```
docker run -e DATABASE_URL=postgresql://... my-backend
```

Or in Docker Compose:

```yaml
environment:
  - DATABASE_URL=postgresql://...
```

### Volumes

By default, when a container stops, all data written inside it is lost. Volumes persist data outside the container:

```yaml
volumes:
  - postgres_data:/var/lib/postgresql/data
```

---

## Functional Requirements

```
FR-01: The entire application starts with: docker compose up
FR-02: The frontend is accessible at http://localhost:3000
FR-03: The backend API is accessible at http://localhost:8000
FR-04: PostgreSQL is accessible within the Docker network (not exposed to host by default)
FR-05: Database data persists when containers are stopped and restarted
FR-06: All configuration (database URL, API port, CORS origin) is passed via environment variables
FR-07: The frontend and backend can communicate inside the Docker network
FR-08: A single docker compose down removes all containers
FR-09: Running docker compose up --build rebuilds images after code changes
```

---

## Non-Functional Requirements

```
NFR-01: Docker images are kept small — use appropriate base images and multi-stage builds where applicable
NFR-02: Unnecessary files (node_modules, __pycache__, .env) are excluded using .dockerignore
NFR-03: No secrets or credentials appear in any Dockerfile or docker-compose.yml committed to Git
NFR-04: Each service in Docker Compose has a meaningful name
NFR-05: The application behaves identically whether run with or without Docker
```

---

## Technical Requirements

### You must use:

- Docker
- Docker Compose (v2 syntax: `docker compose`, not `docker-compose`)
- The existing Job Board application from Project 04 (or a fresh version with the same structure)

### You must NOT use:

- Kubernetes (comes in Project 10)
- Cloud services
- Pre-built application Docker images — write your own Dockerfiles

---

## Suggested Project Structure

```
08-docker/
├── README.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── frontend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       └── ...
└── backend/
    ├── Dockerfile
    ├── .dockerignore
    ├── requirements.txt
    └── app/
        └── ...
```

---

## Implementation Tasks

### Task 1 — Install Docker

Install Docker Desktop (Mac/Windows) or Docker Engine (Linux).

Verify:

```
docker --version
docker compose version
docker run hello-world
```

Understand: when you ran `hello-world`, what happened? Where did the image come from? What ran inside it?

Commit: `"chore: add .dockerignore files"`

---

### Task 2 — Write the Backend Dockerfile

In `backend/Dockerfile`, write a Dockerfile for the FastAPI application.

It should:
1. Start from an official Python base image
2. Set a working directory
3. Copy `requirements.txt` first (before copying your code — why?)
4. Install dependencies
5. Copy the application code
6. Expose the correct port
7. Define the command to start the server

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Important:** `--host 0.0.0.0` is required inside a container. Without it, the server only listens on `localhost` inside the container, which is unreachable from outside.

Write a `backend/.dockerignore`:

```
__pycache__
*.pyc
*.pyo
.env
venv/
.pytest_cache
```

Build and test the image:

```
docker build -t job-board-backend ./backend
docker run -p 8000:8000 job-board-backend
```

Verify the API is reachable at `http://localhost:8000`.

Commit: `"feat: add backend Dockerfile"`

---

### Task 3 — Write the Frontend Dockerfile

The React frontend can be served in two ways:

**Option A: Development server (simpler, appropriate for this project)**

```dockerfile
FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
```

**Option B: Production build served by Nginx (multi-stage build)**

```dockerfile
# Stage 1: Build
FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: Serve
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
```

Implement Option A for now. Understand how Option B works and why it produces a smaller image.

Write a `frontend/.dockerignore`:

```
node_modules
dist
.env
```

Commit: `"feat: add frontend Dockerfile"`

---

### Task 4 — Write Docker Compose

In `docker-compose.yml`, define three services:

**backend** — your FastAPI app

**frontend** — your React app

**db** — official PostgreSQL image

```yaml
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
    depends_on:
      db:
        condition: service_healthy

  frontend:
    build: ./frontend
    ports:
      - "3000:5173"
    environment:
      - VITE_API_URL=http://localhost:8000

volumes:
  postgres_data:
```

Notice:

- The backend connects to `db:5432` — not `localhost`. Inside the Docker network, services reach each other by service name.
- `depends_on` with `service_healthy` ensures the database is ready before the backend starts.
- The `postgres_data` volume persists database data between restarts.

Commit: `"feat: add Docker Compose configuration"`

---

### Task 5 — Test the Full Stack

Run:

```
docker compose up --build
```

Verify:
- Frontend loads at `http://localhost:3000`
- Backend responds at `http://localhost:8000`
- Adding a job persists to PostgreSQL
- Stopping and restarting (`docker compose down && docker compose up`) retains the data

If it does not work, investigate using:

```
docker compose logs backend
docker compose logs frontend
docker compose logs db
docker ps
docker exec -it <container_id> sh
```

Commit: `"feat: verify full stack runs with Docker Compose"`

---

### Task 6 — Environment Variable Management

Create `.env.example`:

```
POSTGRES_USER=appuser
POSTGRES_PASSWORD=changeme
POSTGRES_DB=jobboard
```

Create `.env` (not committed to Git) with real values.

Docker Compose automatically reads `.env` from the same directory.

Verify: removing the `.env` file causes an error or uses defaults — not silently broken behavior.

Commit: `"feat: add environment variable configuration"`

---

### Task 7 — Container Debugging Practice

Practice the following debugging commands:

```bash
# View logs for a service
docker compose logs -f backend

# Shell into a running container
docker exec -it <container_name_or_id> sh

# View all running containers
docker ps

# View container resource usage
docker stats

# Inspect container network
docker network inspect <network_name>

# View image layers
docker history job-board-backend
```

Inside the backend container:
- Verify the `DATABASE_URL` environment variable is set
- Verify the application files are in the expected location
- Run `python -c "import fastapi; print(fastapi.__version__)"` to confirm dependencies

Write your findings in `DEBUGGING.md`.

Commit: `"docs: add container debugging notes"`

---

### Task 8 — Understand Image Size

Run:

```
docker images
```

Record the image sizes for your frontend and backend images.

Investigate:

1. What is the largest layer in the backend image? (`docker history job-board-backend`)
2. What would a multi-stage build change about the frontend image size?
3. Why does using `python:3.11-slim` instead of `python:3.11` reduce the image size?

Answer these in your README.

---

## Error Handling Requirements

### Container startup failures

The `depends_on` with health check prevents the backend from starting before the database is ready. Without this, the backend starts, tries to connect, fails, and crashes.

Verify: Remove the `depends_on` condition and observe what happens on first `docker compose up`. Then restore it.

### Environment variable missing

What happens if a required environment variable is missing from `.env`? The container should fail with a clear error — not silently run with broken configuration.

Test: Remove `POSTGRES_PASSWORD` from `.env` and observe the error message.

---

## Testing Requirements

### Manual tests

Document in `TESTING.md`:
- Full stack starts with `docker compose up`
- Data persists through `docker compose down && docker compose up`
- The backend cannot be reached at `db` from the host machine (only from within the network)
- Rebuilding images with `docker compose up --build` picks up code changes

### Health check verification

```
docker inspect --format='{{json .State.Health}}' <db_container>
```

Verify the health check passes before the backend starts.

---

## Git Requirements

**New rule this week:**

`.env` must NEVER be committed. Verify your `.gitignore` includes:

```
.env
*.env
```

Run `git status` before every commit and review what is staged.

---

## Security Requirements

**Never commit secrets**

- No passwords in `docker-compose.yml`
- No passwords in Dockerfiles
- `.env` in `.gitignore`
- `.env.example` committed with placeholder values

**Non-root user in containers (stretch)**

By default, processes inside Docker containers run as root. This is a security risk. In the stretch goals, run the application as a non-root user inside the container.

**Port exposure**

The database port (5432) should NOT be exposed to the host machine by default. It is only accessible within the Docker network. Only expose ports that users actually need to reach.

---



---

## Stretch Goals


Do NOT implement:
- Kubernetes
- Cloud deployment
- Multiple environments (dev/staging/prod)
```

---

## Definition of Done

```
[ ] docker compose up --build starts the entire application
[ ] Frontend accessible at http://localhost:3000
[ ] Backend API accessible at http://localhost:8000
[ ] Database data persists through container restarts
[ ] All configuration passed via environment variables
[ ] .env is in .gitignore and never committed
[ ] .env.example committed with placeholder values
[ ] .dockerignore files prevent unnecessary files from entering images
[ ] Database service not exposed on host ports
[ ] depends_on with health check prevents backend starting before DB is ready
[ ] Debugging exercise completed and answers written
[ ] README.md explains how to run the application, all services, and available commands
```

---


### Common Mistakes

- Committing `.env` to Git — this exposes passwords
- Listening on `localhost` inside a container — the server is unreachable
- Exposing the database port to the host unnecessarily — increases attack surface
- Not using a health check — the backend starts before the database is ready and crashes
- Copying all files including `node_modules` and `__pycache__` into the image — creates enormous, slow images

