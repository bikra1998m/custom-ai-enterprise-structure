"""
Training job management
"""
import logging
from typing import Dict, Optional, List
from uuid import UUID
from datetime import datetime
from dataclasses import dataclass, field

from app.core.constants import TrainingStatus, JobType

logger = logging.getLogger(__name__)


@dataclass
class TrainingJob:
    """Training job data class"""
    id: UUID
    job_type: str
    status: str = TrainingStatus.PENDING
    progress: int = 0
    documents_processed: int = 0
    chunks_created: int = 0
    source_url: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Dict = field(default_factory=dict)


class TrainingManager:
    """Manages training jobs"""

    def __init__(self):
        self._jobs: Dict[str, TrainingJob] = {}

    def create_job(self, job_type: str, source_url: Optional[str] = None,
                   metadata: Optional[Dict] = None) -> TrainingJob:
        """Create a new training job"""
        from uuid import uuid4

        job = TrainingJob(
            id=uuid4(),
            job_type=job_type,
            source_url=source_url,
            metadata=metadata or {}
        )
        self._jobs[str(job.id)] = job
        logger.info(f"Created training job: {job.id}")
        return job

    def get_job(self, job_id: str) -> Optional[TrainingJob]:
        """Get a training job by ID"""
        return self._jobs.get(job_id)

    def update_job(self, job_id: str, **kwargs) -> Optional[TrainingJob]:
        """Update a training job"""
        job = self._jobs.get(job_id)
        if job:
            for key, value in kwargs.items():
                if hasattr(job, key):
                    setattr(job, key, value)
            logger.debug(f"Updated job {job_id}: {kwargs}")
        return job

    def start_job(self, job_id: str) -> Optional[TrainingJob]:
        """Mark job as started"""
        return self.update_job(
            job_id,
            status=TrainingStatus.PROCESSING,
            started_at=datetime.utcnow()
        )

    def complete_job(self, job_id: str, chunks_created: int = 0) -> Optional[TrainingJob]:
        """Mark job as completed"""
        return self.update_job(
            job_id,
            status=TrainingStatus.COMPLETED,
            progress=100,
            chunks_created=chunks_created,
            completed_at=datetime.utcnow()
        )

    def fail_job(self, job_id: str, error_message: str) -> Optional[TrainingJob]:
        """Mark job as failed"""
        return self.update_job(
            job_id,
            status=TrainingStatus.FAILED,
            error_message=error_message,
            completed_at=datetime.utcnow()
        )

    def list_jobs(self, status: Optional[str] = None) -> List[TrainingJob]:
        """List all jobs, optionally filtered by status"""
        jobs = list(self._jobs.values())
        if status:
            jobs = [j for j in jobs if j.status == status]
        return sorted(jobs, key=lambda j: j.created_at, reverse=True)


training_manager = TrainingManager()