import { CommonModule } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [CommonModule, RouterLink, RouterLinkActive, RouterOutlet],
  templateUrl: './shell.component.html',
  styleUrl: './shell.component.scss'
})
export class ShellComponent {
  private readonly auth = inject(AuthService);

  readonly username = computed(() => this.auth.session()?.username ?? 'user');
  readonly role = computed(() => this.auth.session()?.role ?? 'USER');
  readonly isAdmin = computed(() => this.auth.isAdmin());

  logout(): void {
    this.auth.logout();
  }
}

