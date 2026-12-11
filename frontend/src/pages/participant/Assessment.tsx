import { useCallback, useEffect, useState } from 'react';
import { ApiError, messageForError, messageForFieldCode } from '../../api/errors';
import {
  completeAssessment,
  getCurrentAssessment,
  restartAssessment,
  saveModule,
} from '../../api/participant';
import type { ApprovedMessage, AssessmentSession, AssessmentSummary, FormAnswer, Question } from '../../api/types';
import { Alert, focusFirst, Progress, Spinner, useFocusOnChange } from '../../components/ui';
import { formatDateTime } from '../../lib/format';
import {
  draftFromSaved,
  emptyDraft,
  itemCodeFromField,
  toAnswer,
  toggleOption,
  validateQuestion,
  type Draft,
} from './assessmentModel';

type Screen =
  | { kind: 'loading' }
  | { kind: 'error'; message: string; code: string | null }
  | { kind: 'form' }
  | { kind: 'ready_to_complete' }
  | { kind: 'paused' }
  | { kind: 'summary'; summary: AssessmentSummary };

export function Assessment({ onNeedConsent }: { onNeedConsent: () => void }) {
  const [session, setSession] = useState<AssessmentSession | null>(null);
  const [screen, setScreen] = useState<Screen>({ kind: 'loading' });
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [infoMessages, setInfoMessages] = useState<ApprovedMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [confirmRestart, setConfirmRestart] = useState(false);
  const headingRef = useFocusOnChange(`${screen.kind}-${session?.current_module?.code ?? ''}`);

  const apply = useCallback((s: AssessmentSession) => {
    setSession(s);
    const d: Record<string, Draft> = {};
    for (const a of s.saved_answers) d[a.item_code] = draftFromSaved(a);
    setDrafts(d);
    setErrors({});
    setFormError(null);
    if (s.status === 'COMPLETED' || (s.current_module === null && s.modules.length > 0)) {
      setScreen({ kind: 'ready_to_complete' });
    } else {
      setScreen({ kind: 'form' });
    }
  }, []);

  const load = useCallback(async () => {
    setScreen({ kind: 'loading' });
    try {
      apply(await getCurrentAssessment());
    } catch (err) {
      setScreen({ kind: 'error', message: messageForError(err), code: err instanceof ApiError ? err.code : null });
    }
  }, [apply]);

  useEffect(() => {
    void load();
  }, [load]);

  if (screen.kind === 'loading') return <Spinner label="Carregando o diagnóstico" />;

  if (screen.kind === 'error') {
    return (
      <div className="card">
        <h1 ref={headingRef} tabIndex={-1}>
          Diagnóstico inicial
        </h1>
        <Alert>{screen.message}</Alert>
        <div className="actions">
          {screen.code === 'consent_required' ? (
            <button type="button" className="btn btn-primary" onClick={onNeedConsent}>
              Ir para o Termo
            </button>
          ) : null}
          <button type="button" className="btn" onClick={() => void load()}>
            Tentar de novo
          </button>
        </div>
      </div>
    );
  }

  if (screen.kind === 'paused') {
    return (
      <div className="card">
        <h1 ref={headingRef} tabIndex={-1}>
          Progresso salvo
        </h1>
        <p>
          O que você respondeu até aqui está guardado com segurança. Para continuar depois, abra o seu link de convite outra vez
          e confirme o CPF. Você retoma exatamente de onde parou.
          {session ? ` O prazo para concluir vai até ${formatDateTime(session.expires_at)}.` : ''}
        </p>
        <button type="button" className="btn" onClick={() => void load()}>
          Continuar agora
        </button>
      </div>
    );
  }

  if (screen.kind === 'summary') {
    const s = screen.summary;
    return (
      <section className="card" aria-labelledby="resumo-titulo">
        <h1 id="resumo-titulo" ref={headingRef} tabIndex={-1}>
          Diagnóstico concluído
        </h1>
        <p className="card-desc">Concluído em {formatDateTime(s.completed_at)}. Este resumo é visível só para você.</p>
        {s.epworth ? (
          <p>
            Sonolência diurna (escala de Epworth): <strong>{s.epworth.display}</strong>
          </p>
        ) : null}
        <p>Módulos concluídos: {s.modules_completed.join(', ')}.</p>
        {s.messages.map((m, i) => (
          <Alert key={m.message_ref ?? i} kind="info">
            {m.text}
          </Alert>
        ))}
        <button type="button" className="btn" onClick={() => window.print()}>
          Imprimir resumo
        </button>
      </section>
    );
  }

  if (!session) return null;

  async function finish() {
    if (!session) return;
    setBusy(true);
    setFormError(null);
    try {
      setScreen({ kind: 'summary', summary: await completeAssessment(session.assessment_ref) });
    } catch (err) {
      setFormError(messageForError(err));
    } finally {
      setBusy(false);
    }
  }

  async function restart() {
    if (!session) return;
    setBusy(true);
    try {
      apply(await restartAssessment(session.assessment_ref));
      setConfirmRestart(false);
    } catch (err) {
      setFormError(messageForError(err));
    } finally {
      setBusy(false);
    }
  }

  if (screen.kind === 'ready_to_complete') {
    return (
      <section className="card" aria-labelledby="fim-titulo">
        <h1 id="fim-titulo" ref={headingRef} tabIndex={-1}>
          Tudo respondido
        </h1>
        <p>Você concluiu todos os módulos. Finalize para ver o seu resumo.</p>
        {infoMessages.map((m, i) => (
          <Alert key={m.message_ref ?? i} kind="info">
            {m.text}
          </Alert>
        ))}
        {formError ? <Alert>{formError}</Alert> : null}
        <div className="actions">
          <button type="button" className="btn btn-primary" onClick={() => void finish()} disabled={busy}>
            {busy ? 'Finalizando' : 'Finalizar diagnóstico'}
          </button>
        </div>
      </section>
    );
  }

  const mod = session.current_module;
  const completed = session.modules.filter((m) => m.status === 'COMPLETED').length;
  const total = mod?.total ?? session.modules.length;

  function setDraft(code: string, patch: Partial<Draft>) {
    setDrafts((d) => ({ ...d, [code]: { ...(d[code] ?? emptyDraft()), ...patch } }));
    setErrors((e) => {
      if (!(code in e)) return e;
      const { [code]: _removed, ...rest } = e;
      return rest;
    });
  }

  function validate(): { answers: FormAnswer[]; ok: boolean } {
    const errs: Record<string, string> = {};
    const answers: FormAnswer[] = [];
    for (const q of session!.items) {
      const d = drafts[q.code] ?? emptyDraft();
      const msg = validateQuestion(q, d);
      if (msg) errs[q.code] = msg;
      const a = toAnswer(q, d);
      if (a) answers.push(a);
    }
    setErrors(errs);
    const first = session!.items.find((q) => errs[q.code]);
    if (first) focusFirst([`q-${first.code}`]);
    return { answers, ok: Object.keys(errs).length === 0 };
  }

  async function save(thenPause: boolean) {
    if (!session || !mod) return;
    setFormError(null);
    const { answers, ok } = validate();
    if (!ok) {
      setFormError(
        thenPause
          ? 'Para guardar este módulo, responda as perguntas indicadas. Os módulos já concluídos continuam salvos.'
          : 'Revise as perguntas indicadas antes de continuar.',
      );
      return;
    }
    setBusy(true);
    try {
      const result = await saveModule(session.assessment_ref, mod.code, session.catalog_version, answers);
      setInfoMessages(result.messages);
      if (thenPause) {
        setScreen({ kind: 'paused' });
        return;
      }
      await load();
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) {
        const next: Record<string, string> = {};
        for (const fe of err.errors) {
          const code = itemCodeFromField(fe.field, answers, session.items);
          if (code) next[code] = messageForFieldCode(fe.code);
        }
        setErrors(next);
        const firstCode = session.items.find((q) => next[q.code])?.code;
        if (firstCode) focusFirst([`q-${firstCode}`]);
        setFormError(
          err.code === 'validation_error' || Object.keys(next).length > 0
            ? 'Alguns itens precisam de correção. Eles estão marcados abaixo.'
            : messageForError(err),
        );
      } else if (err instanceof ApiError && err.code === 'consent_required') {
        onNeedConsent();
      } else {
        setFormError(messageForError(err));
      }
    } finally {
      setBusy(false);
    }
  }

  const errorCodes = Object.keys(errors);

  return (
    <section className="card" aria-labelledby="modulo-titulo">
      <Progress
        value={completed}
        max={Math.max(total, 1)}
        label={mod ? `Módulo ${mod.position} de ${mod.total}` : 'Progresso do diagnóstico'}
      />
      <h1 id="modulo-titulo" ref={headingRef} tabIndex={-1}>
        {mod?.title ?? 'Diagnóstico inicial'}
      </h1>
      <p className="card-desc">
        Suas respostas de cada módulo são salvas no servidor ao continuar. Prazo para concluir: {formatDateTime(session.expires_at)}.
      </p>
      {infoMessages.map((m, i) => (
        <Alert key={m.message_ref ?? i} kind={m.kind === 'SAFETY' ? 'warning' : 'info'}>
          {m.text}
        </Alert>
      ))}
      {errorCodes.length > 0 ? (
        <Alert title="Revise as respostas">Há {errorCodes.length} pergunta(s) para corrigir.</Alert>
      ) : null}
      <form
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          void save(false);
        }}
      >
        {session.items.map((q) => (
          <QuestionField
            key={q.code}
            q={q}
            draft={drafts[q.code] ?? emptyDraft()}
            error={errors[q.code] ?? null}
            onChange={(patch) => setDraft(q.code, patch)}
          />
        ))}
        {formError ? <Alert>{formError}</Alert> : null}
        <div className="actions">
          <button type="button" className="btn" disabled={busy} onClick={() => void save(true)}>
            Salvar e continuar depois
          </button>
          <span className="spacer" />
          <button type="submit" className="btn btn-primary" disabled={busy}>
            {busy ? 'Salvando' : 'Salvar e continuar'}
          </button>
        </div>
      </form>
      <hr />
      {confirmRestart ? (
        <Alert kind="warning" title="Recomeçar do zero?">
          <p>As respostas desta sessão serão encerradas e você começará de novo pelo primeiro módulo.</p>
          <div className="actions">
            <button type="button" className="btn btn-danger" disabled={busy} onClick={() => void restart()}>
              Sim, recomeçar
            </button>
            <button type="button" className="btn" onClick={() => setConfirmRestart(false)}>
              Cancelar
            </button>
          </div>
        </Alert>
      ) : (
        <button type="button" className="btn-link" onClick={() => setConfirmRestart(true)}>
          Recomeçar do zero
        </button>
      )}
    </section>
  );
}

const STATE_LABEL: Record<string, string> = {
  ANSWERED: 'Responder',
  DECLINED: 'Prefiro não responder',
  NOT_APPLICABLE: 'Não se aplica',
  SKIPPED: 'Pular esta pergunta',
};

function QuestionField({
  q,
  draft,
  error,
  onChange,
}: {
  q: Question;
  draft: Draft;
  error: string | null;
  onChange: (patch: Partial<Draft>) => void;
}) {
  const id = `q-${q.code}`;
  const errId = `${id}-err`;
  const answering = draft.state === 'ANSWERED';
  const showOther =
    answering &&
    q.options.some(
      (o) => o.opens_text && (q.type === 'SINGLE_CHOICE' ? draft.option === o.code : draft.options.includes(o.code)),
    );

  if (q.type === 'DISPLAY_ONLY') {
    return (
      <div className="question">
        <p>{q.text}</p>
      </div>
    );
  }

  const legend = (
    <>
      {q.text}
      {q.required ? null : <span className="optional"> (opcional)</span>}
    </>
  );
  const aria = { 'aria-invalid': error ? (true as const) : undefined, 'aria-describedby': error ? errId : undefined };

  let control: React.ReactNode = null;
  if (answering) {
    switch (q.type) {
      case 'SINGLE_CHOICE':
        control = q.options.map((o) => (
          <label className="radio-row" key={o.code}>
            <input
              type="radio"
              name={id}
              value={o.code}
              checked={draft.option === o.code}
              onChange={() => onChange({ option: o.code })}
            />
            <span>{o.label}</span>
          </label>
        ));
        break;
      case 'MULTI_CHOICE':
        control = q.options.map((o) => (
          <label className="check-row" key={o.code}>
            <input
              type="checkbox"
              checked={draft.options.includes(o.code)}
              onChange={(e) => onChange({ options: toggleOption(q, draft.options, o.code, e.target.checked) })}
            />
            <span>{o.label}</span>
          </label>
        ));
        break;
      case 'NUMBER':
        control = (
          <div>
            <input
              id={id}
              type="number"
              inputMode="decimal"
              min={q.min ?? undefined}
              max={q.max ?? undefined}
              value={draft.num}
              onChange={(e) => onChange({ num: e.target.value })}
              {...aria}
            />
            {q.unit ? <span className="muted"> {q.unit}</span> : null}
          </div>
        );
        break;
      case 'TIME':
        control = <input id={id} type="time" value={draft.time} onChange={(e) => onChange({ time: e.target.value })} {...aria} />;
        break;
      case 'TIME_PAIR':
        control = (
          <div className="grid-2">
            <div className="field">
              <label htmlFor={`${id}-start`}>Início</label>
              <input id={`${id}-start`} type="time" value={draft.start} onChange={(e) => onChange({ start: e.target.value })} />
            </div>
            <div className="field">
              <label htmlFor={`${id}-end`}>Fim</label>
              <input id={`${id}-end`} type="time" value={draft.end} onChange={(e) => onChange({ end: e.target.value })} />
            </div>
          </div>
        );
        break;
      case 'PHONE':
        control = (
          <input
            id={id}
            type="tel"
            inputMode="tel"
            autoComplete="tel"
            placeholder="(00) 00000-0000"
            value={draft.phone}
            onChange={(e) => onChange({ phone: e.target.value })}
            {...aria}
          />
        );
        break;
    }
  }

  const useFieldset = q.type === 'SINGLE_CHOICE' || q.type === 'MULTI_CHOICE' || q.type === 'TIME_PAIR';
  const otherId = `${id}-other`;
  const body = (
    <>
      {control}
      {showOther ? (
        <div className="field">
          <label htmlFor={otherId}>Descreva</label>
          <input id={otherId} type="text" maxLength={200} value={draft.other} onChange={(e) => onChange({ other: e.target.value })} />
        </div>
      ) : null}
      {q.allowed_states.length > 1 ? (
        <div className="question-state">
          <label htmlFor={`${id}-state`} className="sr-only">
            Forma de responder a pergunta {q.code}
          </label>
          <select
            id={`${id}-state`}
            value={draft.state}
            onChange={(e) => onChange({ state: e.target.value as Draft['state'] })}
          >
            {(['ANSWERED', ...q.allowed_states.filter((s) => s !== 'ANSWERED')] as const).map((s) => (
              <option key={s} value={s}>
                {STATE_LABEL[s]}
              </option>
            ))}
          </select>
        </div>
      ) : null}
      {error ? (
        <p className="err" id={errId}>
          {error}
        </p>
      ) : null}
    </>
  );

  return useFieldset ? (
    <fieldset className="question" id={id} tabIndex={-1} aria-describedby={error ? errId : undefined}>
      <legend>{legend}</legend>
      {body}
    </fieldset>
  ) : (
    <div className="question">
      <label htmlFor={id}>{legend}</label>
      {body}
    </div>
  );
}
