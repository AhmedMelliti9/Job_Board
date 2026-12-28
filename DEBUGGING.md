# Container Debugging Notes

This document records the findings from practicing Docker and Docker Compose debugging commands on the containerized Job Board stack (Task 7).

---

## 1. Running Containers (`docker ps`)

All three services are running in the `job_board_default` network:

- `job_board-db-1` (`postgres:15`): status `Up (healthy)`, port `5432/tcp` (internal only — not exposed to host).
- `job_board-backend-1` (`job_board-backend`): status `Up`, mapped `0.0.0.0:8000->8000/tcp`.
- `job_board-frontend-1` (`job_board-frontend`): status `Up`, mapped `0.0.0.0:3000->5173/tcp`.

---

## 2. Service Logs (`docker compose logs -f backend`)

Running `docker compose logs --tail=15 backend` confirmed Uvicorn started cleanly and bound to all interfaces inside the container:

```text
INFO:     Started server process [1]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     172.20.0.1:54768 - "GET /jobs HTTP/1.1" 200 OK
```

---

## 3. Container Resource Usage (`docker stats`)

Observed resource usage snapshot (`docker stats --no-stream`):

| Container | Memory Usage | Memory % | PIDS |
|---|---|---|---|
| `job_board-backend-1` | `44.37MiB / 3.642GiB` | `1.19%` | `6` |
| `job_board-db-1` | `23.19MiB / 3.642GiB` | `0.62%` | `6` |
| `job_board-frontend-1` | `322.3MiB / 3.642GiB` | `8.64%` | `67` |

*(Note: `job_board-frontend-1` uses more memory because it runs the Node/Vite development server.)*

---

## 4. Network Inspection (`docker network inspect job_board_default`)

All three containers share the `job_board_default` bridge network (`172.20.0.0/16`) and communicate by service name (`db`, `backend`, `frontend`):

- `job_board-db-1` → `172.20.0.2/16`
- `job_board-frontend-1` → `172.20.0.3/16`
- `job_board-backend-1` → `172.20.0.4/16`

Because `db` is on the same Docker network, `backend` connects to `db:5432`, while `5432` remains unreachable from the host machine.

---

## 5. Health Check Inspection (`docker inspect --format='{{json .State.Health}}' job_board-db-1`)

Verified that PostgreSQL health checks pass before the backend starts:

```json
{"Status":"healthy","FailingStreak":0,"Log":[{"ExitCode":0,"Output":"/var/run/postgresql:5432 - accepting connections\n"}]}
```

---

## 6. Inspecting Inside the Backend Container (`docker exec -it job_board-backend-1 sh`)

1. **`DATABASE_URL` environment variable**:
   - Verified `DATABASE_URL` is set to `postgresql://<POSTGRES_USER>:<POSTGRES_PASSWORD>@db:5432/jobboard`.
2. **Application files in `/app`**:
   - Confirmed `/app` contains `Dockerfile`, `.dockerignore`, `.gitignore`, `requirements.txt`, `tests/`, and `app/` (`__init__.py`, `main.py`, `models/`, `routes/`, `services/`, `storage/`).
   - Confirmed `venv/` and local `.env` were excluded by `backend/.dockerignore`.
3. **Python dependencies**:
   - Ran `python -c "import fastapi; print(fastapi.__version__)"` → output: `0.170.0`.

---

## 7. Image Layers (`docker history job-board-backend`)

Key layers observed:
- Base Debian/Python runtime layers (`88MB` base OS + `48.9MB` Python build/runtime).
- `pip install --no-cache-dir -r requirements.txt` layer: `71.5MB`.
- `COPY . .` application code layer: `205kB` (kept at the bottom so code edits do not invalidate the `71.5MB` dependency layer).
