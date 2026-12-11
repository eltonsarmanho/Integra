import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ApiError, messageForError } from '../../api/errors';
import { getReceipt, grantConsent, recordStepViewed } from '../../api/participant';
import { newIdempotencyKey } from '../../api/client';
import type { ConsentReceipt, Notice } from '../../api/types';
import { Alert, CheckRow, focusFirst, Progress, Spinner, TextField, useFocusOnChange } from '../../components/ui';
import { isValidCpf, maskCpf, onlyDigits } from '../../lib/cpf';
import { formatDateTime } from '../../lib/format';

interface Props {
  alreadyGranted: boolean;
  cpfMasked: string | null;
  notice: Notice | null;
  noticeError: string | null;
  onRetryNotice: () => void;
  onGranted: () => void;
  onContinue: () => void;
}

export function Consent({ alreadyGranted, notice, noticeError, onRetryNotice, onGranted, onContinue }: Props) {
  const [receipt, setReceipt] = useState<ConsentReceipt | null>(null);
  const [receiptError, setReceiptError] = useState<string | null>(null);

  useEffect(() => {
    if (!alreadyGranted || receipt) return;
    getReceipt().then(setReceipt, (err: unknown) => setReceiptError(messageForError(err)));
  }, [alreadyGranted, receipt]);

  if (receipt) return <Receipt receipt={receipt} onContinue={onContinue} />;

  if (alreadyGranted) {
    return receiptError ? (
      <div className="card">
        <Alert>{receiptError}</Alert>
        <button type="button" className="btn btn-primary" onClick={onContinue}>
          Continuar para o diagnóstico
        </button>
      </div>
    ) : (
      <Spinner label="Carregando o comprovante" />
    );
  }

  if (noticeError) {
    return (
      <div className="card">
        <Alert>{noticeError}</Alert>
        <button type="button" className="btn" onClick={onRetryNotice}>
          Tentar de novo
        </button>
      </div>
    );
  }
  if (!notice) return <Spinner label="Carregando o Termo" />;

  return <NoticeWizard notice={notice} onReceipt={(r) => { setReceipt(r); onGranted(); }} onReload={onRetryNotice} />;
}

function NoticeWizard({
  notice,
  onReceipt,
  onReload,
}: {
  notice: Notice;
  onReceipt: (r: ConsentReceipt) => void;
  onReload: () => void;
}) {
  const total = notice.steps.length;
  const [index, setIndex] = useState(0);
  const viewed = useRef(new Set<number>());
  const [stepError, setStepError] = useState<string | null>(null);
  const headingRef = useFocusOnChange(index);
  const step = notice.steps[index];
  const isLast = index === total - 1;

  useEffect(() => {
    if (!step || viewed.current.has(step.step)) return;
    viewed.current.add(step.step);
    setStepError(null);
    recordStepViewed(step.step, notice.noticeVersionId).catch((err: unknown) => {
      viewed.current.delete(step.step);
      setStepError(messageForError(err));
    });
  }, [step, notice.noticeVersionId]);

  if (!step) return <Alert>O Termo não está disponível no momento.</Alert>;

  return (
    <section className="card" aria-labelledby="etapa-titulo">
      <Progress value={index + 1} max={total} label={`Etapa ${index + 1} de ${total}`} />
      <h1 id="etapa-titulo" ref={headingRef} tabIndex={-1}>
        {step.title}
      </h1>
      {step.summary ? <p>{step.summary}</p> : null}
      <details className="official" open={!step.summary}>
        <summary>Texto oficial desta etapa</summary>
        <div className="official-text">{step.officialText}</div>
      </details>
      {stepError ? (
        <Alert>
          {stepError}{' '}
          <button
            type="button"
            className="btn-link"
            onClick={() => {
              viewed.current.add(step.step);
              recordStepViewed(step.step, notice.noticeVersionId).then(
                () => setStepError(null),
                (err: unknown) => {
                  viewed.current.delete(step.step);
                  setStepError(messageForError(err));
                },
              );
            }}
          >
            Tentar de novo
          </button>
        </Alert>
      ) : null}
      {isLast ? (
        <AcceptanceForm notice={notice} onReceipt={onReceipt} onReload={onReload} onBack={() => setIndex(index - 1)} />
      ) : (
        <div className="actions">
          <button type="button" className="btn" disabled={index === 0} onClick={() => setIndex(index - 1)}>
            Voltar
          </button>
          <span className="spacer" />
          <button type="button" className="btn btn-primary" onClick={() => setIndex(index + 1)}>
            Continuar
          </button>
        </div>
      )}
    </section>
  );
}

function AcceptanceForm({
  notice,
  onReceipt,
  onReload,
  onBack,
}: {
  notice: Notice;
  onReceipt: (r: ConsentReceipt) => void;
  onReload: () => void;
  onBack: () => void;
}) {
  const [cpf, setCpf] = useState('');
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [cpfError, setCpfError] = useState<string | null>(null);
  const [accError, setAccError] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const idemKey = useRef(newIdempotencyKey());

  async function submit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    const errs: Record<string, string> = {};
    for (const a of notice.acceptances) {
      if (a.required && !checked[a.purpose]) errs[a.purpose] = 'Este aceite é obrigatório.';
    }
    const cpfMsg = isValidCpf(cpf) ? null : 'Informe um CPF válido, com 11 números.';
    setCpfError(cpfMsg);
    setAccError(errs);
    if (cpfMsg || Object.keys(errs).length > 0) {
      focusFirst([...(cpfMsg ? ['consent-cpf'] : []), ...Object.keys(errs).map((k) => `acc-${k}`)]);
      return;
    }
    const acceptances: Record<string, boolean> = {};
    for (const a of notice.acceptances) acceptances[a.purpose] = !!checked[a.purpose];
    setBusy(true);
    try {
      const receipt = await grantConsent(
        { notice_version_id: notice.noticeVersionId, cpf: onlyDigits(cpf), acceptances },
        idemKey.current,
      );
      onReceipt(receipt);
    } catch (err) {
      // Uma nova tentativa com dados diferentes precisa de nova chave de idempotência.
      idemKey.current = newIdempotencyKey();
      if (err instanceof ApiError && err.code === 'invalid_cpf') {
        setCpfError(messageForError(err));
        focusFirst(['consent-cpf']);
      } else if (err instanceof ApiError && err.code === 'already_consented') {
        try {
          onReceipt(await getReceipt());
        } catch (e2) {
          setFormError(messageForError(e2));
        }
      } else if (err instanceof ApiError && (err.code === 'notice_version_outdated' || err.code === 'precondition_failed')) {
        setFormError(messageForError(err));
        onReload();
      } else if (err instanceof ApiError && err.errors.some((x) => x.code === 'step_not_viewed')) {
        setFormError('Leia todas as etapas do Termo antes de aceitar. Volte e percorra cada etapa.');
      } else {
        setFormError(messageForError(err));
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} noValidate aria-label="Aceite do Termo">
      <h2>Confirme o aceite</h2>
      <TextField
        id="consent-cpf"
        label="CPF"
        hint="Usado para identificar o seu consentimento. Será guardado de forma protegida e nunca aparecerá completo."
        inputMode="numeric"
        autoComplete="off"
        placeholder="000.000.000-00"
        value={cpf}
        onChange={(e) => setCpf(maskCpf(e.target.value))}
        error={cpfError}
      />
      {notice.acceptances.map((a) => (
        <CheckRow
          key={a.purpose}
          id={`acc-${a.purpose}`}
          checked={!!checked[a.purpose]}
          onChange={(v) => setChecked((c) => ({ ...c, [a.purpose]: v }))}
          error={accError[a.purpose] ?? null}
        >
          {a.text}
          {a.required ? <span className="optional"> (obrigatório)</span> : null}
        </CheckRow>
      ))}
      {formError ? <Alert>{formError}</Alert> : null}
      <div className="actions">
        <button type="button" className="btn" onClick={onBack}>
          Voltar
        </button>
        <span className="spacer" />
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? 'Registrando' : 'Aceitar e registrar'}
        </button>
      </div>
    </form>
  );
}

function Receipt({ receipt, onContinue }: { receipt: ConsentReceipt; onContinue: () => void }) {
  const ref = useFocusOnChange('receipt');
  return (
    <section className="card receipt" aria-labelledby="comprovante-titulo">
      <h1 id="comprovante-titulo" ref={ref} tabIndex={-1}>
        Consentimento registrado
      </h1>
      <p className="card-desc">Guarde este comprovante. Ele foi emitido pelo servidor e confirma o seu aceite.</p>
      <dl>
        <dt>CPF</dt>
        <dd className="mono">{receipt.cpf_masked}</dd>
        <dt>Versão do Termo</dt>
        <dd>{receipt.version}</dd>
        <dt>Data e hora</dt>
        <dd>{formatDateTime(receipt.accepted_at)}</dd>
        <dt>Código do comprovante</dt>
        <dd className="mono">{receipt.receipt_sha256}</dd>
      </dl>
      <div className="actions">
        <button type="button" className="btn" onClick={() => window.print()}>
          Imprimir comprovante
        </button>
        <span className="spacer" />
        <button type="button" className="btn btn-primary" onClick={onContinue}>
          Continuar para o diagnóstico
        </button>
      </div>
    </section>
  );
}
