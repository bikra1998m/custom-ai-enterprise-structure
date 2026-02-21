import { HttpErrorResponse } from '@angular/common/http';

export function getApiErrorMessage(error: unknown, fallback = 'Request failed'): string {
  if (!(error instanceof HttpErrorResponse)) {
    return fallback;
  }

  if (typeof error.error === 'string' && error.error.trim().length > 0) {
    return error.error;
  }

  const body = error.error as { error?: string; message?: string } | null;
  if (body?.error) {
    return body.error;
  }
  if (body?.message) {
    return body.message;
  }

  if (error.status > 0) {
    return `HTTP ${error.status}: ${error.statusText || fallback}`;
  }

  return fallback;
}

