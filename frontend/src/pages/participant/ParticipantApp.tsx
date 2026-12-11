import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { ApiError, messageForError } from '../../api/errors';
import { setCsrfToken } from '../../api/client';
import { createSession, getNotice } from '../../api/participant';
import type { Notice, ParticipantSession } from '../../api/types';
import { Alert, PrintBanner, Shell, Spinner, TextField, useFocusOnChange } from '../../components/ui';
import { isValidCpf, maskCpf } from '../../lib/cpf';
import { takeTokenFromHash } from '../../lib/fragment';
import { Consent } from './Consent';
import { Assessment } from './Assessment';
import { Rights } from './Rights';

type Phase =
  | { kind: 'loading' }
  | { kind: 'no_token' }
  | { kind: 'cpf'; error: string | null; busy: boolean }
  | { kind: 'fatal'; message: string; retryable: boolean }
  | { kind: 'ready'; session: ParticipantSession };

type View = 'consent' | 'assessment' | 'rights';

export function isConsentGranted(s: ParticipantSession): boolean {
  return (s.consent.status ?? s.consent.state) === 'GRANTED';
}

function isWithdrawn(s: ParticipantSession): boolean {
  const v = s.consent.status ?? s.consent.state;
  return v === 'REVOKED' || v === 'WITHDRAWN';
}

export function ParticipantApp() {
  const [phase, setPhase] = useState<Phase>({ kind: 'loading' });
  // O token fica apenas em memória deste componente. Nunca vai para storage.
  const tokenRef = useRef<string | null>(null);
  const started = useRef(false);

  const exchange = useCallback(async (cpfDigits?: string) => {
    const token = tokenRef.current;
    if (!token) {
      setPhase({ kind: 'no_token' });
      return;
    }
    try {
      const session = await createSession(token, cpfDigits);
      setCsrfToken(session.csrf_token);
      tokenRef.current = null;
      setPhase({ kind: 'ready', session });
    } catch (err) {
      if (err instanceof ApiError && err.code === 'cpf_confirmation_required') {
        setPhase({ kind: 'cpf', error: cpfDigits ? 'Não foi possível confirmar. Confira o CPF e tente de novo.' : null, busy: false });
        return;
      }
      if (err instanceof ApiError && (err.code === 'invalid_link' || err.code === 'link_expired')) {
        tokenRef.current = null;
      }
      const retryable = err instanceof ApiError && (err.status === 429 || err.status === 0 || err.status >= 500);
      setPhase({ kind: 'fatal', message: messageForError(err), retryable });
    }
  }, []);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    tokenRef.current = takeTokenFromHash();
    void exchange();
  }, [exchange]);

  if (phase.kind === 'loading') {
    return (
      <Shell title="Participante">
        <Spinner label="Abrindo o seu link" />
      </Shell>
    );
  }
  if (phase.kind === 'no_token') {
    return (
      <Shell title="Participante">
        <div className="card narrow">
          <h1>Abra o link do seu convite</h1>
          <p>
            Esta página só funciona a partir do link pessoal que você recebeu. Se você já abriu o link neste navegador e
            atualizou a página, abra o link do convite outra vez.
          </p>
        </div>
      </Shell>
    );
  }
  if (phase.kind === 'fatal') {
    return (
      <Shell title="Participante">
        <div className="card">
          <h1>Não foi possível abrir o link</h1>
          <Alert>{phase.message}</Alert>
          {phase.retryable ? (
            <button type="button" className="btn" onClick={() => void exchange()}>
              Tentar de novo
            </button>
          ) : null}
        </div>
      </Shell>
    );
  }
  if (phase.kind === 'cpf') {
    return (
      <CpfConfirmation
        error={phase.error}
        busy={phase.busy}
        onSubmit={(digits) => {
          setPhase({ kind: 'cpf', error: null, busy: true });
          void exchange(digits);
        }}
      />
    );
  }
  return <Ready session={phase.session} />;
}

function CpfConfirmation({ error, busy, onSubmit }: { error: string | null; busy: boolean; onSubmit: (digits: string) => void }) {
  const [cpf, setCpf] = useState('');
  const [localError, setLocalError] = useState<string | null>(null);
  const headingRef = useFocusOnChange('cpf');

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!isValidCpf(cpf)) {
      setLocalError('Informe um CPF válido.');
      document.getElementById('confirm-cpf')?.focus();
      return;
    }
    setLocalError(null);
    onSubmit(cpf.replace(/\D/g, ''));
  }

  return (
    <Shell title="Participante">
      <form className="card" onSubmit={submit} noValidate>
        <h1 ref={headingRef} tabIndex={-1}>
          Confirme o seu CPF
        </h1>
        <p className="card-desc">
          Para retomar o seu preenchimento com segurança, informe o CPF usado no seu primeiro acesso.
        </p>
        {error ? <Alert>{error}</Alert> : null}
        <TextField
          id="confirm-cpf"
          label="CPF"
          inputMode="numeric"
          autoComplete="off"
          placeholder="000.000.000-00"
          value={cpf}
          onChange={(e) => setCpf(maskCpf(e.target.value))}
          error={localError}
        />
        <div className="actions">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Confirmando' : 'Confirmar'}
          </button>
        </div>
      </form>
    </Shell>
  );
}

function Ready({ session }: { session: ParticipantSession }) {
  const [granted, setGranted] = useState(isConsentGranted(session));
  const [view, setView] = useState<View>(isConsentGranted(session) ? 'assessment' : 'consent');
  const [notice, setNotice] = useState<Notice | null>(null);
  const [noticeError, setNoticeError] = useState<string | null>(null);
  const approved = notice?.approved;
  const withdrawnAtStart = isWithdrawn(session);

  const loadNotice = useCallback(() => {
    setNoticeError(null);
    getNotice().then(setNotice, (err: unknown) => setNoticeError(messageForError(err)));
  }, []);

  useEffect(() => {
    loadNotice();
  }, [loadNotice]);

  const items: { id: View; label: string; disabled?: boolean }[] = [
    { id: 'consent', label: 'Termo de consentimento' },
    { id: 'assessment', label: 'Diagnóstico inicial', disabled: !granted },
    { id: 'rights', label: 'Meus direitos' },
  ];

  return (
    <Shell title={session.company.display_name || 'Participante'}>
      {approved === false ? <PrintBanner>Versão de homologação, sem validade jurídica</PrintBanner> : null}
      {session.company.logo_url ? (
        <img
          className="company-logo"
          src={session.company.logo_url}
          alt={`Logo de ${session.company.display_name}`}
          onError={(e) => {
            e.currentTarget.style.display = 'none';
          }}
        />
      ) : null}
      <nav aria-label="Seções" className="tabs">
        {items.map((i) => (
          <button
            key={i.id}
            type="button"
            className="tab"
            aria-current={view === i.id ? 'page' : undefined}
            disabled={i.disabled}
            onClick={() => setView(i.id)}
          >
            {i.label}
          </button>
        ))}
      </nav>
      {withdrawnAtStart && !granted ? (
        <Alert kind="info">
          O seu consentimento foi retirado. Você pode registrar um novo aceite no Termo, se desejar voltar ao programa.
        </Alert>
      ) : null}
      {view === 'consent' ? (
        <Consent
          alreadyGranted={granted}
          cpfMasked={session.consent.cpf_masked}
          notice={notice}
          noticeError={noticeError}
          onRetryNotice={loadNotice}
          onGranted={() => setGranted(true)}
          onContinue={() => setView('assessment')}
        />
      ) : null}
      {view === 'assessment' ? <Assessment onNeedConsent={() => setView('consent')} /> : null}
      {view === 'rights' ? <Rights canWithdraw={granted} onWithdrawn={() => setGranted(false)} /> : null}
    </Shell>
  );
}
