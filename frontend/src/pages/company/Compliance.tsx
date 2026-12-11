import { useEffect, useRef, useState } from 'react';
import { ApiError, messageForError } from '../../api/errors';
import { newIdempotencyKey } from '../../api/client';
import { getCommitmentTerm, submitCompany } from '../../api/company';
import type { CommitmentTerm, CompanyDraft, CompanySubmitResult } from '../../api/types';
import { Alert, CheckRow, focusFirst, Spinner, useFocusOnChange } from '../../components/ui';
import { formatDateTime } from '../../lib/format';
import { ACCEPTANCE_TEXTS } from './options';

type Decision = 'SIGNED' | 'DECLINED' | '';

export function ComplianceStep({ draft, onBack }: { draft: CompanyDraft; onBack: () => void }) {
  const [term, setTerm] = useState<CommitmentTerm | null>(null);
  const [termError, setTermError] = useState<string | null>(null);
  const [acc, setAcc] = useState({ data_processing: false, brand_use: false, employee_communication: false });
  const [decision, setDecision] = useState<Decision>('');
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<CompanySubmitResult | null>(null);
  const idem = useRef(newIdempotencyKey());

  function loadTerm() {
    setTermError(null);
    getCommitmentTerm().then(setTerm, (e: unknown) => setTermError(messageForError(e)));
  }
  useEffect(loadTerm, []);

  if (result) return <Done result={result} />;
  if (termError) {
    return (
      <div>
        <Alert>{termError}</Alert>
        <button type="button" className="btn" onClick={loadTerm}>
          Tentar de novo
        </button>
      </div>
    );
  }
  if (!term) return <Spinner label="Carregando o Termo de Compromisso" />;

  async function submit(ev: React.FormEvent) {
    ev.preventDefault();
    if (!term) return;
    const e: Record<string, string> = {};
    (Object.keys(acc) as (keyof typeof acc)[]).forEach((k) => {
      if (!acc[k]) e[k] = 'Este aceite é obrigatório.';
    });
    if (!decision) e.decision = 'Escolha se a empresa assina ou recusa o Termo de Compromisso.';
    setErrs(e);
    if (Object.keys(e).length) {
      focusFirst([...Object.keys(acc).filter((k) => e[k]).map((k) => `acc-${k}`), ...(e.decision ? ['decision'] : [])]);
      return;
    }
    setBusy(true);
    setFormError(null);
    try {
      setResult(await submitCompany({ acceptances: acc, commitment: { term_version_id: term.term_version_id, decision: decision as 'SIGNED' | 'DECLINED' } }));
    } catch (err) {
      idem.current = newIdempotencyKey();
      if (err instanceof ApiError && (err.status === 412 || err.code === 'precondition_failed')) {
        setFormError(messageForError(err));
        loadTerm();
      } else {
        setFormError(messageForError(err));
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(ev) => void submit(ev)} noValidate aria-label="Conformidade e envio">
      <h2>Conformidade e envio</h2>
      <p className="card-desc">
        Cadastro de {draft.identification?.trade_name || draft.identification?.legal_name || 'sua empresa'}, com{' '}
        {draft.structure?.total_employees ?? 0} colaboradores.
      </p>
      <h3>Aceites obrigatórios</h3>
      {(Object.keys(ACCEPTANCE_TEXTS) as (keyof typeof ACCEPTANCE_TEXTS)[]).map((k) => (
        <CheckRow key={k} id={`acc-${k}`} checked={acc[k]} onChange={(v) => setAcc((a) => ({ ...a, [k]: v }))} error={errs[k] ?? null}>
          {ACCEPTANCE_TEXTS[k]}
        </CheckRow>
      ))}
      <h3>Termo de Compromisso de Vedação de Acesso Individual</h3>
      <p className="muted">
        Versão {term.version}, publicada em {formatDateTime(term.published_at)}.
      </p>
      <div className="card">
        {term.clauses.map((c) => (
          <section key={c.number} aria-labelledby={`cl-${c.number}`}>
            <h4 id={`cl-${c.number}`}>
              Cláusula {c.number}. {c.title}
            </h4>
            <p className="clause-text">{c.text}</p>
          </section>
        ))}
      </div>
      <fieldset className="field" id="decision" tabIndex={-1}>
        <legend>Decisão da empresa sobre o Termo de Compromisso</legend>
        <label className="radio-row">
          <input type="radio" name="decision" checked={decision === 'SIGNED'} onChange={() => setDecision('SIGNED')} />
          <span>Assinar o Termo de Compromisso</span>
        </label>
        <label className="radio-row">
          <input type="radio" name="decision" checked={decision === 'DECLINED'} onChange={() => setDecision('DECLINED')} />
          <span>Recusar o Termo de Compromisso. A campanha não poderá ser ativada.</span>
        </label>
        {errs.decision ? <p className="err">{errs.decision}</p> : null}
      </fieldset>
      {formError ? <Alert>{formError}</Alert> : null}
      <div className="actions">
        <button type="button" className="btn" onClick={onBack}>
          Voltar
        </button>
        <span className="spacer" />
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? 'Enviando' : 'Enviar cadastro'}
        </button>
      </div>
    </form>
  );
}

function Done({ result }: { result: CompanySubmitResult }) {
  const ref = useFocusOnChange('done');
  const declined = result.campaign_status === 'COMMITMENT_DECLINED';
  return (
    <section aria-labelledby="enviado-titulo">
      <h2 id="enviado-titulo" ref={ref} tabIndex={-1}>
        Cadastro enviado
      </h2>
      <Alert kind={declined ? 'warning' : 'success'}>{result.message.text}</Alert>
      <p>
        Enviado em {formatDateTime(result.submitted_at)}. Situação da campanha:{' '}
        <strong>{declined ? 'Termo de Compromisso recusado' : 'Em revisão pela equipe INTEGRA'}</strong>.
      </p>
      <p className="muted">Código do envio: {result.submission_ref}</p>
    </section>
  );
}
