import { useEffect, useState, type FormEvent } from 'react';
import { ApiError } from '../../api/errors';
import { activateCampaign, getAdhesion, issueInvites, listCompanies } from '../../api/admin';
import type { AdhesionRow, AdminCompany, InviteItem } from '../../api/types';
import { Alert, SelectField, TextField } from '../../components/ui';
import { downloadText, toCsv } from '../../lib/csv';
import { formatDateTime } from '../../lib/format';

/** Mensagens claras para os conflitos 409 da ativação. */
function activationMessage(err: unknown, fallback: (e: unknown) => string): string {
  if (err instanceof ApiError && err.status === 409) {
    if (err.code === 'commitment_required') {
      return 'Não foi possível ativar. A empresa ainda não assinou o Termo de Compromisso vigente.';
    }
    if (err.code === 'company_not_approved') {
      return 'Não foi possível ativar. A empresa ainda não foi aprovada. Aprove a empresa primeiro.';
    }
  }
  return fallback(err);
}

export function Campaigns({ describe, initialCampaignId }: { describe: (e: unknown) => string; initialCampaignId: string }) {
  const [companies, setCompanies] = useState<AdminCompany[]>([]);
  const [campaignId, setCampaignId] = useState(initialCampaignId);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [rows, setRows] = useState<AdhesionRow[] | null>(null);
  const [invites, setInvites] = useState<InviteItem[]>([]);
  const [deptId, setDeptId] = useState('');
  const [count, setCount] = useState('10');
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    listCompanies().then(
      (r) => setCompanies(r.items),
      (err: unknown) => setError(describe(err)),
    );
    // carga única na montagem
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const withCampaign = companies.filter((c) => c.campaign);
  const company = companies.find((c) => c.campaign?.id === campaignId);
  const departments = company?.departments ?? [];

  async function run(name: string, fn: () => Promise<void>, onError?: (e: unknown) => string) {
    setBusy(name);
    setError(null);
    setOk(null);
    try {
      await fn();
    } catch (err) {
      setError(onError ? onError(err) : describe(err));
    } finally {
      setBusy(null);
    }
  }

  const needCampaign = () => {
    if (!campaignId) {
      setError('Escolha uma campanha primeiro.');
      return false;
    }
    return true;
  };

  function activate() {
    if (!needCampaign()) return;
    void run(
      'activate',
      async () => {
        await activateCampaign(campaignId);
        setOk('Campanha ativada.');
        setCompanies((await listCompanies()).items);
      },
      (e) => activationMessage(e, describe),
    );
  }

  function loadAdhesion() {
    if (!needCampaign()) return;
    void run('adhesion', async () => setRows((await getAdhesion(campaignId)).items));
  }

  function generate(e: FormEvent) {
    e.preventDefault();
    if (!needCampaign()) return;
    const n = Number(count);
    if (!deptId) return setError('Escolha o setor dos convites.');
    if (!Number.isInteger(n) || n < 1 || n > 200) return setError('A quantidade deve ficar entre 1 e 200.');
    void run('invites', async () => {
      const r = await issueInvites(campaignId, deptId, n);
      setInvites(r.items);
      setOk(`${r.items.length} convites gerados. Os links aparecem só agora, exporte antes de sair desta tela.`);
    });
  }

  function exportCsv() {
    const dept = departments.find((d) => d.id === deptId)?.name ?? 'setor';
    const csv = toCsv(
      ['convite', 'link', 'validade'],
      invites.map((i) => [i.invite_ref, i.url, i.expires_at]),
    );
    downloadText(`convites-${dept.replace(/[^\p{L}\p{N}]+/gu, '-').toLowerCase()}.csv`, csv);
  }

  return (
    <>
      <section className="card" aria-labelledby="camp-titulo">
        <h1 id="camp-titulo">Campanha</h1>
        <SelectField
          id="campaign"
          label="Campanha"
          value={campaignId}
          onChange={(v) => {
            setCampaignId(v);
            setRows(null);
            setInvites([]);
            setDeptId('');
          }}
          options={withCampaign.map((c) => ({
            value: c.campaign!.id,
            label: `${c.legal_name} (${c.campaign!.status})`,
          }))}
        />
        {error ? <Alert>{error}</Alert> : null}
        {ok ? <Alert kind="success">{ok}</Alert> : null}
        <div className="actions">
          <button type="button" className="btn btn-primary" disabled={busy !== null} onClick={activate}>
            {busy === 'activate' ? 'Ativando' : 'Ativar campanha'}
          </button>
          <button type="button" className="btn" disabled={busy !== null} onClick={loadAdhesion}>
            Ver adesão por setor
          </button>
        </div>
      </section>

      {rows ? (
        <section className="card" aria-labelledby="adh-titulo">
          <h2 id="adh-titulo">Adesão por setor</h2>
          <p className="card-desc">Setores com poucos participantes têm o número ocultado para proteger a privacidade.</p>
          <div className="table-wrap">
            <table className="data">
              <caption className="sr-only">Adesão agregada por setor</caption>
              <thead>
                <tr>
                  <th scope="col">Setor</th>
                  <th scope="col">Colaboradores</th>
                  <th scope="col">Convites</th>
                  <th scope="col">Consentimentos</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.department_id}>
                    <td>{r.name}</td>
                    <td>{r.headcount}</td>
                    <td>{r.invited}</td>
                    <td>{r.suppressed ? 'Oculto' : (r.consented ?? 'Oculto')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      <section className="card" aria-labelledby="inv-titulo">
        <h2 id="inv-titulo">Convites por setor</h2>
        <form onSubmit={generate} noValidate>
          <div className="grid-2">
            <SelectField
              id="dept"
              label="Setor"
              value={deptId}
              onChange={setDeptId}
              options={departments.map((d) => ({ value: d.id, label: `${d.name} (${d.headcount})` }))}
            />
            <TextField id="count" label="Quantidade de convites" type="number" min={1} max={200} value={count} onChange={(e) => setCount(e.target.value)} />
          </div>
          <div className="actions">
            <button type="submit" className="btn btn-primary" disabled={busy !== null}>
              {busy === 'invites' ? 'Gerando' : 'Gerar convites'}
            </button>
          </div>
        </form>
        {invites.length > 0 ? (
          <>
            <div className="actions">
              <button type="button" className="btn" onClick={exportCsv}>
                Exportar CSV dos links
              </button>
            </div>
            <div className="table-wrap">
              <table className="data">
                <caption className="sr-only">Convites gerados</caption>
                <thead>
                  <tr>
                    <th scope="col">Convite</th>
                    <th scope="col">Link</th>
                    <th scope="col">Validade</th>
                  </tr>
                </thead>
                <tbody>
                  {invites.map((i) => (
                    <tr key={i.invite_ref}>
                      <td className="mono">{i.invite_ref}</td>
                      <td className="mono">{i.url}</td>
                      <td>{formatDateTime(i.expires_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : null}
      </section>
    </>
  );
}
