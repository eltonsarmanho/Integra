import { useRef, useState, type ReactNode } from 'react';
import { ApiError, messageForError, messageForFieldCode } from '../../api/errors';
import { lookupCnpj, saveDraftStep, uploadLogo } from '../../api/company';
import type { CompanyContext, CompanyDraft, CompanyPerson } from '../../api/types';
import { Alert, CheckRow, focusFirst, SelectField, TextField } from '../../components/ui';
import { isValidCnpj, maskCnpj } from '../../lib/cnpj';
import { onlyDigits } from '../../lib/cpf';
import { checkLogoFile } from '../../lib/png';
import { CHANNELS, EMAIL_RE, SECTORS, SIZES } from './options';
import { feedbackFromError, type FormFeedback } from './serverErrors';

export interface StepProps {
  draft: CompanyDraft;
  onSaved: (d: CompanyDraft) => void;
  onBack?: () => void;
}

type Errs = Record<string, string>;

function useSaver(step: number, onSaved: (d: CompanyDraft) => void, known: string[]) {
  const [busy, setBusy] = useState(false);
  const [fb, setFb] = useState<FormFeedback | null>(null);
  async function save(body: unknown) {
    setBusy(true);
    setFb(null);
    try {
      onSaved(await saveDraftStep(step, body));
    } catch (err) {
      const f = feedbackFromError(err, known);
      setFb(f);
      const first = Object.keys(f.fields)[0];
      if (first) focusFirst([`f-${first}`]);
    } finally {
      setBusy(false);
    }
  }
  return { busy, fb, save };
}

function StepFooter({ busy, onBack, fb }: { busy: boolean; onBack?: () => void; fb: FormFeedback | null }) {
  return (
    <>
      {fb ? (
        <Alert>
          {fb.general}
          {fb.extra.length > 0 ? (
            <ul>
              {fb.extra.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          ) : null}
        </Alert>
      ) : null}
      <div className="actions">
        {onBack ? (
          <button type="button" className="btn" onClick={onBack}>
            Voltar
          </button>
        ) : null}
        <span className="spacer" />
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? 'Salvando' : 'Salvar e continuar'}
        </button>
      </div>
    </>
  );
}

function firstError(errs: Errs, order: string[]) {
  focusFirst(order.filter((k) => errs[k]).map((k) => `f-${k}`));
}

const REQUIRED = 'Campo obrigatório.';

/* ---------------- Etapa 1 ---------------- */

export function IdentificationStep({ draft, onSaved }: StepProps) {
  const d = draft.identification;
  const [cnpj, setCnpj] = useState(d ? maskCnpj(d.cnpj) : '');
  const [legalName, setLegalName] = useState(d?.legal_name ?? '');
  const [tradeName, setTradeName] = useState(d?.trade_name ?? '');
  const [sector, setSector] = useState(d?.sector ?? '');
  const [size, setSize] = useState(d?.size ?? '');
  const [website, setWebsite] = useState(d?.website ?? '');
  const [phone, setPhone] = useState(d?.phone ?? '');
  const [street, setStreet] = useState(d?.address?.street ?? '');
  const [number, setNumber] = useState(d?.address?.number ?? '');
  const [district, setDistrict] = useState(d?.address?.district ?? '');
  const [city, setCity] = useState(d?.address?.city ?? '');
  const [stateUf, setStateUf] = useState(d?.address?.state ?? '');
  const [logoRef, setLogoRef] = useState(d?.logo_ref ?? '');
  const [logoMsg, setLogoMsg] = useState<string | null>(null);
  const [logoBusy, setLogoBusy] = useState(false);
  const [lookupMsg, setLookupMsg] = useState<{ kind: 'info' | 'error'; text: string } | null>(null);
  const [errs, setErrs] = useState<Errs>({});
  const fileRef = useRef<HTMLInputElement>(null);
  const known = ['cnpj', 'legal_name', 'trade_name', 'sector', 'size', 'website', 'phone', 'logo_ref'];
  const { busy, fb, save } = useSaver(1, onSaved, known);
  const serverErrs = fb?.fields ?? {};
  const err = (k: string) => errs[k] ?? serverErrs[k] ?? null;

  async function doLookup() {
    if (!isValidCnpj(cnpj)) {
      setErrs((e) => ({ ...e, cnpj: 'Informe um CNPJ válido para consultar.' }));
      focusFirst(['f-cnpj']);
      return;
    }
    setLookupMsg(null);
    try {
      const r = await lookupCnpj(onlyDigits(cnpj));
      if (r.legal_name) setLegalName(r.legal_name);
      if (r.trade_name) setTradeName(r.trade_name);
      if (r.address) {
        setStreet(r.address.street ?? '');
        setNumber(r.address.number ?? '');
        setDistrict(r.address.district ?? '');
        setCity(r.address.city ?? '');
        setStateUf(r.address.state ?? '');
      }
      setLookupMsg({ kind: 'info', text: 'Dados sugeridos preenchidos. Confira e corrija o que for preciso.' });
    } catch (e) {
      if (e instanceof ApiError && (e.code === 'lookup_unavailable' || e.status === 404 || e.status === 503)) {
        setLookupMsg({ kind: 'info', text: 'A consulta automática não está disponível agora. Preencha os dados manualmente.' });
      } else {
        setLookupMsg({ kind: 'error', text: messageForError(e) });
      }
    }
  }

  async function onFile(file: File | undefined) {
    setLogoMsg(null);
    if (!file) return;
    const check = await checkLogoFile(file);
    if (!check.ok && check.code) {
      setLogoMsg(messageForFieldCode(check.code));
      if (fileRef.current) fileRef.current.value = '';
      return;
    }
    setLogoBusy(true);
    try {
      const r = await uploadLogo(file);
      setLogoRef(r.logo_ref);
      setErrs((e) => ({ ...e, logo_ref: '' }));
      setLogoMsg('Logo enviada e aprovada pelo servidor.');
    } catch (e) {
      const f = feedbackFromError(e, []);
      setLogoMsg(f.extra[0] ?? f.general);
    } finally {
      setLogoBusy(false);
    }
  }

  function submit(ev: React.FormEvent) {
    ev.preventDefault();
    const e: Errs = {};
    if (!isValidCnpj(cnpj)) e.cnpj = 'O CNPJ informado não é válido. Confira os números.';
    if (!legalName.trim()) e.legal_name = REQUIRED;
    if (!sector) e.sector = REQUIRED;
    if (!size) e.size = REQUIRED;
    if (website && !/^https:\/\/\S+$/.test(website)) e.website = 'Informe o endereço completo, começando com https://.';
    if (phone && !/^\d{10,11}$/.test(onlyDigits(phone))) e.phone = 'Informe o telefone com DDD, com 10 ou 11 números.';
    if (!logoRef) e.logo_ref = 'Envie a logo da empresa antes de continuar.';
    setErrs(e);
    if (Object.keys(e).length) {
      firstError(e, ['cnpj', 'legal_name', 'sector', 'size', 'website', 'phone', 'logo_ref']);
      return;
    }
    const address = Object.fromEntries(
      Object.entries({ street, number, district, city, state: stateUf.toUpperCase() }).filter(([, v]) => v.trim() !== ''),
    );
    void save({
      cnpj: onlyDigits(cnpj),
      legal_name: legalName.trim(),
      ...(tradeName.trim() ? { trade_name: tradeName.trim() } : {}),
      sector,
      size,
      ...(website ? { website } : {}),
      ...(phone ? { phone: onlyDigits(phone) } : {}),
      ...(Object.keys(address).length ? { address } : {}),
      logo_ref: logoRef,
    });
  }

  return (
    <form onSubmit={submit} noValidate aria-label="Identificação da empresa">
      <h2>Identificação da empresa</h2>
      <TextField
        id="f-cnpj"
        label="CNPJ"
        inputMode="numeric"
        autoComplete="off"
        placeholder="00.000.000/0000-00"
        value={cnpj}
        onChange={(e) => setCnpj(maskCnpj(e.target.value))}
        error={err('cnpj')}
      />
      <div className="actions" style={{ marginTop: 0, marginBottom: 16 }}>
        <button type="button" className="btn" onClick={() => void doLookup()}>
          Consultar dados pelo CNPJ
        </button>
      </div>
      {lookupMsg ? <Alert kind={lookupMsg.kind === 'error' ? 'error' : 'info'}>{lookupMsg.text}</Alert> : null}
      <TextField id="f-legal_name" label="Razão social" maxLength={200} value={legalName} onChange={(e) => setLegalName(e.target.value)} error={err('legal_name')} />
      <TextField id="f-trade_name" label="Nome fantasia" optional maxLength={200} value={tradeName} onChange={(e) => setTradeName(e.target.value)} error={err('trade_name')} />
      <div className="grid-2">
        <SelectField id="f-sector" label="Setor de atuação" value={sector} onChange={setSector} options={SECTORS} error={err('sector')} />
        <SelectField id="f-size" label="Porte" value={size} onChange={setSize} options={SIZES} error={err('size')} />
      </div>
      <div className="grid-2">
        <TextField id="f-website" label="Site" optional type="url" placeholder="https://" value={website} onChange={(e) => setWebsite(e.target.value)} error={err('website')} />
        <TextField id="f-phone" label="Telefone da empresa" optional type="tel" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} error={err('phone')} />
      </div>
      <fieldset>
        <legend className="optional">Endereço (opcional)</legend>
        <div className="grid-2">
          <TextField id="f-street" label="Rua" value={street} maxLength={200} onChange={(e) => setStreet(e.target.value)} />
          <TextField id="f-number" label="Número" value={number} maxLength={20} onChange={(e) => setNumber(e.target.value)} />
          <TextField id="f-district" label="Bairro" value={district} maxLength={120} onChange={(e) => setDistrict(e.target.value)} />
          <TextField id="f-city" label="Cidade" value={city} maxLength={120} onChange={(e) => setCity(e.target.value)} />
          <TextField id="f-state" label="UF" value={stateUf} maxLength={2} onChange={(e) => setStateUf(e.target.value.toUpperCase())} />
        </div>
      </fieldset>
      <div className={`field${err('logo_ref') ? ' has-error' : ''}`}>
        <label htmlFor="f-logo_ref">Logo da empresa</label>
        <p className="hint" id="logo-hint">
          Imagem PNG quadrada (proporção 1:1), com pelo menos 512 por 512 pixels e até 2 MiB. O servidor confere o arquivo novamente.
        </p>
        <input
          id="f-logo_ref"
          ref={fileRef}
          type="file"
          accept="image/png"
          aria-describedby={`logo-hint${logoMsg ? ' logo-msg' : ''}${err('logo_ref') ? ' logo-err' : ''}`}
          aria-invalid={err('logo_ref') ? true : undefined}
          onChange={(e) => void onFile(e.target.files?.[0])}
        />
        {logoBusy ? <p role="status">Enviando a logo</p> : null}
        {logoMsg ? (
          <p id="logo-msg" role="status" className={logoRef && logoMsg.startsWith('Logo enviada') ? 'muted' : 'err'}>
            {logoMsg}
          </p>
        ) : null}
        {logoRef && !logoMsg ? <p className="muted">Logo já enviada. Escolha outro arquivo para substituir.</p> : null}
        {err('logo_ref') ? (
          <p className="err" id="logo-err">
            {err('logo_ref')}
          </p>
        ) : null}
      </div>
      <StepFooter busy={busy || logoBusy} fb={fb} />
    </form>
  );
}

/* ---------------- Etapa 2 ---------------- */

interface SectorRow {
  key: number;
  name: string;
  headcount: string;
}

export function StructureStep({ draft, onSaved, onBack }: StepProps) {
  const s = draft.structure;
  const counter = useRef(0);
  const nextKey = () => ++counter.current;
  const [total, setTotal] = useState(s ? String(s.total_employees) : '');
  const [rows, setRows] = useState<SectorRow[]>(
    s ? s.sectors.map((x) => ({ key: nextKey(), name: x.name, headcount: String(x.headcount) })) : [{ key: nextKey(), name: '', headcount: '' }],
  );
  const [errs, setErrs] = useState<Errs>({});
  const { busy, fb, save } = useSaver(2, onSaved, ['total_employees']);
  const sum = rows.reduce((acc, r) => acc + (Number(r.headcount) || 0), 0);
  const totalNum = Number(total) || 0;
  const mismatch = totalNum > 0 && sum !== totalNum;

  function submit(ev: React.FormEvent) {
    ev.preventDefault();
    const e: Errs = {};
    if (!Number.isInteger(totalNum) || totalNum < 1) e.total_employees = 'Informe o total de colaboradores (mínimo 1).';
    rows.forEach((r, i) => {
      if (!r.name.trim()) e[`name-${i}`] = REQUIRED;
      const n = Number(r.headcount);
      if (!Number.isInteger(n) || n < 1) e[`count-${i}`] = 'Informe um número maior que zero.';
    });
    if (!e.total_employees && sum !== totalNum) e.sum = 'A soma dos setores precisa ser igual ao total de colaboradores.';
    setErrs(e);
    if (Object.keys(e).length) {
      focusFirst([
        ...(e.total_employees ? ['f-total_employees'] : []),
        ...rows.flatMap((_, i) => (e[`name-${i}`] ? [`sec-name-${i}`] : e[`count-${i}`] ? [`sec-count-${i}`] : [])),
        'sum-msg',
      ]);
      return;
    }
    void save({
      total_employees: totalNum,
      sectors: rows.map((r) => ({ name: r.name.trim(), headcount: Number(r.headcount) })),
    });
  }

  return (
    <form onSubmit={submit} noValidate aria-label="Estrutura da empresa">
      <h2>Estrutura da empresa</h2>
      <TextField
        id="f-total_employees"
        label="Total de colaboradores"
        type="number"
        min={1}
        inputMode="numeric"
        value={total}
        onChange={(e) => setTotal(e.target.value)}
        error={errs.total_employees ?? fb?.fields.total_employees ?? null}
      />
      <fieldset>
        <legend>Colaboradores por setor</legend>
        {rows.map((r, i) => (
          <div className="grid-2" key={r.key}>
            <TextField
              id={`sec-name-${i}`}
              label={`Nome do setor ${i + 1}`}
              maxLength={80}
              value={r.name}
              onChange={(e) => setRows((cur) => cur.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))}
              error={errs[`name-${i}`] ?? null}
            />
            <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end' }}>
              <div style={{ flex: 1 }}>
                <TextField
                  id={`sec-count-${i}`}
                  label={`Colaboradores no setor ${i + 1}`}
                  type="number"
                  min={1}
                  inputMode="numeric"
                  value={r.headcount}
                  onChange={(e) => setRows((cur) => cur.map((x, j) => (j === i ? { ...x, headcount: e.target.value } : x)))}
                  error={errs[`count-${i}`] ?? null}
                />
              </div>
              {rows.length > 1 ? (
                <button
                  type="button"
                  className="btn"
                  style={{ marginBottom: 16 }}
                  aria-label={`Remover setor ${i + 1}`}
                  onClick={() => setRows((cur) => cur.filter((_, j) => j !== i))}
                >
                  Remover
                </button>
              ) : null}
            </div>
          </div>
        ))}
        <button type="button" className="btn" onClick={() => setRows((cur) => [...cur, { key: nextKey(), name: '', headcount: '' }])}>
          Adicionar setor
        </button>
      </fieldset>
      <p id="sum-msg" tabIndex={-1} className={mismatch ? 'err' : 'muted'} role="status">
        Soma dos setores: {sum} de {totalNum || 0} colaboradores.
        {mismatch ? ' A soma precisa ser igual ao total.' : ''}
      </p>
      {errs.sum ? <Alert>{errs.sum}</Alert> : null}
      <StepFooter busy={busy} fb={fb} onBack={onBack} />
    </form>
  );
}

/* ---------------- Etapa 3 ---------------- */

function PersonFields({
  prefix,
  title,
  value,
  onChange,
  errs,
  withRole,
}: {
  prefix: string;
  title: string;
  value: CompanyPerson;
  onChange: (p: CompanyPerson) => void;
  errs: Errs;
  withRole: boolean;
}) {
  return (
    <fieldset className="card">
      <legend>{title}</legend>
      <TextField id={`${prefix}-name`} label="Nome" autoComplete="off" maxLength={120} value={value.name} onChange={(e) => onChange({ ...value, name: e.target.value })} error={errs[`${prefix}-name`] ?? null} />
      {withRole ? (
        <TextField id={`${prefix}-role`} label="Cargo" optional maxLength={120} value={value.role ?? ''} onChange={(e) => onChange({ ...value, role: e.target.value })} />
      ) : null}
      <TextField id={`${prefix}-email`} label="E-mail" type="email" autoComplete="off" maxLength={254} value={value.email} onChange={(e) => onChange({ ...value, email: e.target.value })} error={errs[`${prefix}-email`] ?? null} />
      <TextField id={`${prefix}-phone`} label="Telefone" optional type="tel" inputMode="tel" value={value.phone ?? ''} onChange={(e) => onChange({ ...value, phone: e.target.value })} error={errs[`${prefix}-phone`] ?? null} />
    </fieldset>
  );
}

export function ContactsStep({ draft, onSaved, onBack }: StepProps) {
  const c = draft.contacts;
  const blank: CompanyPerson = { name: '', email: '', role: '', phone: '' };
  const [lead, setLead] = useState<CompanyPerson>({ ...blank, ...(c?.pilot_lead ?? {}) });
  const [dpo, setDpo] = useState<CompanyPerson>({ ...blank, ...(c?.dpo ?? {}) });
  const [errs, setErrs] = useState<Errs>({});
  const { busy, fb, save } = useSaver(3, onSaved, []);

  function check(prefix: string, p: CompanyPerson, e: Errs) {
    if (!p.name.trim()) e[`${prefix}-name`] = REQUIRED;
    if (!EMAIL_RE.test(p.email.trim())) e[`${prefix}-email`] = 'Informe um e-mail válido.';
    if (p.phone && !/^\d{10,11}$/.test(onlyDigits(p.phone))) e[`${prefix}-phone`] = 'Informe o telefone com DDD, com 10 ou 11 números.';
  }
  function clean(p: CompanyPerson, withRole: boolean): CompanyPerson {
    return {
      name: p.name.trim(),
      email: p.email.trim(),
      ...(withRole && p.role?.trim() ? { role: p.role.trim() } : {}),
      ...(p.phone ? { phone: onlyDigits(p.phone) } : {}),
    };
  }

  function submit(ev: React.FormEvent) {
    ev.preventDefault();
    const e: Errs = {};
    check('lead', lead, e);
    check('dpo', dpo, e);
    setErrs(e);
    if (Object.keys(e).length) {
      focusFirst(Object.keys(e).map((k) => k));
      return;
    }
    void save({ pilot_lead: clean(lead, true), dpo: clean(dpo, false) });
  }

  return (
    <form onSubmit={submit} noValidate aria-label="Contatos">
      <h2>Contatos</h2>
      <p className="card-desc">Estes dados ficam protegidos no servidor e não aparecem em registros do sistema.</p>
      <PersonFields prefix="lead" title="Responsável pelo piloto" value={lead} onChange={setLead} errs={errs} withRole />
      <PersonFields prefix="dpo" title="Encarregado de dados (DPO)" value={dpo} onChange={setDpo} errs={errs} withRole={false} />
      <StepFooter busy={busy} fb={fb} onBack={onBack} />
    </form>
  );
}

/* ---------------- Etapa 4 ---------------- */

function YesNo({
  id,
  legend,
  value,
  onChange,
}: {
  id: string;
  legend: string;
  value: boolean | null;
  onChange: (v: boolean) => void;
}) {
  return (
    <fieldset className="field" id={id} tabIndex={-1}>
      <legend>{legend}</legend>
      <label className="radio-row">
        <input type="radio" name={id} checked={value === true} onChange={() => onChange(true)} />
        <span>Sim</span>
      </label>
      <label className="radio-row">
        <input type="radio" name={id} checked={value === false} onChange={() => onChange(false)} />
        <span>Não</span>
      </label>
    </fieldset>
  );
}

export function ContextStep({ draft, onSaved, onBack }: StepProps) {
  const x = draft.context;
  const [program, setProgram] = useState<boolean | null>(x ? x.wellbeing_program.exists : null);
  const [programName, setProgramName] = useState(x?.wellbeing_program.name ?? '');
  const [restriction, setRestriction] = useState<boolean | null>(x ? x.whatsapp_restriction.exists : null);
  const [channels, setChannels] = useState<string[]>(x?.internal_channels ?? []);
  const [start, setStart] = useState(x?.expected_start_date ?? '');
  const [days, setDays] = useState(x ? String(x.pilot_duration_days) : '');
  const [errs, setErrs] = useState<Errs>({});
  const { busy, fb, save } = useSaver(4, onSaved, ['expected_start_date', 'pilot_duration_days']);

  function submit(ev: React.FormEvent) {
    ev.preventDefault();
    const e: Errs = {};
    if (program === null) e.program = 'Escolha uma opção.';
    if (program && !programName.trim()) e.programName = 'Informe o nome do programa.';
    if (restriction === null) e.restriction = 'Escolha uma opção.';
    if (!start) e.start = REQUIRED;
    const n = Number(days);
    if (!Number.isInteger(n) || n < 1 || n > 366) e.days = 'Informe uma duração entre 1 e 366 dias.';
    setErrs(e);
    if (Object.keys(e).length) {
      focusFirst(['program', 'f-programName', 'restriction', 'f-start', 'f-days'].filter((id) => {
        const k = id.replace(/^f-/, '');
        return e[k];
      }));
      return;
    }
    const body: CompanyContext = {
      wellbeing_program: program ? { exists: true, name: programName.trim() } : { exists: false },
      whatsapp_restriction: { exists: restriction === true },
      internal_channels: channels,
      expected_start_date: start,
      pilot_duration_days: n,
    };
    void save(body);
  }

  return (
    <form onSubmit={submit} noValidate aria-label="Contexto do piloto">
      <h2>Contexto do piloto</h2>
      <YesNo id="program" legend="A empresa já tem um programa de bem-estar?" value={program} onChange={setProgram} />
      {errs.program ? <p className="err">{errs.program}</p> : null}
      {program ? (
        <TextField id="f-programName" label="Nome do programa" maxLength={200} value={programName} onChange={(e) => setProgramName(e.target.value)} error={errs.programName ?? null} />
      ) : null}
      <YesNo id="restriction" legend="Existe alguma restrição ao uso de WhatsApp com os colaboradores?" value={restriction} onChange={setRestriction} />
      {errs.restriction ? <p className="err">{errs.restriction}</p> : null}
      <fieldset className="field">
        <legend>Canais internos de comunicação</legend>
        {CHANNELS.map((c) => (
          <CheckRow
            key={c.value}
            id={`ch-${c.value}`}
            checked={channels.includes(c.value)}
            onChange={(on) => setChannels((cur) => (on ? [...cur, c.value] : cur.filter((v) => v !== c.value)))}
          >
            {c.label}
          </CheckRow>
        ))}
      </fieldset>
      <div className="grid-2">
        <TextField id="f-start" label="Data prevista de início" type="date" value={start} onChange={(e) => setStart(e.target.value)} error={errs.start ?? fb?.fields.expected_start_date ?? null} />
        <TextField id="f-days" label="Duração do piloto (em dias)" type="number" min={1} max={366} inputMode="numeric" value={days} onChange={(e) => setDays(e.target.value)} error={errs.days ?? fb?.fields.pilot_duration_days ?? null} />
      </div>
      <StepFooter busy={busy} fb={fb} onBack={onBack} />
    </form>
  );
}

export function Section({ children }: { children: ReactNode }) {
  return <div className="card">{children}</div>;
}
