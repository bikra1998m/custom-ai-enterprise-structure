import { computed, inject, Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import { map, Observable } from 'rxjs';
import { ApiService } from './api.service';
import { AuthPayload, AuthSession, LoginRequest, RegisterRequest } from './models';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly storageKey = 'customai.session';
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  private readonly sessionSignal = signal<AuthSession | null>(this.restoreSession());

  readonly session = computed(() => this.sessionSignal());
  readonly isAuthenticated = computed(() => this.sessionSignal() !== null);
  readonly isAdmin = computed(() => this.sessionSignal()?.role === 'ADMIN');

  login(payload: LoginRequest): Observable<AuthSession> {
    return this.api.login(payload).pipe(map((result) => this.persistSession(result)));
  }

  register(payload: RegisterRequest): Observable<AuthSession> {
    return this.api.register(payload).pipe(map((result) => this.persistSession(result)));
  }

  logout(redirect = true): void {
    this.sessionSignal.set(null);
    localStorage.removeItem(this.storageKey);

    if (redirect) {
      void this.router.navigate(['/login']);
    }
  }

  authToken(): string | null {
    return this.sessionSignal()?.token ?? null;
  }

  private persistSession(payload: AuthPayload): AuthSession {
    const session: AuthSession = {
      token: payload.token,
      username: payload.username,
      role: (payload.role || 'USER').toUpperCase()
    };

    this.sessionSignal.set(session);
    localStorage.setItem(this.storageKey, JSON.stringify(session));
    return session;
  }

  private restoreSession(): AuthSession | null {
    const raw = localStorage.getItem(this.storageKey);
    if (!raw) {
      return null;
    }

    try {
      const parsed = JSON.parse(raw) as AuthSession;
      if (!parsed?.token || !parsed?.username) {
        return null;
      }

      return {
        token: parsed.token,
        username: parsed.username,
        role: (parsed.role || 'USER').toUpperCase()
      };
    } catch {
      return null;
    }
  }
}

