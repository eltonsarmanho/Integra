import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, messageForError } from '../../api/errors';
import { setCsrfToken } from '../../api/client';
import { createCompanySession, getDraft } from '../../api/company';
import type { CompanyDraft } from '../../api/types';
import { Alert, Progress, Shell, Spinner, useFocusOnChange } from '../../components/ui';
import { takeTokenFromHash } from '../../lib/fragment';
import { ComplianceStep } from './Compliance';
import { STEP_TITLES } from './options';
import { ContactsStep, ContextStep, IdentificationStep, StructureStep } from './Steps';

type Phase =
  | { kind: 'loading' }
  | { kind: 'no_token' }
  | { kind: 'fatal'; message: string; retryable: boolean }
  | { kind: 'ready'; draft: CompanyDraft };

export function CompanyApp() {
  const [phase, setPhase] = useState<Phase>({ kind: 'loading' });
  const [step, setStep] = useState(1);
  const tokenRef = useRef<string | null>(null);
  const started = useRef(false);
  const headingRef = useFocusOnChange(step);

  const start = useCallback(async () => {
    const token = tokenRef.current;
    if (!token) {
      setPhase({ kind: 'no_token' });
      return;
    }
    try {
      const session = await createCompanySession(token);
      setCsrfToken(session.csrf_token);
      tokenRef.current = null;
      const draft = await getDraft();
      setStep(Math.min(5, Math.max(1, draft.current_step)));
      setPhase({ kind: 'ready', draft });
    } catch (err) {
      if (err instanceof ApiError && (err.code === 'invalid_link' || err.code === 'link_expired')) tokenRef.current = null;
      const retryable = err instanceof ApiError && (err.status === 429 || err.status === 0 || err.status >= 500);
      setPhase({ kind: 'fatal', message: messageForError(err), retryable });
    }
  }, []);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    tokenRef.current = takeTokenFromHash();
    void start();
  }, [start]);

  if (phase.kind === 'loading') {
    return (
      <Shell title="Cadastro da empresa">
        <Spinner label="Abrindo o seu link" />
      </Shell>
    );
  }
  if (phase.kind === 'no_token') {
    return (
      <Shell title="Cadastro da empresa">
        <div className="card">
          <h1>Abra o link do cadastro</h1>
          <p>
            Esta página só funciona a partir do link de cadastro enviado pela equipe INTEGRA. Se você já abriu o link neste
            navegador e atualizou a página, abra o link outra vez.
          </p>
        </div>
      </Shell>
    );
  }
  if (phase.kind === 'fatal') {
    return (
      <Shell title="Cadastro da empresa">
        <div className="card">
          <h1>Não foi possível abrir o link</h1>
          <Alert>{phase.message}</Alert>
          {phase.retryable ? (
            <button type="button" className="btn" onClick={() => void start()}>
              Tentar de novo
            </button>
          ) : null}
        </div>
      </Shell>
    );
  }

  const draft = phase.draft;
  const onSaved = (d: CompanyDraft) => {
    setPhase({ kind: 'ready', draft: d });
    setStep((s) => Math.min(5, s + 1));
  };
  const back = step > 1 ? () => setStep(step - 1) : undefined;

  return (
    <Shell title="Cadastro da empresa">
      <div className="card">
        <Progress value={step} max={5} label={`Etapa ${step} de 5`} />
        <ol className="steps" aria-label="Etapas do cadastro">
          {STEP_TITLES.map((t, i) => (
            <li key={t} aria-current={step === i + 1 ? 'step' : undefined} className={draft.completed_steps.includes(i + 1) ? 'done' : ''}>
              {i + 1}. {t}
            </li>
          ))}
        </ol>
        <h1 className="sr-only" ref={headingRef} tabIndex={-1}>
          {`Etapa ${step}: ${STEP_TITLES[step - 1]}`}
        </h1>
        <p className="muted">O rascunho é guardado no servidor. Você pode fechar a página e voltar pelo mesmo link.</p>
        {step === 1 ? <IdentificationStep draft={draft} onSaved={onSaved} /> : null}
        {step === 2 ? <StructureStep draft={draft} onSaved={onSaved} onBack={back} /> : null}
        {step === 3 ? <ContactsStep draft={draft} onSaved={onSaved} onBack={back} /> : null}
        {step === 4 ? <ContextStep draft={draft} onSaved={onSaved} onBack={back} /> : null}
        {step === 5 ? <ComplianceStep draft={draft} onBack={() => setStep(4)} /> : null}
      </div>
    </Shell>
  );
}
