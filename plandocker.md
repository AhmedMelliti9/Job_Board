# Project 08 — Containerized Application (Docker Plan & Requirements)

## 1. Project Overview

The Job Board application currently requires manual installation of Python, Node.js, and PostgreSQL with specific versions and configurations. This plan covers containerizing the Job Board application so that:

- The entire application runs with a single command: `docker compose up`
- New developers can run the app immediately with no local installation of Python or Node
- The development and production environments are consistent
- Database data persists between container restarts

---

## 2. Docker Fundamentals (Key Concepts)

- **Container vs Virtual Machine**: Containers share the host OS kernel, boot in milliseconds, are megabytes in size, and use process-level isolation with very low overhead.
- **Image vs Container**: An image is a read-only blueprint; a container is a running instance of an image.
- **Layers & Caching**: Each Dockerfile instruction creates a cached layer. Place rarely-changing instructions (like `pip install` / `npm ci`) near the top and frequently-changing instructions (`COPY . .`) near the bottom.
- **Ports**: Map container ports to host ports (e.g., `-p 8000:8000`) to reach containerized services from the host.
- **Environment Variables**: Never hardcode configuration in a Docker image; pass configuration at runtime via `-e` or `environment:` in Docker Compose.
- **Volumes**: Persist data outside containers (e.g., `postgres_data:/var/lib/postgresql/data`) so data survives container restarts.

---

## 3. Functional Requirements

| ID    | Requirement                                                                                  |
| ----- | -------------------------------------------------------------------------------------------- |
| FR-01 | The entire application starts with: `docker compose up`                                      |
| FR-02 | The frontend is accessible at `http://localhost:3000`                                        |
| FR-03 | The backend API is accessible at `http://localhost:8000`                                     |
| FR-04 | PostgreSQL is accessible within the Docker network (not exposed to host by default)          |
| FR-05 | Database data persists when containers are stopped and restarted                             |
| FR-06 | All configuration (database URL, API port, CORS origin) is passed via environment variables  |
| FR-07 | The frontend and backend can communicate inside the Docker network                           |
| FR-08 | A single `docker compose down` removes all containers                                        |
| FR-09 | Running `docker compose up --build` rebuilds images after code changes                       |

---

## 4. Non-Functional Requirements

| ID     | Requirement                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------ |
| NFR-01 | Docker images are kept small — use appropriate base images and multi-stage builds where applicable |
| NFR-02 | Unnecessary files (`node_modules`, `__pycache__`, `.env`) are excluded using `.dockerignore`     |
| NFR-03 | No secrets or credentials appear in any `Dockerfile` or `docker-compose.yml` committed to Git    |
| NFR-04 | Each service in Docker Compose has a meaningful name                                             |
| NFR-05 | The application behaves identically whether run with or without Docker                           |

---

## 5. Technical Requirements

### Must Use:
- Docker
- Docker Compose (v2 syntax: `docker compose`, not `docker-compose`)
- The existing Job Board application from Project 04 (or a fresh version with the same structure)

### Must NOT Use:
- Kubernetes (comes in Project 10)
- Cloud services
- Pre-built application Docker images — write your own Dockerfiles

---

## 6. Project Structure

```
Job_Board/
├── README.md
├── TESTING.md
├── DEBUGGING.md
├── docker-compose.yml
├── .env.example
├── .env                 # Local only — NEVER committed to Git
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

## 7. Implementation Plan — Task by Task (Strict Order)

### Task 1 — Verify Docker & Add `.dockerignore` Files

1. Verify Docker installation and running daemon:
   ```bash
   docker --version
   docker compose version
   docker run hello-world
   ```
2. Understand what happened when running `hello-world` (where the image came from and what ran inside it).
3. Ensure `.gitignore` includes `.env` and `*.env`.
4. Add `.dockerignore` files for `backend/` and `frontend/`.

**Commit:** `"chore: add .dockerignore files"`

---

### Task 2 — Write the Backend Dockerfile

In `backend/Dockerfile`, write a Dockerfile for the FastAPI application:

1. Start from an official Python base image (`python:3.11-slim`)
2. Set working directory (`WORKDIR /app`)
3. Copy `requirements.txt` first (before copying code, to leverage Docker layer caching)
4. Install dependencies (`RUN pip install --no-cache-dir -r requirements.txt`)
5. Copy application code (`COPY . .`)
6. Expose port `8000`
7. Define start command (`CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`)
   - `--host 0.0.0.0` is required so the server is reachable outside the container.

In `backend/.dockerignore`:
```
__pycache__
*.pyc
*.pyo
.env
venv/
.pytest_cache
```

Build and test the image:
```bash
docker build -t job-board-backend ./backend
docker run -p 8000:8000 job-board-backend
```
Verify the API is reachable at `http://localhost:8000`.

**Commit:** `"feat: add backend Dockerfile"`

---

### Task 3 — Write the Frontend Dockerfile

Implement **Option A (Development server)** in `frontend/Dockerfile`:
- Base image: `node:20-alpine`
- Working directory: `/app`
- Copy `package.json package-lock.json ./` and run `npm ci`
- Copy source code (`COPY . .`)
- Expose port `5173`
- Start command: `CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]`

*(Also understand **Option B: Multi-stage build with `nginx:alpine`** and why it produces a smaller production image.)*

In `frontend/.dockerignore`:
```
node_modules
dist
.env
```

**Commit:** `"feat: add frontend Dockerfile"`

---

### Task 4 — Write Docker Compose

In `docker-compose.yml`, define three services:

1. **`db`** (`postgres:15`):
   - Environment variables: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (referenced via `${...}` from `.env`)
   - Volume: `postgres_data:/var/lib/postgresql/data`
   - Healthcheck: `pg_isready -U ${POSTGRES_USER}` (`interval: 5s`, `timeout: 5s`, `retries: 5`)
   - Port `5432` is **not** exposed to the host by default.
2. **`backend`** (build `./backend`):
   - Ports: `"8000:8000"`
   - Environment: `DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}` (and CORS origin / API port env vars per FR-06 so `http://localhost:3000` is allowed)
   - `depends_on` `db` with `condition: service_healthy`
3. **`frontend`** (build `./frontend`):
   - Ports: `"3000:5173"`
   - Environment: `VITE_API_URL=http://localhost:8000`
4. Top-level `volumes:` declaring `postgres_data:`.

**Commit:** `"feat: add Docker Compose configuration"`

---

### Task 5 — Test the Full Stack

1. Run:
   ```bash
   docker compose up --build
   ```
2. Verify:
   - Frontend loads at `http://localhost:3000`
   - Backend responds at `http://localhost:8000`
   - Adding a job persists to PostgreSQL *(Note: ensure backend supports `DATABASE_URL` / PostgreSQL persistence if still using in-memory storage from Project 04)*
   - Stopping and restarting (`docker compose down && docker compose up`) retains the data
3. Investigate any issues using:
   - `docker compose logs backend` / `frontend` / `db`
   - `docker ps`
   - `docker exec -it <container_id> sh`

**Commit:** `"feat: verify full stack runs with Docker Compose"`

---

### Task 6 — Environment Variable Management

1. Create `.env.example` (committed to Git) with placeholder values:
   ```
   POSTGRES_USER=appuser
   POSTGRES_PASSWORD=changeme
   POSTGRES_DB=jobboard
   ```
2. Create `.env` (never committed to Git) with local values.
3. Verify that removing `.env` (or a required variable like `POSTGRES_PASSWORD`) fails clearly or does not silently run with broken configuration.

**Commit:** `"feat: add environment variable configuration"`

---

### Task 7 — Container Debugging Practice

Practice and record findings in `DEBUGGING.md`:
- `docker compose logs -f backend`
- `docker exec -it <container_name_or_id> sh`
- `docker ps`
- `docker stats`
- `docker network inspect <network_name>`
- `docker history job-board-backend`

Inside the backend container, verify:
- `DATABASE_URL` environment variable is set
- Application files are in `/app`
- Dependencies work: `python -c "import fastapi; print(fastapi.__version__)"`

**Commit:** `"docs: add container debugging notes"`

---

### Task 8 — Understand Image Size

1. Run `docker images` and record sizes for frontend and backend images.
2. Answer these questions in `README.md`:
   - What is the largest layer in the backend image? (`docker history job-board-backend`)
   - What would a multi-stage build change about the frontend image size?
   - Why does using `python:3.11-slim` instead of `python:3.11` reduce the image size?

---

## 8. Error Handling & Testing Requirements

### Error Handling Checks
- **Container startup failures**: Temporarily remove `depends_on` healthcheck condition, observe backend startup behavior against unready DB, then restore it.
- **Missing environment variable**: Remove `POSTGRES_PASSWORD` from `.env` and observe the clear error message.

### Manual Tests (Document in `TESTING.md`)
- Full stack starts with `docker compose up`
- Data persists through `docker compose down && docker compose up`
- `db` cannot be reached from the host machine (only within the Docker network)
- Rebuilding images with `docker compose up --build` picks up code changes

### Health Check Verification
```bash
docker inspect --format='{{json .State.Health}}' <db_container>
```
Verify the health check passes before `backend` starts.

---

## 9. Git & Security Requirements

### Git Rules
- `.env` must **NEVER** be committed.
- `.gitignore` must include:
  ```
  .env
  *.env
  ```
- Run `git status` before every commit and review what is staged.

### Security Rules
- No passwords or secrets in `docker-compose.yml` or `Dockerfile`s.
- `.env` in `.gitignore`; `.env.example` committed with placeholder values.
- Database port (`5432`) is NOT exposed to the host machine by default.
- *(Stretch)* Run application processes as a non-root user inside containers.

---

## 10. Stretch Goals & Constraints

### Stretch Goal (Optional)
- Run the application as a non-root user inside the container.

### Do NOT Implement
- Kubernetes
- Cloud deployment
- Multiple environments (dev/staging/prod)

---

## 11. Definition of Done

- [ ] `docker compose up --build` starts the entire application
- [ ] Frontend accessible at `http://localhost:3000`
- [ ] Backend API accessible at `http://localhost:8000`
- [ ] Database data persists through container restarts
- [ ] All configuration passed via environment variables
- [ ] `.env` is in `.gitignore` and never committed
- [ ] `.env.example` committed with placeholder values
- [ ] `.dockerignore` files prevent unnecessary files from entering images
- [ ] Database service not exposed on host ports
- [ ] `depends_on` with health check prevents backend starting before DB is ready
- [ ] Debugging exercise completed and answers written (`DEBUGGING.md`)
- [ ] `README.md` explains how to run the application, all services, and available commands
