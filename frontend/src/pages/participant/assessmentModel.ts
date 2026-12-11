import type { AnswerState, FormAnswer, Question } from '../../api/types';

/** Estado de edição de uma pergunta. Fica só em memória. */
export interface Draft {
  state: AnswerState;
  option: string;
  options: string[];
  num: string;
  time: string;
  start: string;
  end: string;
  phone: string;
  other: string;
}

export const emptyDraft = (): Draft => ({
  state: 'ANSWERED',
  option: '',
  options: [],
  num: '',
  time: '',
  start: '',
  end: '',
  phone: '',
  other: '',
});

export function draftFromSaved(a: FormAnswer): Draft {
  return {
    ...emptyDraft(),
    state: a.answer_state,
    option: a.option_code ?? '',
    options: a.option_codes ?? [],
    num: a.numeric_value !== undefined ? String(a.numeric_value) : '',
    time: a.time_value ?? '',
    start: a.time_pair?.start ?? '',
    end: a.time_pair?.end ?? '',
    phone: a.phone_e164 ?? '',
    other: a.other_text ?? '',
  };
}

export function toE164(raw: string): string {
  const d = raw.replace(/\D/g, '');
  if (d.length === 10 || d.length === 11) return `+55${d}`;
  return `+${d}`;
}

function opensText(q: Question, codes: string[]): boolean {
  return q.options.some((o) => o.opens_text && codes.includes(o.code));
}

function hasValue(q: Question, d: Draft): boolean {
  switch (q.type) {
    case 'SINGLE_CHOICE':
      return d.option !== '';
    case 'MULTI_CHOICE':
      return d.options.length > 0;
    case 'NUMBER':
      return d.num.trim() !== '' && Number.isFinite(Number(d.num));
    case 'TIME':
      return d.time !== '';
    case 'TIME_PAIR':
      return d.start !== '' && d.end !== '';
    case 'PHONE':
      return d.phone.replace(/\D/g, '').length > 0;
    case 'DISPLAY_ONLY':
      return true;
  }
}

/** Devolve a mensagem de erro de uma pergunta, ou null quando está válida. */
export function validateQuestion(q: Question, d: Draft): string | null {
  if (q.type === 'DISPLAY_ONLY') return null;
  if (d.state !== 'ANSWERED') return q.allowed_states.includes(d.state) ? null : 'Esta forma de resposta não é permitida aqui.';
  if (!hasValue(q, d)) return q.required ? 'Responda esta pergunta para continuar.' : null;
  if (q.type === 'NUMBER') {
    const n = Number(d.num);
    if (q.min !== null && n < q.min) return `O valor mínimo é ${q.min}.`;
    if (q.max !== null && n > q.max) return `O valor máximo é ${q.max}.`;
  }
  if (q.type === 'PHONE') {
    const len = d.phone.replace(/\D/g, '').length;
    if (len < 10 || len > 13) return 'Informe o telefone com DDD.';
  }
  const picked = q.type === 'SINGLE_CHOICE' ? [d.option] : q.type === 'MULTI_CHOICE' ? d.options : [];
  if (opensText(q, picked) && d.other.trim() === '') return 'Descreva a opção escolhida.';
  return null;
}

/** Monta a resposta enviada ao servidor, ou null quando a pergunta não gera resposta. */
export function toAnswer(q: Question, d: Draft): FormAnswer | null {
  if (q.type === 'DISPLAY_ONLY') return null;
  if (d.state !== 'ANSWERED') return { item_code: q.code, answer_state: d.state };
  if (!hasValue(q, d)) {
    return q.allowed_states.includes('SKIPPED') ? { item_code: q.code, answer_state: 'SKIPPED' } : null;
  }
  const base: FormAnswer = { item_code: q.code, answer_state: 'ANSWERED' };
  switch (q.type) {
    case 'SINGLE_CHOICE':
      base.option_code = d.option;
      if (opensText(q, [d.option])) base.other_text = d.other.trim();
      break;
    case 'MULTI_CHOICE':
      base.option_codes = d.options;
      if (opensText(q, d.options)) base.other_text = d.other.trim();
      break;
    case 'NUMBER':
      base.numeric_value = Number(d.num);
      break;
    case 'TIME':
      base.time_value = d.time;
      break;
    case 'TIME_PAIR':
      base.time_pair = { start: d.start, end: d.end };
      break;
    case 'PHONE':
      base.phone_e164 = toE164(d.phone);
      break;
  }
  return base;
}

/** Alterna uma opção de múltipla escolha respeitando as opções exclusivas. */
export function toggleOption(q: Question, current: string[], code: string, on: boolean): string[] {
  const opt = q.options.find((o) => o.code === code);
  if (!on) return current.filter((c) => c !== code);
  if (opt?.exclusive) return [code];
  const exclusive = new Set(q.options.filter((o) => o.exclusive).map((o) => o.code));
  return [...current.filter((c) => !exclusive.has(c)), code];
}

/** Descobre a que pergunta se refere um erro de campo (JSON Pointer ou código do item). */
export function itemCodeFromField(field: string, submitted: FormAnswer[], questions: Question[]): string | null {
  const m = /\/answers\/(\d+)/.exec(field);
  if (m) return submitted[Number(m[1])]?.item_code ?? null;
  const known = questions.map((q) => q.code).sort((a, b) => b.length - a.length);
  return known.find((c) => field === c || field.split(/[/.]/).includes(c)) ?? null;
}
