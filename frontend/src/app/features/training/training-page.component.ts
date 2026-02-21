import { CommonModule, DatePipe } from '@angular/common';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { interval } from 'rxjs';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ApiService } from '../../core/api.service';
import { AdminStats, AdminUserDetail, AdminUserSummary, DocumentRecord, TrainingJob } from '../../core/models';
import { getApiErrorMessage } from '../../core/http-error.util';

type TrainingForm = FormGroup<{
  url: FormControl<string>;
  depth: FormControl<number>;
  maxPages: FormControl<number>;
}>;

@Component({
  selector: 'app-training-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, DatePipe],
  templateUrl: './training-page.component.html',
  styleUrl: './training-page.component.scss'
})
export class TrainingPageComponent {
  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  readonly form: TrainingForm = new FormGroup({
    url: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required]
    }),
    depth: new FormControl(1, {
      nonNullable: true,
      validators: [Validators.required, Validators.min(1), Validators.max(5)]
    }),
    maxPages: new FormControl(3, {
      nonNullable: true,
      validators: [Validators.required, Validators.min(1), Validators.max(100)]
    })
  });

  readonly jobs = signal<TrainingJob[]>([]);
  readonly users = signal<AdminUserSummary[]>([]);
  readonly documents = signal<DocumentRecord[]>([]);
  readonly stats = signal<AdminStats | null>(null);
  readonly selectedUserDetail = signal<AdminUserDetail | null>(null);

  readonly busy = signal(false);
  readonly loading = signal(false);
  readonly message = signal('');
  readonly error = signal('');

  constructor() {
    this.loadAll();
    interval(8000)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.loadAll());
  }

  startTraining(): void {
    if (this.form.invalid || this.busy()) {
      this.form.markAllAsTouched();
      return;
    }

    this.busy.set(true);
    this.message.set('');
    this.error.set('');

    this.api.startWebTraining(this.form.getRawValue()).subscribe({
      next: (job) => {
        this.busy.set(false);
        this.message.set(`Training started. Job id: ${job.id}`);
        this.loadAll();
      },
      error: (err: unknown) => {
        this.busy.set(false);
        this.error.set(getApiErrorMessage(err, 'Failed to start training'));
      }
    });
  }

  loadAll(): void {
    if (this.loading()) {
      return;
    }

    this.loading.set(true);
    this.error.set('');

    this.api.adminListTrainingJobs(0, 30).subscribe({
      next: (page) => {
        this.jobs.set(page.content || []);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to load training jobs'));
      }
    });

    this.api.adminListUsers(0, 30).subscribe({
      next: (page) => {
        this.users.set(page.content || []);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to load users'));
      }
    });

    this.api.adminListDocuments(0, 30).subscribe({
      next: (page) => {
        this.documents.set(page.content || []);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to load documents'));
      }
    });

    this.api.adminStats().subscribe({
      next: (stats) => {
        this.stats.set(stats);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.error.set(getApiErrorMessage(err, 'Failed to load admin stats'));
      }
    });
  }

  deleteTrainingJob(job: TrainingJob, removeSourceData = false): void {
    this.api.adminDeleteTrainingJob(job.id, removeSourceData).subscribe({
      next: () => {
        this.message.set(`Deleted training job ${job.id}`);
        this.loadAll();
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to delete training job'));
      }
    });
  }

  deleteTrainingSource(url: string): void {
    this.api.adminDeleteTrainingSource(url).subscribe({
      next: () => {
        this.message.set(`Deleted vectors for source: ${url}`);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to delete training source'));
      }
    });
  }

  deleteDocument(documentId: string): void {
    this.api.adminDeleteDocument(documentId).subscribe({
      next: () => {
        this.message.set(`Deleted document ${documentId}`);
        this.loadAll();
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to delete document'));
      }
    });
  }

  moderateUser(user: AdminUserSummary, patch: { chatBlocked?: boolean; active?: boolean }): void {
    this.api.adminModerateUser(user.id, patch).subscribe({
      next: () => {
        this.message.set(`Updated moderation for ${user.username}`);
        this.loadAll();
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to update user moderation'));
      }
    });
  }

  viewUserDetails(userId: string): void {
    this.api.adminGetUserDetails(userId).subscribe({
      next: (detail) => {
        this.selectedUserDetail.set(detail);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to load user details'));
      }
    });
  }

  clearSelectedUserDetails(): void {
    this.selectedUserDetail.set(null);
  }

  deleteUser(user: AdminUserSummary): void {
    this.api.adminDeleteUser(user.id).subscribe({
      next: () => {
        this.message.set(`Deleted user ${user.username}`);
        if (this.selectedUserDetail()?.id === user.id) {
          this.selectedUserDetail.set(null);
        }
        this.loadAll();
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Failed to delete user'));
      }
    });
  }

  clearMemory(): void {
    this.api
      .adminClearMemory({
        clearDocuments: true,
        clearWebContent: true,
        clearTrainingJobs: true,
        clearChatHistory: true
      })
      .subscribe({
        next: () => {
          this.message.set('Cleared AI memory, training jobs, documents and chat history');
          this.loadAll();
        },
        error: (err: unknown) => {
          this.error.set(getApiErrorMessage(err, 'Failed to clear memory'));
        }
      });
  }
}

