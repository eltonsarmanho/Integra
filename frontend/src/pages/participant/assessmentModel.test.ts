import { describe, expect, it } from 'vitest';
import type { Question } from '../../api/types';
import { emptyDraft, itemCodeFromField, toAnswer, toggleOption, validateQuestion } from './assessmentModel';

const q = (over: Partial<Question>): Question => ({
  code: 'Q22',
  text: 'Pergunta sintética',
  type: 'MULTI_CHOICE',
  required: true,
  options: [
    { code: 'A', label: 'A' },
    { code: 'B', label: 'B', opens_text: true },
    { code: 'NONE', label: 'Nenhuma', exclusive: true },
  ],
  min: null,
  max: null,
  unit: null,
  allowed_states: ['ANSWERED'],
  ...over,
});

describe('modelo do diagnóstico', () => {
  it('opção exclusiva limpa as demais e vice-versa', () => {
    const m = q({});
    expect(toggleOption(m, ['A', 'B'], 'NONE', true)).toEqual(['NONE']);
    expect(toggleOption(m, ['NONE'], 'A', true)).toEqual(['A']);
  });
  it('exige texto quando a opção abre campo', () => {
    const m = q({});
    expect(validateQuestion(m, { ...emptyDraft(), options: ['B'] })).toMatch(/Descreva/);
    expect(validateQuestion(m, { ...emptyDraft(), options: ['B'], other: 'x' })).toBeNull();
  });
  it('pergunta obrigatória sem resposta é erro e opcional não é', () => {
    expect(validateQuestion(q({}), emptyDraft())).not.toBeNull();
    expect(validateQuestion(q({ required: false }), emptyDraft())).toBeNull();
  });
  it('monta a resposta por tipo', () => {
    expect(toAnswer(q({ type: 'NUMBER' }), { ...emptyDraft(), num: '7' })).toEqual({
      item_code: 'Q22',
      answer_state: 'ANSWERED',
      numeric_value: 7,
    });
    expect(toAnswer(q({ type: 'TIME_PAIR' }), { ...emptyDraft(), start: '23:00', end: '07:00' })?.time_pair).toEqual({
      start: '23:00',
      end: '07:00',
    });
    expect(toAnswer(q({ type: 'PHONE' }), { ...emptyDraft(), phone: '(11) 90000-0001' })?.phone_e164).toBe('+5511900000001');
  });
  it('liga o erro do servidor ao item pelo JSON Pointer', () => {
    const answers = [{ item_code: 'Q07', answer_state: 'ANSWERED' as const }, { item_code: 'Q09', answer_state: 'ANSWERED' as const }];
    expect(itemCodeFromField('/answers/1/option_code', answers, [])).toBe('Q09');
  });
});
