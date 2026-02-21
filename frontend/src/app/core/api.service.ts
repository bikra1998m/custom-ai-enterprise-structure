import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import {
  AdminUserDetail,
  AdminUserSummary,
  AdminStats,
  ApiResponse,
  AuthPayload,
  ChatRequest,
  ChatResponse,
  DocumentRecord,
  LoginRequest,
  RegisterRequest,
  SpringPage,
  TrainingJob,
  TrainingRequest
} from './models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  login(payload: LoginRequest): Observable<AuthPayload> {
    return this.http
      .post<ApiResponse<AuthPayload>>('/api/v1/auth/login', payload)
      .pipe(map((response) => response.data));
  }

  register(payload: RegisterRequest): Observable<AuthPayload> {
    return this.http
      .post<ApiResponse<AuthPayload>>('/api/v1/auth/register', payload)
      .pipe(map((response) => response.data));
  }

  chat(payload: ChatRequest): Observable<ChatResponse> {
    return this.http
      .post<ApiResponse<ChatResponse>>('/api/v1/chat', payload)
      .pipe(map((response) => response.data));
  }

  uploadDocument(file: File): Observable<DocumentRecord> {
    const formData = new FormData();
    formData.append('file', file);

    return this.http
      .post<ApiResponse<DocumentRecord>>('/api/v1/documents/upload', formData)
      .pipe(map((response) => response.data));
  }

  listDocuments(page = 0, size = 20): Observable<SpringPage<DocumentRecord>> {
    return this.http
      .get<ApiResponse<SpringPage<DocumentRecord>>>('/api/v1/documents', {
        params: { page, size }
      })
      .pipe(map((response) => response.data));
  }

  startWebTraining(payload: TrainingRequest): Observable<TrainingJob> {
    return this.http
      .post<ApiResponse<TrainingJob>>('/api/v1/training/web', payload)
      .pipe(map((response) => response.data));
  }

  listTrainingJobs(page = 0, size = 20): Observable<SpringPage<TrainingJob>> {
    return this.http
      .get<ApiResponse<SpringPage<TrainingJob>>>('/api/v1/training/jobs', {
        params: { page, size }
      })
      .pipe(map((response) => response.data));
  }

  adminStats(): Observable<AdminStats> {
    return this.http
      .get<ApiResponse<AdminStats>>('/api/v1/admin/stats')
      .pipe(map((response) => response.data));
  }

  adminListUsers(page = 0, size = 20, search = ''): Observable<SpringPage<AdminUserSummary>> {
    const params: Record<string, string | number> = { page, size };
    if (search.trim()) {
      params['search'] = search.trim();
    }
    return this.http
      .get<ApiResponse<SpringPage<AdminUserSummary>>>('/api/v1/admin/users', { params })
      .pipe(map((response) => response.data));
  }

  adminGetUserDetails(userId: string): Observable<AdminUserDetail> {
    return this.http
      .get<ApiResponse<AdminUserDetail>>(`/api/v1/admin/users/${userId}`)
      .pipe(map((response) => response.data));
  }

  adminModerateUser(userId: string, payload: { chatBlocked?: boolean; active?: boolean }): Observable<AdminUserSummary> {
    return this.http
      .patch<ApiResponse<AdminUserSummary>>(`/api/v1/admin/users/${userId}/moderation`, payload)
      .pipe(map((response) => response.data));
  }

  adminDeleteUser(userId: string): Observable<Record<string, unknown>> {
    return this.http
      .delete<ApiResponse<Record<string, unknown>>>(`/api/v1/admin/users/${userId}`)
      .pipe(map((response) => response.data));
  }

  adminListDocuments(page = 0, size = 20, status = ''): Observable<SpringPage<DocumentRecord>> {
    const params: Record<string, string | number> = { page, size };
    if (status.trim()) {
      params['status'] = status.trim();
    }
    return this.http
      .get<ApiResponse<SpringPage<DocumentRecord>>>('/api/v1/admin/documents', { params })
      .pipe(map((response) => response.data));
  }

  adminDeleteDocument(documentId: string): Observable<Record<string, unknown>> {
    return this.http
      .delete<ApiResponse<Record<string, unknown>>>(`/api/v1/admin/documents/${documentId}`)
      .pipe(map((response) => response.data));
  }

  adminListTrainingJobs(page = 0, size = 20): Observable<SpringPage<TrainingJob>> {
    return this.http
      .get<ApiResponse<SpringPage<TrainingJob>>>('/api/v1/admin/training/jobs', {
        params: { page, size }
      })
      .pipe(map((response) => response.data));
  }

  adminDeleteTrainingJob(trainingJobId: string, removeSourceData = false): Observable<Record<string, unknown>> {
    return this.http
      .delete<ApiResponse<Record<string, unknown>>>(`/api/v1/admin/training/jobs/${trainingJobId}`, {
        params: { removeSourceData }
      })
      .pipe(map((response) => response.data));
  }

  adminDeleteTrainingSource(url: string): Observable<Record<string, unknown>> {
    return this.http
      .delete<ApiResponse<Record<string, unknown>>>('/api/v1/admin/training/source', {
        params: { url }
      })
      .pipe(map((response) => response.data));
  }

  adminClearMemory(payload?: {
    clearDocuments?: boolean;
    clearWebContent?: boolean;
    clearTrainingJobs?: boolean;
    clearChatHistory?: boolean;
  }): Observable<Record<string, unknown>> {
    return this.http
      .post<ApiResponse<Record<string, unknown>>>('/api/v1/admin/memory/clear', null, {
        params: {
          clearDocuments: payload?.clearDocuments ?? true,
          clearWebContent: payload?.clearWebContent ?? true,
          clearTrainingJobs: payload?.clearTrainingJobs ?? true,
          clearChatHistory: payload?.clearChatHistory ?? true
        }
      })
      .pipe(map((response) => response.data));
  }
}

