import { useState, type FormEvent } from 'react';
import { ApiError, messageForError } from '../../api/errors';
import { setCsrfToken } from '../../api/client';
import * as admin from '../../api/admin';
import { Alert, Shell, TextField } from '../../components/ui';
import { Campaigns } from './Campaigns';
import { Companies } from './Companies';
import { RegistrationInvites } from './RegistrationInvites';

type Tab = 'invites' | 'companies' | 'campaigns';

export function AdminApp() {
  const [loggedIn, setLoggedIn] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  function leave(message?: string) {
    setCsrfToken(null);
    setLoggedIn(false);
    setNotice(message ?? null);
  }

  if (!loggedIn) {
    return (
      <Shell title="Painel administrativo">
        <Login
          notice={notice}
          onLoggedIn={(csrf) => {
            setCsrfToken(csrf);
            setNotice(null);
            setLoggedIn(true);
          }}
        />
      </Shell>
    );
  }
  return <Dashboard onLeave={leave} />;
}

function Login({ onLoggedIn, notice }: { onLoggedIn: (csrf: string) => void; notice: string | null }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [totp, setTotp] = useState('');
  const [needTotp, setNeedTotp] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const r = await admin.login(email.trim(), password, needTotp ? totp.trim() : undefined);
      setPassword('');
      onLoggedIn(r.csrf_token);
    } catch (err) {
      if (err instanceof ApiError && err.code === 'mfa_required') {
        setNeedTotp(true);
        setError(messageForError(err));
        setTimeout(() => document.getElementById('totp')?.focus(), 0);
      } else if (err instanceof ApiError && err.status === 401) {
        setError(messageForError(err.code === 'invalid_totp' ? err : new ApiError({ status: 401, code: 'invalid_credentials' })));
      } else {
        setError(messageForError(err));
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card narrow" onSubmit={(e) => void submit(e)} aria-label="Entrar">
      <h1>Entrar</h1>
      {notice ? <Alert kind="info">{notice}</Alert> : null}
      <TextField id="email" label="E-mail" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
      <TextField id="password" label="Senha" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
      {needTotp ? (
        <TextField
          id="totp"
          label="Código de verificação"
          hint="Código de 6 dígitos do aplicativo autenticador."
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={10}
          value={totp}
          onChange={(e) => setTotp(e.target.value)}
          required
        />
      ) : null}
      {error ? <Alert>{error}</Alert> : null}
      <div className="actions">
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? 'Entrando' : 'Entrar'}
        </button>
      </div>
    </form>
  );
}

function Dashboard({ onLeave }: { onLeave: (message?: string) => void }) {
  const [tab, setTab] = useState<Tab>('companies');
  const [campaignId, setCampaignId] = useState('');

  /** Converte um erro em mensagem e encerra a sessão local quando o servidor responde 401. */
  function describe(err: unknown): string {
    if (err instanceof ApiError && err.status === 401) {
      onLeave('Sua sessão terminou. Entre novamente.');
      return messageForError(err);
    }
    return messageForError(err);
  }

  async function logout() {
    try {
      await admin.logout();
    } catch {
      // mesmo se falhar, a sessão local é descartada
    }
    onLeave('Você saiu do painel.');
  }

  return (
    <Shell
      title="Painel administrativo"
      actions={
        <button type="button" className="btn" onClick={() => void logout()}>
          Sair
        </button>
      }
    >
      <nav className="tabs" aria-label="Seções do painel">
        {(
          [
            ['companies', 'Empresas'],
            ['invites', 'Convites de cadastro'],
            ['campaigns', 'Campanhas'],
          ] as const
        ).map(([id, label]) => (
          <button key={id} type="button" className="tab" aria-current={tab === id ? 'page' : undefined} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </nav>
      {tab === 'invites' ? <RegistrationInvites describe={describe} /> : null}
      {tab === 'companies' ? (
        <Companies
          describe={describe}
          onOpenCampaign={(id) => {
            setCampaignId(id);
            setTab('campaigns');
          }}
        />
      ) : null}
      {tab === 'campaigns' ? <Campaigns describe={describe} initialCampaignId={campaignId} /> : null}
    </Shell>
  );
}
