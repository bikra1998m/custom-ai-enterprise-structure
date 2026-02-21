import { CommonModule } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { finalize } from 'rxjs';
import { ApiService } from '../../core/api.service';
import { ChatRequest, ChatSource } from '../../core/models';
import { getApiErrorMessage } from '../../core/http-error.util';

interface ChatItem {
  role: 'user' | 'assistant';
  text: string;
  sources: ChatSource[];
}

type ChatForm = FormGroup<{
  message: FormControl<string>;
  temperature: FormControl<number>;
  topK: FormControl<number>;
  detailed: FormControl<boolean>;
}>;

@Component({
  selector: 'app-chat-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './chat-page.component.html',
  styleUrl: './chat-page.component.scss'
})
export class ChatPageComponent {
  private readonly api = inject(ApiService);

  readonly form: ChatForm = new FormGroup({
    message: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.minLength(2)]
    }),
    temperature: new FormControl(0.7, {
      nonNullable: true,
      validators: [Validators.min(0), Validators.max(2)]
    }),
    topK: new FormControl(10, {
      nonNullable: true,
      validators: [Validators.min(1), Validators.max(20)]
    }),
    detailed: new FormControl(true, {
      nonNullable: true
    })
  });

  readonly sessionId = signal<string | undefined>(undefined);
  readonly messages = signal<ChatItem[]>([]);
  readonly busy = signal(false);
  readonly error = signal('');

  send(): void {
    if (this.form.invalid || this.busy()) {
      this.form.markAllAsTouched();
      return;
    }

    const payload: ChatRequest = {
      message: this.form.controls.message.value.trim(),
      temperature: this.form.controls.temperature.value,
      topK: this.form.controls.topK.value,
      detailed: this.form.controls.detailed.value,
      maxTokens: this.form.controls.detailed.value ? 1600 : 900,
      sessionId: this.sessionId()
    };

    if (!payload.message) {
      return;
    }

    this.error.set('');
    this.pushMessage({
      role: 'user',
      text: payload.message,
      sources: []
    });

    this.form.controls.message.reset('');
    this.busy.set(true);

    this.api
      .chat(payload)
      .pipe(finalize(() => this.busy.set(false)))
      .subscribe({
        next: (response) => {
          this.sessionId.set(response.sessionId);
          this.pushMessage({
            role: 'assistant',
            text: response.response,
            sources: response.sources || []
          });
        },
        error: (err: unknown) => {
          this.error.set(getApiErrorMessage(err, 'Chat request failed'));
        }
      });
  }

  clearConversation(): void {
    this.messages.set([]);
    this.sessionId.set(undefined);
    this.error.set('');
  }

  private pushMessage(item: ChatItem): void {
    this.messages.update((current) => [...current, item]);
  }
}

