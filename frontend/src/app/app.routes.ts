import { Routes } from '@angular/router';
import { LoginPageComponent } from './features/auth/login-page.component';
import { ChatPageComponent } from './features/chat/chat-page.component';
import { DocumentsPageComponent } from './features/documents/documents-page.component';
import { ShellComponent } from './features/shell/shell.component';
import { TrainingPageComponent } from './features/training/training-page.component';
import { adminGuard } from './core/admin.guard';
import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    component: LoginPageComponent
  },
  {
    path: '',
    component: ShellComponent,
    canActivate: [authGuard],
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'chat' },
      { path: 'chat', component: ChatPageComponent },
      { path: 'documents', component: DocumentsPageComponent },
      { path: 'training', component: TrainingPageComponent, canActivate: [adminGuard] }
    ]
  },
  {
    path: '**',
    redirectTo: ''
  }
];

