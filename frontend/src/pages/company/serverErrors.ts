import { ApiError, messageForError, messageForFieldCode } from '../../api/errors';

export interface FormFeedback {
  /** Mensagens por nome de campo (último trecho do JSON Pointer). */
  fields: Record<string, string>;
  /** Mensagem geral do formulário. */
  general: string;
  /** Mensagens de erros de campo que não foram associadas a um campo conhecido. */
  extra: string[];
}

export function feedbackFromError(err: unknown, knownFields: string[]): FormFeedback {
  const fb: FormFeedback = { fields: {}, general: messageForError(err), extra: [] };
  if (err instanceof ApiError) {
    for (const fe of err.errors) {
      const last = fe.field.split(/[/.]/).filter(Boolean).pop() ?? '';
      const msg = messageForFieldCode(fe.code);
      if (knownFields.includes(last)) fb.fields[last] = msg;
      else if (!fb.extra.includes(msg)) fb.extra.push(msg);
    }
  }
  return fb;
}
