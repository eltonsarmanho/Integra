import { useCallback, useEffect, useState } from 'react';
import { messageForError } from '../../api/errors';
import { getAccessHistory, withdraw } from '../../api/participant';
import type { AccessHistoryItem, WithdrawResult } from '../../api/types';
import { Alert, CheckRow, Spinner, useFocusOnChange } from '../../components/ui';
import { formatDateTime } from '../../lib/format';

const PROFILE: Record<string, string> = {
  PARTICIPANT: 'Você',
  COMPANY: 'Empresa contratante',
  SCIENTIFIC_ADMIN: 'Equipe científica',
  DPO_TECH_ADMIN: 'Encarregado de dados ou equipe técnica',
  SYSTEM: 'Sistema',
};
const PURPOSE: Record<string, string> = {
  AGGREGATED_INDICATORS: 'Indicadores agregados',
  CONTENT_REVIEW: 'Revisão de conteúdo',
};
const RESULT: Record<string, string> = { ALLOWED: 'Permitido', BLOCKED: 'Bloqueado' };

export function Rights({ canWithdraw, onWithdrawn }: { canWithdraw: boolean; onWithdrawn: () => void }) {
  const headingRef = useFocusOnChange('rights');
  return (
    <>
      <div className="card">
        <h1 ref={headingRef} tabIndex={-1}>
          Meus direitos
        </h1>
        <p className="card-desc">Aqui você pode pausar a sua participação e consultar quem acessou os seus dados.</p>
      </div>
      <WithdrawBlock canWithdraw={canWithdraw} onWithdrawn={onWithdrawn} />
      <HistoryBlock />
    </>
  );
}

function WithdrawBlock({ canWithdraw, onWithdrawn }: { canWithdraw: boolean; onWithdrawn: () => void }) {
  const [confirmed, setConfirmed] = useState(false);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<WithdrawResult | null>(null);

  async function submit() {
    if (!confirmed) {
      setError('Marque a confirmação para continuar.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setResult(await withdraw());
      onWithdrawn();
    } catch (err) {
      setError(messageForError(err));
    } finally {
      setBusy(false);
    }
  }

  if (result) {
    return (
      <section className="card" aria-labelledby="sair-titulo">
        <h2 id="sair-titulo">Participação encerrada</h2>
        <Alert kind="success">
          {result.message?.text ?? 'A sua revogação foi registrada. Nenhuma nova mensagem será enviada.'}
        </Alert>
        <p className="muted">Efetivada em {formatDateTime(result.effective_at)}.</p>
      </section>
    );
  }

  return (
    <section className="card" aria-labelledby="sair-titulo">
      <h2 id="sair-titulo">Pausar ou sair do programa</h2>
      <p>
        Você pode retirar o seu consentimento a qualquer momento. Depois disso, nenhuma nova mensagem será enviada e a sua
        empresa não será avisada.
      </p>
      {!canWithdraw ? <Alert kind="info">Não há consentimento ativo para retirar.</Alert> : null}
      {canWithdraw && !open ? (
        <button type="button" className="btn btn-danger" onClick={() => setOpen(true)}>
          Quero pausar ou sair
        </button>
      ) : null}
      {canWithdraw && open ? (
        <div role="group" aria-label="Confirmação de saída">
          <CheckRow id="withdraw-confirm" checked={confirmed} onChange={setConfirmed}>
            Entendo que, ao confirmar, o meu consentimento será retirado e a coleta e os envios serão interrompidos.
          </CheckRow>
          {error ? <Alert>{error}</Alert> : null}
          <div className="actions">
            <button type="button" className="btn btn-danger" disabled={busy} onClick={() => void submit()}>
              {busy ? 'Registrando' : 'Confirmar saída'}
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setOpen(false);
                setConfirmed(false);
                setError(null);
              }}
            >
              Cancelar
            </button>
          </div>
        </div>
      ) : null}
    </section>
  );
}

function HistoryBlock() {
  const [items, setItems] = useState<AccessHistoryItem[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [more, setMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (after?: string) => {
    setLoading(true);
    setError(null);
    try {
      const page = await getAccessHistory(after);
      setItems((cur) => (after ? [...cur, ...page.items] : page.items));
      setCursor(page.next_cursor);
      setMore(page.has_more);
    } catch (err) {
      setError(messageForError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <section className="card" aria-labelledby="hist-titulo">
      <h2 id="hist-titulo">Histórico de acessos aos meus dados</h2>
      <p className="card-desc">Mostra quando e por qual perfil seus dados foram consultados. Não identifica pessoas.</p>
      {error ? <Alert>{error}</Alert> : null}
      {loading && items.length === 0 ? <Spinner label="Carregando o histórico" /> : null}
      {!loading && !error && items.length === 0 ? <p>Nenhum acesso registrado até agora.</p> : null}
      {items.length > 0 ? (
        <div className="table-wrap">
          <table className="data">
            <caption className="sr-only">Acessos aos dados do participante</caption>
            <thead>
              <tr>
                <th scope="col">Data e hora</th>
                <th scope="col">Perfil</th>
                <th scope="col">Finalidade</th>
                <th scope="col">Resultado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((i, n) => (
                <tr key={`${i.occurred_at}-${n}`}>
                  <td>{formatDateTime(i.occurred_at)}</td>
                  <td>{PROFILE[i.accessor_profile] ?? 'Outro perfil'}</td>
                  <td>{PURPOSE[i.purpose] ?? i.purpose}</td>
                  <td>
                    <span className={`badge ${i.result === 'ALLOWED' ? 'badge-ok' : 'badge-warn'}`}>
                      {RESULT[i.result] ?? i.result}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {more && cursor ? (
        <div className="actions">
          <button type="button" className="btn" disabled={loading} onClick={() => void load(cursor)}>
            Carregar mais
          </button>
        </div>
      ) : null}
    </section>
  );
}
