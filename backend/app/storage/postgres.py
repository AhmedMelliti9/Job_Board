import uuid
from typing import List, Optional
import psycopg
from psycopg.rows import dict_row
from app.models.job import Job, JobCreate


class PostgresJobStorage:
    """PostgreSQL-backed storage for jobs."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._init_db()

    def _get_connection(self) -> psycopg.Connection:
        return psycopg.connect(self.database_url, row_factory=dict_row)

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS jobs (
                        id VARCHAR(36) PRIMARY KEY,
                        title VARCHAR(100) NOT NULL,
                        department VARCHAR(50) NOT NULL,
                        location VARCHAR(50) NOT NULL,
                        description TEXT NOT NULL,
                        salary_range VARCHAR(50) NOT NULL,
                        is_open BOOLEAN NOT NULL DEFAULT TRUE
                    );
                    """
                )
            conn.commit()

    def _row_to_job(self, row: dict) -> Job:
        return Job(
            id=row["id"],
            title=row["title"],
            department=row["department"],
            location=row["location"],
            description=row["description"],
            salary_range=row["salary_range"],
            is_open=row["is_open"],
        )

    def get_all(
        self, department: Optional[str] = None, location: Optional[str] = None
    ) -> List[Job]:
        query = "SELECT id, title, department, location, description, salary_range, is_open FROM jobs"
        conditions = []
        params = []

        if department:
            conditions.append("LOWER(department) LIKE %s")
            params.append(f"%{department.strip().lower()}%")
        if location:
            conditions.append("LOWER(location) LIKE %s")
            params.append(f"%{location.strip().lower()}%")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                rows = cur.fetchall()
                return [self._row_to_job(row) for row in rows]

    def get_by_id(self, job_id: str) -> Optional[Job]:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, title, department, location, description, salary_range, is_open FROM jobs WHERE id = %s",
                    (job_id,),
                )
                row = cur.fetchone()
                return self._row_to_job(row) if row else None

    def create(self, job_data: JobCreate) -> Job:
        job_id = str(uuid.uuid4())
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO jobs (id, title, department, location, description, salary_range, is_open)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id, title, department, location, description, salary_range, is_open
                    """,
                    (
                        job_id,
                        job_data.title,
                        job_data.department,
                        job_data.location,
                        job_data.description,
                        job_data.salary_range,
                        True,
                    ),
                )
                row = cur.fetchone()
            conn.commit()
            return self._row_to_job(row)

    def close(self, job_id: str) -> Optional[Job]:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE jobs
                    SET is_open = FALSE
                    WHERE id = %s
                    RETURNING id, title, department, location, description, salary_range, is_open
                    """,
                    (job_id,),
                )
                row = cur.fetchone()
            conn.commit()
            return self._row_to_job(row) if row else None

    def delete(self, job_id: str) -> bool:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM jobs WHERE id = %s", (job_id,))
                deleted = cur.rowcount > 0
            conn.commit()
            return deleted

    def clear(self) -> None:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM jobs")
            conn.commit()
