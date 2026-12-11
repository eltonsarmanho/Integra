import { useCallback, useEffect, useState } from 'react';
import { approveCompany, listCompanies } from '../../api/admin';
import type { AdminCompany } from '../../api/types';
import { Alert, Spinner } from '../../components/ui';

const COMPANY_STATUS: Record<string, string> = {
  PENDING_REVIEW: 'Aguardando aprovação',
  ACTIVE: 'Aprovada',
  SUSPENDED: 'Suspensa',
};
const CAMPAIGN_STATUS: Record<string, string> = {
  PENDING_REVIEW: 'Em revisão',
  ACTIVE: 'Ativa',
  COMMITMENT_DECLINED: 'Termo de Compromisso recusado',
  DRAFT: 'Rascunho',
  CLOSED: 'Encerrada',
};

export function Companies({
  describe,
  onOpenCampaign,
}: {
  describe: (e: unknown) => string;
  onOpenCampaign: (campaignId: string) => void;
}) {
  const [items, setItems] = useState<AdminCompany[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [okMsg, setOkMsg] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setItems((await listCompanies()).items);
    } catch (err) {
      setError(describe(err));
      setItems([]);
    }
  }, [describe]);

  useEffect(() => {
    void load();
    // describe muda a cada render do painel, então a carga roda só na montagem
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function approve(c: AdminCompany) {
    setBusyId(c.id);
    setError(null);
    setOkMsg(null);
    try {
      await approveCompany(c.id);
      setOkMsg('Empresa aprovada.');
      await load();
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="card" aria-labelledby="emp-titulo">
      <h1 id="emp-titulo">Empresas</h1>
      {error ? <Alert>{error}</Alert> : null}
      {okMsg ? <Alert kind="success">{okMsg}</Alert> : null}
      {items === null ? <Spinner label="Carregando as empresas" /> : null}
      {items && items.length === 0 && !error ? <p>Nenhuma empresa cadastrada ainda.</p> : null}
      {items && items.length > 0 ? (
        <div className="table-wrap">
          <table className="data">
            <caption className="sr-only">Empresas cadastradas</caption>
            <thead>
              <tr>
                <th scope="col">Empresa</th>
                <th scope="col">Situação</th>
                <th scope="col">Campanha</th>
                <th scope="col">Ações</th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td>
                    {c.legal_name}
                    <br />
                    <span className="muted mono">{c.cnpj}</span>
                  </td>
                  <td>
                    <span className={`badge ${c.status === 'ACTIVE' ? 'badge-ok' : 'badge-warn'}`}>
                      {COMPANY_STATUS[c.status] ?? c.status}
                    </span>
                  </td>
                  <td>{c.campaign ? (CAMPAIGN_STATUS[c.campaign.status] ?? c.campaign.status) : 'Sem campanha'}</td>
                  <td>
                    <div className="actions" style={{ marginTop: 0 }}>
                      {c.status === 'PENDING_REVIEW' ? (
                        <button type="button" className="btn" disabled={busyId === c.id} onClick={() => void approve(c)} aria-label={`Aprovar ${c.legal_name}`}>
                          Aprovar
                        </button>
                      ) : null}
                      {c.campaign ? (
                        <button type="button" className="btn" onClick={() => onOpenCampaign(c.campaign!.id)} aria-label={`Abrir campanha de ${c.legal_name}`}>
                          Abrir campanha
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}
