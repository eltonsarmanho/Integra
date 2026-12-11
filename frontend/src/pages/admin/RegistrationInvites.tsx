import { useState, type FormEvent } from 'react';
import { issueRegistrationInvite } from '../../api/admin';
import { Alert, TextField } from '../../components/ui';

export function RegistrationInvites({ describe }: { describe: (e: unknown) => string }) {
  const [label, setLabel] = useState('');
  const [days, setDays] = useState('14');
  const [error, setError] = useState<string | null>(null);
  const [url, setUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const n = Number(days);
    if (!label.trim()) return setError('Informe um identificador para o convite.');
    if (!Number.isInteger(n) || n < 1 || n > 90) return setError('A validade deve ficar entre 1 e 90 dias.');
    setBusy(true);
    setError(null);
    setCopied(null);
    try {
      const r = await issueRegistrationInvite(label.trim(), n);
      setUrl(r.url);
      setLabel('');
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    if (!url) return;
    try {
      await navigator.clipboard.writeText(url);
      setCopied('Link copiado.');
    } catch {
      setCopied('Não foi possível copiar sozinho. Selecione o link e copie manualmente.');
    }
  }

  return (
    <section className="card" aria-labelledby="ri-titulo">
      <h1 id="ri-titulo">Convite de cadastro de empresa</h1>
      <p className="card-desc">Emite um link para o responsável pela empresa preencher o cadastro. Use um identificador sem dados pessoais.</p>
      <form onSubmit={(e) => void submit(e)} noValidate>
        <TextField id="prospect" label="Identificador da empresa" maxLength={120} value={label} onChange={(e) => setLabel(e.target.value)} />
        <TextField id="valid-days" label="Validade do link (dias)" type="number" min={1} max={90} value={days} onChange={(e) => setDays(e.target.value)} />
        {error ? <Alert>{error}</Alert> : null}
        <div className="actions">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Emitindo' : 'Emitir link'}
          </button>
        </div>
      </form>
      {url ? (
        <div style={{ marginTop: 16 }}>
          <Alert kind="warning" title="Copie agora">
            Este link aparece uma única vez e não poderá ser consultado depois.
          </Alert>
          <label htmlFor="invite-url" className="sr-only">
            Link do convite
          </label>
          <input id="invite-url" type="text" readOnly value={url} onFocus={(e) => e.currentTarget.select()} />
          <div className="actions">
            <button type="button" className="btn btn-primary" onClick={() => void copy()}>
              Copiar link
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setUrl(null);
                setCopied(null);
              }}
            >
              Já copiei, ocultar
            </button>
          </div>
          {copied ? <p role="status">{copied}</p> : null}
        </div>
      ) : null}
    </section>
  );
}
