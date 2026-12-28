import os
from typing import List, Optional, Protocol
from app.models.job import Job, JobCreate
from app.storage.in_memory import storage as in_memory_storage


class JobStorageProtocol(Protocol):
    def get_all(
        self, department: Optional[str] = None, location: Optional[str] = None
    ) -> List[Job]: ...
    def get_by_id(self, job_id: str) -> Optional[Job]: ...
    def create(self, job_data: JobCreate) -> Job: ...
    def close(self, job_id: str) -> Optional[Job]: ...
    def delete(self, job_id: str) -> bool: ...


def _get_default_storage() -> JobStorageProtocol:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        from app.storage.postgres import PostgresJobStorage

        return PostgresJobStorage(database_url)
    return in_memory_storage


class JobService:
    """Service layer handling business logic for job operations."""

    def __init__(self, job_storage: Optional[JobStorageProtocol] = None) -> None:
        self.storage = job_storage or _get_default_storage()

    def list_jobs(
        self, department: Optional[str] = None, location: Optional[str] = None
    ) -> List[Job]:
        return self.storage.get_all(department=department, location=location)

    def get_job(self, job_id: str) -> Optional[Job]:
        return self.storage.get_by_id(job_id)

    def create_job(self, job_data: JobCreate) -> Job:
        return self.storage.create(job_data)

    def close_job(self, job_id: str) -> Optional[Job]:
        return self.storage.close(job_id)

    def delete_job(self, job_id: str) -> bool:
        return self.storage.delete(job_id)


# Default service instance
job_service = JobService()
