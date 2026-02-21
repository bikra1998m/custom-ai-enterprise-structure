import { CommonModule, DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { finalize } from 'rxjs';
import { ApiService } from '../../core/api.service';
import { DocumentRecord } from '../../core/models';
import { getApiErrorMessage } from '../../core/http-error.util';

@Component({
  selector: 'app-documents-page',
  standalone: true,
  imports: [CommonModule, DatePipe],
  templateUrl: './documents-page.component.html',
  styleUrl: './documents-page.component.scss'
})
export class DocumentsPageComponent {
  private readonly api = inject(ApiService);

  readonly records = signal<DocumentRecord[]>([]);
  readonly selectedFile = signal<File | null>(null);
  readonly busy = signal(false);
  readonly loading = signal(false);
  readonly message = signal('');
  readonly error = signal('');

  constructor() {
    this.refresh();
  }

  onFileSelected(event: Event): void {
    const target = event.target as HTMLInputElement;
    const file = target.files?.[0] ?? null;
    this.selectedFile.set(file);
  }

  upload(): void {
    const file = this.selectedFile();
    if (!file || this.busy()) {
      return;
    }

    this.busy.set(true);
    this.message.set('');
    this.error.set('');

    this.api
      .uploadDocument(file)
      .pipe(finalize(() => this.busy.set(false)))
      .subscribe({
        next: (document) => {
          this.message.set(`Uploaded ${document.originalFilename}. Processing status: ${document.status}`);
          this.selectedFile.set(null);
          this.refresh();
        },
        error: (err: unknown) => {
          this.error.set(getApiErrorMessage(err, 'Upload failed'));
        }
      });
  }

  refresh(): void {
    if (this.loading()) {
      return;
    }

    this.loading.set(true);
    this.error.set('');

    this.api
      .listDocuments(0, 25)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (page) => {
          this.records.set(page.content || []);
        },
        error: (err: unknown) => {
          this.error.set(getApiErrorMessage(err, 'Failed to load documents'));
        }
      });
  }
}

