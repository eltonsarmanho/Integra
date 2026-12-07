# TDD-003 — Identidade, Acesso, Consentimento e LGPD

| Campo | Valor |
|---|---|
| Tech Lead | TBD (OQ-GOV-01) |
| DPO/Encarregado | TBD (OQ-GOV-01) — decisões jurídicas marcadas "a validar" |
| Time | Dev plataforma (backend/frontend/infra); Dev WhatsApp (bot, externo) |
| Épico/Ticket | TBD |
| Status | IN_REVIEW |
| Versão | 0.1.0 |
| Criado / Atualizado | 2026-12-07 / 2026-12-07 |
| Depende de | TDD-000, ADR-0004, ADR-0006, ADR-0007, ADR-0009, ADR-0010 |
| Documentos irmãos | `docs/privacy/{DATA_INVENTORY,ROPA,DPIA_RIPD,RETENTION_AND_DELETION,DATA_SUBJECT_REQUESTS}.md`, `docs/security/{THREAT_MODEL,INCIDENT_RESPONSE,ACCESS_CONTROL_MATRIX}.md` |
| Gerado com | skill `technical-design-doc-creator` (20 seções) |

> **Aviso.** Este documento descreve **medidas técnicas e organizacionais propostas**. Medidas técnicas não demonstram, sozinhas, conformidade com a LGPD. Base legal, papéis (controlador/operador), prazos de retenção, comunicação de incidentes e tratamento pós-revogação são decisões do controlador/DPO/jurídico e estão marcadas **"a validar"** com responsável.

## 1. Cabeçalho e metadados
Ver tabela acima. Convenção: **[PROPOSTA]** = valor sugerido pela engenharia, sem aprovação; **[A VALIDAR: dono]** = decisão alheia à engenharia.

## 2. Contexto

O INTEGRA Sono trata respostas autorrelatadas sobre sono, sonolência (Epworth), humor, fadiga, cognição, hábitos e sinais de alerta — dados pessoais sensíveis referentes à saúde (LGPD art. 5º, II; art. 11) — de colaboradores de empresas contratantes, coletados por um bot WhatsApp externo que consome a Integration API v1 (TDD-000, ADR-0004). Há relação de emprego entre titular e empresa contratante, o que fragiliza a voluntariedade e exige que a empresa **nunca** veja dados individuais.

**Situação atual:** os artefatos de origem coletam CPF/telefone como respostas de questionário (SQL-C01), usam hash simples de CPF (SQL-C02), modelam consentimento como resposta (SQL-C03, CONF-02) e gravam dados de saúde em `localStorage` (PROT-D-01/02). As ADRs 0004/0006/0007/0009/0010 definem a direção; este TDD detalha o desenho.

**Domínio:** Identity & Access, Participants (cofre de identidade), Privacy & Consent, Audit, Insights (proteção de agregados), Safety (acesso assistencial).

**Stakeholders:** titulares (colaboradores), empresa contratante, Administrador INTEGRA, Responsável científico, Profissional assistencial, Dev WhatsApp, DPO/jurídico, operação/infra.

## 3. Problema e motivação

| # | Problema | Impacto |
|---|---|---|
| P1 | Identidade, consentimento e saúde misturados no modelo de origem | Vazamento de uma tabela expõe identidade + saúde; prova de consentimento frágil |
| P2 | Pseudonimização ineficaz (hash simples de CPF, unicidade global) | CPF recuperável por dicionário; correlação entre empresas; enumeração |
| P3 | Sem modelo de autorização por objeto/tenant | BOLA/IDOR (API1:2023) entre empresas; admin com acesso irrestrito a respostas |
| P4 | Agregados protegidos só por `n ≥ 5` | Reidentificação por diferença/interseção (SQL-A08) |
| P5 | Sem fluxos de direitos do titular, retenção e incidente | Impossível atender art. 18 e responder a incidente com evidência |

**Por que agora:** F4 (IAM/Tenancy/Consent) é pré-requisito de todos os módulos com dados pessoais (TDD-000 §6); nenhum dado real pode entrar antes do RIPD aprovado.
**Se não resolver:** bloqueio do piloto (Etapa A); risco de incidente com dado sensível em contexto laboral.

## 4. Escopo

### Dentro (MVP)
- Identidade administrativa: senha Argon2id, TOTP obrigatório, sessão em cookie, CSRF, bloqueio progressivo, step-up.
- Identidades de serviço: client OAuth2 do bot, papéis de banco, jobs, backup.
- RBAC + autorização por objeto/propriedade + escopo de tenant + RLS como defesa adicional.
- Consentimento granular append-only e gate de coleta (ADR-0010).
- Cofre de identidade (ADR-0006): AEAD envelope, HMAC versionado, gestão de chaves MVP, rotação.
- Decisões de minimização (CPF, diagnóstico, medicação, gênero, < 18, texto livre).
- Fluxos de direitos do titular (DSR), retenção/eliminação, proteção de agregados (ADR-0009), acesso assistencial com quebra de vidro, auditoria append-only, regra de LLM.
- Documentos de privacidade e segurança listados no cabeçalho.

### Fora (V1)
- Autenticação do participante na web (OQ-PROD-01) — titular atua só via WhatsApp.
- OIDC/SSO gerenciado para admins (OQ-PROD-05; porta prevista).
- KMS/Vault gerenciado (evolução prevista, §5.6.4).
- Privacidade diferencial/ruído calibrado nos agregados.
- Decisões jurídicas (base legal, prazos definitivos, papéis).

### Futuro
WebAuthn/passkeys para admins; KMS com HSM; webhooks assinados ao bot; anonimização estatística avançada para pesquisa.

## 5. Solução técnica

### 5.1 Visão geral

```mermaid
flowchart LR
  subgraph Humanos
    ADM[Admin / Científico / Assistencial]:::h
    EMP[Gestor Empresa]:::h
  end
  BOT[Bot WhatsApp\nclient OAuth2]:::s
  subgraph API[integra-api]
    AUTH[Identity & Access\nsessão, MFA, tokens]
    POL[Policy Engine\nRBAC + objeto + tenant]
    CONS[Privacy & Consent\nrequire_consent]
    VAULT[Participants/Identity\ncofre AEAD+HMAC]
    AGG[Insights\nagregados pré-computados]
    AUD[Audit\nappend-only]
  end
  KEYS[(Segredos MVP\nDocker secrets tmpfs)]
  DB[(PostgreSQL\nschemas por módulo\nRLS)]
  ADM -->|cookie + CSRF + MFA| AUTH
  EMP -->|cookie + CSRF + MFA| AUTH
  BOT -->|JWT scopes| AUTH
  AUTH --> POL --> CONS
  POL --> VAULT
  POL --> AGG
  VAULT -.KEK/HMAC keys.-> KEYS
  CONS --> DB
  VAULT --> DB
  AGG --> DB
  AUTH --> AUD
  POL --> AUD
  AUD --> DB
  classDef h fill:#eef;
  classDef s fill:#efe;
```

Ordem fixa por requisição: **autenticar → resolver principal e escopo → autorizar função → carregar recurso com filtro de tenant → autorizar objeto/propriedade → gate de consentimento (escritas e leituras de dados do titular) → executar → auditar**. Qualquer falha nega (default deny).

### 5.2 Identidade administrativa (humanos do painel)

| Controle | Desenho [PROPOSTA] | Observações |
|---|---|---|
| Hash de senha | **Argon2id**, `m = 64 MiB`, `t = 3`, `p = 1`, salt 16 bytes, saída 32 bytes; parâmetros guardados no hash (formato PHC); rehash transparente no login quando parâmetros mudarem | Piso absoluto: `m = 19 MiB, t = 2, p = 1` (recomendação OWASP Password Storage). Calibrar no host-alvo (alvo 200–500 ms em 1 vCPU); limitar concorrência de verificação a 2 para evitar exaustão de memória (DoS) |
| Política de senha | ≥ 15 caracteres, máx. ≥ 128; sem regras de composição; sem expiração periódica; bloqueio de senhas vazadas/comuns por lista **offline** (sem enviar hash a terceiros) | Troca obrigatória só por suspeita de comprometimento |
| MFA | **TOTP** (RFC 6238; SHA-1, 6 dígitos, 30 s, tolerância ±1 passo); anti-replay (último passo usado gravado); segredo 160 bits cifrado com AEAD (chave `K_totp`, distinta do cofre); 10 códigos de recuperação de uso único (Argon2id) | Obrigatório para **todos** os perfis do painel (Admin, Científico, Assistencial, Empresa) — RS-09 cobre os três primeiros; Empresa [A VALIDAR: Gestão — OQ-SEC-01]. Enrolment no primeiro login com senha provisória de uso único (expira 72 h) |
| Sessão | ID opaco de 256 bits (CSPRNG), armazenado no servidor **como hash** (tabela `iam.session`, sem Redis — ADR-0005); cookie `__Host-integra_sid`, `HttpOnly; Secure; SameSite=Strict; Path=/`, sem `Domain` | Ociosidade: 15 min (Admin/Científico/Assistencial), 30 min (Empresa); absoluta: 8 h. Rotação do ID no login, no MFA e em mudança de papel. Logout e "encerrar todas as sessões" invalidam no servidor |
| Step-up | Reautenticação TOTP se última verificação > 5 min para: quebra de vidro, exportação, gestão de usuários/clients, operações de chave, alteração de k | Auditado |
| CSRF | Token sincronizador por sessão (≥ 128 bits), enviado em header `X-CSRF-Token` em métodos não seguros + verificação de `Origin`/`Sec-Fetch-Site` = same-origin; `SameSite=Strict` como camada adicional | ADR-0007 cita "token duplo": esta proposta usa token vinculado à sessão no servidor (equivalente seguro do double-submit assinado) |
| CORS | Sem CORS no painel (mesmo site). API de integração sem CORS (consumo servidor-servidor) | |
| Bloqueio | Por conta: após 5 falhas, atraso exponencial (1, 2, 4… s, teto 60 s); 10 falhas em 15 min → bloqueio temporário de 15 min + e-mail ao usuário + evento de segurança. Por IP: 20 tentativas/min. TOTP: 5 tentativas por desafio | Sem bloqueio permanente automático (evita DoS por bloqueio); desbloqueio manual auditado |
| Antienumeração | Mesma resposta e tempo aproximado para usuário inexistente/senha errada/conta bloqueada; recuperação de senha sempre "se existir, enviaremos" | RS-12 |
| Recuperação | Link de uso único (256 bits, hash no servidor, 30 min) + **exige TOTP ou código de recuperação**; perda de ambos → redefinição por outro Admin com verificação fora de banda, auditada | |
| Provisionamento | Somente Admin cria usuários; papel e escopo (empresas/campanhas) atribuídos explicitamente; revisão trimestral de acessos | Usuário Empresa vinculado a exatamente 1 tenant |

### 5.3 Identidades de serviço

| Identidade | Mecanismo | Escopo/privilégios | Rotação/revogação |
|---|---|---|---|
| Bot WhatsApp | OAuth2 Client Credentials (ADR-0004); `client_secret` ≥ 256 bits armazenado em Argon2id; JWT EdDSA 10 min, `aud=integra-integration`, `kid` | Scopes `wa.*` mínimos; sem rotas `/admin` ou `/company`; nunca recebe `participant_id`, só `participant_ref` | Segredo: 90 dias [PROPOSTA] com sobreposição de 2 segredos ativos por 7 dias; revogação imediata invalida emissão; tokens expiram em ≤ 10 min. Opcional: allowlist de IP/mTLS (OQ-SEC-03) |
| Chave de assinatura JWT | Ed25519 em Docker secret | Somente processo da API | 180 dias; JWKS interno com 2 `kid` válidos na transição |
| `integra_owner` (DB) | senha em secret | DDL/migrations; não usado em runtime | Por release/incidente |
| `integra_app` (DB) | senha em secret | DML nos schemas operacionais; **sem** acesso a `identity`; `INSERT` apenas em `audit`; sem superuser/BYPASSRLS | 90 dias |
| `integra_identity` (DB) [PROPOSTA] | senha em secret, pool exclusivo do adaptador Identity | Único papel com DML em `identity.*` | 90 dias |
| `integra_readonly_agg` (DB) | senha em secret | `SELECT` só nas views `insights.published_*` | 90 dias |
| Jobs (`integra-jobs`) | mesmo código, papel `integra_app`; sem endpoint de rede | Expiração, agregação, expurgo, outbox | — |
| Backup | papel `integra_backup` (leitura para `pg_dump`) + chave pública `age` do destino | Não tem a chave privada de restore | Chave de restore sob custódia dupla (OQ-SEC-02) |

Segredos: Docker secrets (tmpfs `/run/secrets`), nunca em `.env` versionado, imagem, logs ou backups do banco. Secret scanning no CI.

### 5.4 Autorização: RBAC + objeto + tenant

- **Modelo:** `principal = {tipo, id, papel, escopos: [tenant_id|campaign_id], mfa_at, scopes_oauth}`. Matriz completa em `docs/security/ACCESS_CONTROL_MATRIX.md` (default deny; Admin **não** lê respostas sensíveis por padrão).
- **Nível função:** cada caso de uso declara `action` (ex.: `campaign.update`); o Policy Engine consulta matriz versionada no código (revisada por PR).
- **Nível objeto:** todo repositório recebe `TenantScope` obrigatório e filtra por `tenant_id` na própria consulta (não após carregar). Recurso fora do escopo → **404** (não 403) para não revelar existência.
- **Nível propriedade:** DTOs de saída por papel (allowlist de campos); entrada com `extra="forbid"` (mass assignment — API3:2023).
- **Banco:** FKs compostas `(id, tenant_id)` (SQL-A03..A05); **RLS** nas tabelas com `tenant_id` usando `SET LOCAL app.tenant_id`/`app.role` por transação; `integra_app` sem BYPASSRLS. RLS é defesa adicional, não a barreira primária.
- **Bot:** escopo é o `participant_ref` resolvido; o backend mapeia `participant_ref → participant_id` e verifica que a matrícula está ativa. Bot não pode listar participantes.
- **Cross-tenant:** somente Admin/Científico com escopo explícito multi-tenant; nunca Empresa.

### 5.5 Consentimento e gate (ADR-0010)

**Finalidades propostas** [A VALIDAR: DPO — OQ-LGPD-10]:

| Código | Finalidade | Obrigatória para participar? | Hipótese legal sugerida (a validar) |
|---|---|---|---|
| `program.participation` | Participar do programa e receber mensagens | Sim | Consentimento (art. 7º, I) ou outra a definir |
| `health.data` | Tratar respostas de saúde para devolutivas individuais | Sim (sem ela não há programa) | Consentimento específico e destacado (art. 11, I) — OQ-LGPD-02 |
| `contact.whatsapp` | Contato pelo WhatsApp (lembretes, check-ins) | Sim (canal único no MVP) | Consentimento |
| `aggregate.reporting` | Inclusão em indicadores agregados à empresa | A decidir | Depende de os agregados serem anonimizados (OQ-LGPD-11) |
| `research.secondary` | Uso científico posterior (pseudonimizado/anonimizado) | **Não** (opcional, separado) | Consentimento ou art. 11, II, c (estudos por órgão de pesquisa) — a validar |
| `assist.contact` | Contato por profissional assistencial em sinal de alerta | Não (opcional) | A validar (OQ-LGPD-12) |

**Evento** (`privacy.consent_event`, imutável): `id`, `participant_id`, `tenant_id`, `purpose`, `action` (GRANTED/DENIED/REVOKED), `notice_version_id` (texto + SHA-256 do texto), `channel` (`whatsapp_bot`/`admin_assisted`), `origin_client_id`, `occurred_at` (UTC), `evidence_ref` (ID da mensagem do provedor, **sem conteúdo**), `recorded_by`. **Sem IP/user-agent** (OQ-LGPD-06). Estado atual = último evento por finalidade (view).

**Regras do gate:**
1. `require_consent(purpose)` em todo caso de uso que grava **ou lê** dados do titular (exceto: registrar consentimento, exercer direitos, `resolve`). Ausente/revogado → 403 `consent_required` (Problem Details) sem dados.
2. O texto do aviso é servido pela API (`GET …/notices/current`); o bot não pode registrar consentimento para versão que não seja a vigente.
3. Ação afirmativa explícita por finalidade (botão/resposta específica); silêncio, uso do WhatsApp ou vínculo empregatício **não** são consentimento. Aceite da empresa (contratual) nunca substitui o do titular (CONF-13).
4. Mudança material do aviso → nova versão → reconsentimento antes de novas coletas.
5. Revogação (`sair` ou por finalidade): efeito **imediato** em novas operações (gate nega na mesma transação), evento `participant.withdrawn`/`consent.updated` na outbox, cancelamento de lembretes, exclusão de agregados **futuros**; destino dos dados já coletados conforme OQ-LGPD-07 (proposta em RETENTION_AND_DELETION §4).
6. Recusa (`DENIED`) grava evento mínimo para não reabordar (lista de supressão por HMAC — OQ-LGPD-13).

### 5.6 Cofre de identidade (ADR-0006)

#### 5.6.1 Dados no cofre (`identity` schema)
| Campo | Armazenamento | Necessidade |
|---|---|---|
| Telefone E.164 | AEAD + `phone_lookup_hmac` | Contato e resolução pelo bot |
| Apelido/nome de tratamento | AEAD | Opcional, informado pelo titular (OQ-LGPD-17) |
| CPF | **não coletado** | OQ-LGPD-03 / CONF-04 |
| E-mail do participante | **não coletado** no MVP | — |

#### 5.6.2 Criptografia (envelope)
- **AEAD:** AES-256-GCM via biblioteca mantida (`cryptography`); nonce 96 bits aleatório por cifragem; **DEK de 256 bits por registro de participante**; DEK cifrada (wrap) pela **KEK** com AES-256-GCM, guardando `kek_version`.
- **AAD:** `tenant_id ‖ participant_id ‖ field_name ‖ schema_version` — impede mover ciphertext entre registros/campos.
- **Formato armazenado:** `{alg, kek_version, wrapped_dek, nonce, ciphertext+tag}` por campo.
- Sem criptografia própria; sem modo ECB/CBC; sem reuso de nonce (nonce aleatório com DEK por registro mantém volume por chave muito abaixo do limite de 2³² cifragens).

#### 5.6.3 HMAC de busca
- `phone_lookup_hmac = HMAC-SHA-256(K_lookup[v], "phone:v1:" ‖ E.164 normalizado)`, coluna `hmac_key_version`.
- Chaves **por finalidade** (lookup de telefone ≠ lista de supressão ≠ TOTP) e por ambiente.
- Unicidade `(tenant_id, phone_lookup_hmac)`. A chave é global (o bot não informa tenant no `resolve`), logo um leitor do schema `identity` **com** a chave poderia correlacionar a mesma pessoa entre tenants — risco residual aceito e restrito pelo grant exclusivo de `integra_identity` (alternativa por-tenant em §14).
- Resposta de `resolve` indistinguível para não cadastrado/inelegível/recusado (RS-12) + rate limit por client.

#### 5.6.4 Gestão de chaves

| Aspecto | MVP [PROPOSTA] | Futuro |
|---|---|---|
| Custódia KEK, `K_lookup`, `K_totp`, chave JWT | Docker secrets (tmpfs, 0400, só container API/jobs), fora do volume e do dump do banco | KMS/Vault Transit (cifragem como serviço; KEK nunca sai do KMS) |
| Backup de chaves | Cópia cifrada com `age` para 2 custodiantes (envelopes separados, fora da VM); sem chave = dados do cofre irrecuperáveis | HSM/KMS com política de recuperação |
| Separação | Chaves e backups de banco em destinos e credenciais diferentes | idem |
| Rotação KEK | Anual ou por incidente: nova versão; job re-envolve DEKs (não recifra dados); versão antiga só leitura até 0 referências | Rotação gerenciada |
| Rotação DEK | Ao atualizar o campo (nova DEK) | idem |
| Rotação `K_lookup` | Anual/incidente: grava HMAC v+1 para todos (decifra telefone e recalcula em job); durante transição, `resolve` consulta v+1 e depois v; remove v ao final | idem |
| Acesso/auditoria | Leitura de secrets restrita ao usuário de operação; toda rotação registrada em `audit` e no runbook | Logs do KMS |
| Risco residual | Chave e banco no **mesmo host** compartilhado (VM-03): comprometimento do host expõe ambos | Mitigado pelo KMS externo |

### 5.7 Pseudonimização × anonimização

| Dado | Situação | Rótulo correto |
|---|---|---|
| Respostas ligadas a `participant_id` (UUID) | Reidentificável por quem acessa o cofre ou tem contexto (setor, turno, horários) | **Pseudonimizado** — continua dado pessoal (art. 5º) |
| `participant_ref` no bot | Mapeável ao titular pelo backend e pelo próprio bot (que conhece o telefone) | Pseudonimizado |
| Export de pesquisa sem IDs, com setor/turno/datas | Ainda reidentificável por combinação | Pseudonimizado até avaliação de risco |
| Agregados publicados com k e supressão complementar | Baixo risco, não nulo | **"Protegido"**; classificar como anonimizado só após decisão (OQ-LGPD-11) |
| Dados após eliminação do cofre + generalização (faixas, sem datas exatas) + k | Candidato a anonimizado (art. 5º, III e XI) — a validar | Exige teste de reidentificação documentado |

Regra: nenhum documento, tela ou log chama de "anônimo" um dado reidentificável.

### 5.8 Decisões de minimização

| Item | Origem | Decisão proposta | Responsável |
|---|---|---|---|
| CPF | SQL Q03, protótipo Q01 | **Não coletar**; vínculo por convite + telefone | [A VALIDAR: Jurídico + Produto — OQ-LGPD-03] |
| Diagnóstico de sono (14 opções) | SQL Q05_DIAG, protótipo Q03 | **Excluir** do MVP | [A VALIDAR: Científico + Jurídico — OQ-SCI-03] |
| Medicações | SQL Q25, texto livre `q23_outros` | **Excluir**; nenhum campo de texto livre no Scan | idem |
| Gênero | SQL Q01 | **Excluir**; se necessário a análises, opcional com "prefiro não informar" e sem uso em recortes | idem |
| Idade < 18 | SQL Q02 | **Inelegível**: autodeclaração booleana "tenho 18 anos ou mais" antes do aviso; sem data de nascimento | [A VALIDAR: Jurídico — OQ-LGPD-05] |
| IP/user-agent em aceites | SQL `aceite_lgpd`, PROT-C-05 | Não guardar para titulares; para aceite contratual de usuário admin, IP só no log de segurança (90 dias) | [A VALIDAR: Jurídico — OQ-LGPD-06] |
| Faixa etária, setor, turno | Scan/campanha | Coletar só se usados em indicador aprovado; recortes sujeitos a k | Científico |
| Conteúdo de mensagens | Bot | Plataforma **não** recebe texto livre de conversa; só respostas estruturadas e IDs de mensagem | — |

### 5.9 Fluxos de direitos do titular
Detalhe em `docs/privacy/DATA_SUBJECT_REQUESTS.md`. Canal primário: comandos WhatsApp (`meus dados`, `corrigir`, `pausar`, `sair`, `apagar meus dados`) → endpoint `…/participants/{participant_ref}/data-requests` com escopo `wa.dsr.write`; canal secundário: e-mail do encarregado → Admin com permissão `privacy.dsr.manage` (sem ver respostas). Verificação de identidade = posse do número (mensagem originada no próprio WhatsApp, autenticada pelo provedor) — **sem coletar documento extra**. Cada pedido vira `privacy.dsr_request` com estado e prazo.

### 5.10 Retenção e eliminação
Detalhe em `docs/privacy/RETENTION_AND_DELETION.md`. Mecanismo: job diário `retention_sweeper` dirigido por tabela `privacy.retention_policy` (categoria → prazo → ação: ELIMINAR/ANONIMIZAR/BLOQUEAR), com dry-run, contagem auditada e sem `ON DELETE CASCADE` em evidências (SQL-A07). Eliminação de identidade = apagar linhas do cofre (crypto-shredding da DEK) — dados pseudonimizados remanescentes deixam de ser vinculáveis ao telefone. Backups expiram por rotação; restore reaplica a lista de eliminações (`privacy.erasure_ledger`, contendo só `participant_id` e data).

### 5.11 Proteção de agregados (ADR-0009)

**Regras [PROPOSTA]:** `k` default **10**, mínimo absoluto **5**, configurável por campanha só por Admin com step-up (OQ-PRIV-01); somente indicadores pré-computados por job e publicados por período fixo (semana ISO/ciclo) como **snapshot imutável**; um único eixo de recorte por vez (setor **ou** turno), nunca cruzado; supressão primária (célula < k) e complementar; contagens de alcance/adesão arredondadas para múltiplo de 5 e apenas no nível empresa; T0–T1 só para coorte pareada ≥ k nos dois tempos; distribuições categóricas suprimidas se uma categoria concentrar ≥ (n − 1) respondentes (dominância) [regra a validar]; nenhum filtro livre, exportação de microdados ou endpoint de contagem por parâmetro.

**Exemplos de ataque por diferença (dados sintéticos):**

| # | Ataque | Exemplo | Por que `n ≥ k` não basta | Contramedida |
|---|---|---|---|---|
| A1 | Subtração de subgrupo | Setor Operações: n = 12, média 6,5 h; Operações × turno noite: n = 11, média 6,6 h → 12×6,5 − 11×6,6 = **5,4 h** do único diurno | Ambas as células ≥ k | Sem recortes cruzados; complementar: diferença pai − filho ≥ k ou suprimir |
| A2 | Total − setores | Empresa n = 36, média 6,8 h; setor A n = 15, 7,0 h; B n = 14, 6,9 h; C n = 7 suprimido → C = (36×6,8 − 15×7,0 − 14×6,9)/7 = **6,2 h** | Supressão primária isolada é revertida pelo total | Supressão complementar: suprimir também a menor célula irmã ou o total |
| A3 | Janelas sobrepostas | Semana 1–7: n = 20; janela 2–8: n = 21 → valores do participante que entrou | Cada janela ≥ k | Só períodos fixos não sobrepostos |
| A4 | Antes/depois de revogação | Ciclo n = 15 publicado; após uma saída o recálculo mostra n = 14 → diferença revela os valores de quem saiu (e que saiu) | Ambos ≥ k | Snapshots imutáveis; recálculo de período publicado não exposto; saídas refletidas só em períodos futuros (a validar com OQ-LGPD-07) |
| A5 | Participação como dado | Setor com 10 convidados e "adesão 90%" → gestor sabe que exatamente 1 pessoa (identificável por exclusão) recusou | Contagem de adesão é sobre pessoas conhecidas | Adesão só no nível empresa, arredondada; nunca por setor pequeno |
| A6 | Homogeneidade | Setor n = 10, 100% "sono ruim" → todo membro do setor tem sono ruim | k-anonimato não garante diversidade | Regra de dominância; faixas largas |
| A7 | Conhecimento externo | Gestor sabe que só uma pessoa trabalha à noite no setor | Recorte por turno isola | Recorte por turno só se todas as células ≥ k e sem cruzamento com setor |

### 5.12 Acesso assistencial (quebra de vidro)

| Elemento | Desenho [PROPOSTA] |
|---|---|
| Quem | Usuário com papel Profissional assistencial, MFA, vínculo profissional registrado (conselho/registro como metadado do usuário), escopo por tenant |
| Quando (acesso normal) | Apenas a **casos** (`safety.case`) originados por evento de segurança cuja regra aprovada (OQ-SCI-04) exige acompanhamento **e** com `assist.contact` concedido (OQ-LGPD-12) |
| Concessão | `access_grant {user, case_id, purpose_code, justificativa (categoria + texto curto sem dado clínico), expires_at}`; duração default **24 h**, máx. 72 h; renovação exige nova justificativa |
| Quebra de vidro | Acesso a participante **sem** caso aberto: step-up MFA, justificativa obrigatória, duração **1 h**, alerta imediato a DPO e Responsável científico, revisão obrigatória em ≤ 72 h com registro de conclusão |
| O que vê | Mínimo: `participant_ref`, regra acionada, orientação enviada, estado do encaminhamento, respostas **dos itens que dispararam** a regra; telefone só se `assist.contact` concedido (decifragem auditada campo a campo) |
| Proibições | Sem listagem/busca livre de participantes; sem exportação; sem compartilhamento com empresa |
| Encerramento | Expiração automática; revogação manual; acesso pós-expiração → 404 |
| Auditoria | Cada leitura gera evento (quem, caso, campos, justificativa, grant); relatório semanal ao DPO; alerta de acesso fora de 07–20h local [PROPOSTA] |

### 5.13 Auditoria append-only

- Tabela `audit.audit_event` (particionada por mês): `event_id`, `occurred_at`, `actor_type` (user/service/job), `actor_id`, `actor_role`, `tenant_id`, `action`, `resource_type`, `resource_id` (UUID; nunca telefone/CPF), `outcome` (allow/deny/error), `reason_code`, `grant_id`, `correlation_id`, `prev_hash`, `row_hash`.
- **Nunca** conteúdo: respostas, texto de justificativa clínica, telefone, segredos. Justificativas ficam em `safety.access_grant` (acesso restrito) e o evento referencia o `grant_id`.
- Imutabilidade: `integra_app` só tem `INSERT`; trigger bloqueia `UPDATE/DELETE/TRUNCATE`; **cadeia de hash** `row_hash = HMAC-SHA-256(K_audit, prev_hash ‖ conteúdo canônico)`; job diário exporta o hash-cabeça para destino externo (junto ao backup, OQ-SEC-06) e verifica a cadeia.
- Eventos obrigatórios: login/falha/MFA/bloqueio; criação/alteração de usuários, papéis, clients, chaves; consentimento; DSR; leituras de identidade decifrada; acessos assistenciais e quebra de vidro; publicação de agregados e alteração de k; exportações; negações 403/404 por política (para detecção de BOLA).
- Retenção: proposta em RETENTION_AND_DELETION (5 anos); expurgo por partição, por papel `integra_owner`, auditado.

### 5.14 Regra de LLM

| Regra | Detalhe |
|---|---|
| R-LLM-1 | A plataforma **não** integra LLM no MVP e não envia dados a provedores de IA |
| R-LLM-2 | A Integration API não expõe ao bot respostas brutas além do necessário ao fluxo; insights são textos aprovados e parametrizados |
| R-LLM-3 | Se o bot usar LLM (NLU/geração), **proibido** enviar telefone, nome, `participant_ref`, respostas, escores, alertas ou texto livre sobre saúde sem: avaliação aprovada, contrato/DPA, análise de transferência internacional e hipótese legal (OQ-LGPD-08) — cláusula no acordo com o 2º dev |
| R-LLM-4 | Dados de teste/fixtures/prompts de desenvolvimento: sempre sintéticos |
| R-LLM-5 | Registro de interação IA (US8.2) guarda tipo, regra, resultado — **sem** o texto da mensagem |

### 5.15 APIs afetadas (resumo; contrato em `docs/api/openapi.yaml`)

| Rota | Método | Autorização | Observação |
|---|---|---|---|
| `/api/v1/auth/login`, `/auth/mfa/verify`, `/auth/logout`, `/auth/step-up` | POST | público / sessão | rate limit, antienumeração |
| `/api/v1/oauth/token` | POST | client credentials | só `grant_type=client_credentials` |
| `/api/v1/integrations/whatsapp/consents` | POST | `wa.consents.write` | Idempotency-Key |
| `/api/v1/integrations/whatsapp/notices/current` | GET | `wa.content.read` | texto + versão + hash |
| `/api/v1/integrations/whatsapp/participants/{participant_ref}/data-requests` | POST | `wa.dsr.write` | acesso, correção, eliminação, portabilidade |
| `/api/v1/admin/users`, `/admin/service-clients` | CRUD | Admin + step-up | |
| `/api/v1/admin/dsr/*` | GET/POST | `privacy.dsr.manage` | |
| `/api/v1/admin/assist/cases/*`, `/assist/grants`, `/assist/break-glass` | GET/POST | Assistencial + grant | |
| `/api/v1/company/indicators` | GET | Empresa, tenant fixo | só snapshots publicados |
| `/api/v1/admin/audit/events` | GET | Admin (auditor) | sem conteúdo sensível |

## 6. Riscos

| Risco | Impacto | Prob. | Mitigação |
|---|---|---|---|
| Base legal/papéis não decididos | Alto | Alta | Gate "sem dados reais até RIPD aprovado"; finalidades configuráveis |
| Chaves no mesmo host que o banco (VM compartilhada) | Alto | Média | Grants, secrets tmpfs, hardening VM-01/02, plano KMS; RIPD registra |
| BOLA/IDOR entre tenants | Alto | Média | Filtro na consulta + RLS + testes negativos obrigatórios |
| Reidentificação por agregados | Alto | Média | §5.11 + testes de ataque |
| Abuso de acesso assistencial | Alto | Baixa | Grants temporários, alertas, revisão |
| Perda de KEK = perda do cofre | Alto | Baixa | Custódia dupla offline, teste de recuperação semestral |
| Bot vazar dados a LLM | Alto | Média | R-LLM-3 contratual; minimização na API |
| Fadiga de MFA/usabilidade admin | Médio | Média | Sessão 15 min + step-up só em ações críticas |

## 7. Plano de implementação

| Fase | Tarefa | Estimativa |
|---|---|---|
| F4.1 | Tabelas `iam.*`, Argon2id, TOTP, sessão, CSRF, bloqueio, step-up | 3 d |
| F4.2 | Policy Engine, `TenantScope`, RLS, DTOs por papel, testes BOLA | 3 d |
| F4.3 | Consentimento (eventos, view, gate, avisos versionados) | 2 d |
| F4.4 | Cofre (AEAD, HMAC, rotação, papel `integra_identity`) | 3 d |
| F4.5 | Auditoria com cadeia de hash + verificação | 1,5 d |
| F4.6 | DSR + retenção (sweeper, ledger) | 2,5 d |
| F7.x | Agregados protegidos, acesso assistencial | 4 d (em F7) |
| Gate | Revisão de segurança + aprovação RIPD antes de dados reais | externo |

## 8. Considerações de segurança (resumo de ameaças)

Detalhe em `docs/security/THREAT_MODEL.md`.

| Fronteira | Ameaças principais | Controles-chave |
|---|---|---|
| Bot ↔ API | credencial vazada, replay, enumeração de telefone, BOLA por `participant_ref` | client credentials, JWT 10 min, Idempotency-Key, respostas indistinguíveis, rate limit |
| Navegador ↔ API | phishing/credential stuffing, CSRF, XSS, sessão roubada | Argon2id + TOTP, cookie `__Host-` HttpOnly Strict, CSP, CSRF |
| API ↔ DB | SQLi, privilégio excessivo | ORM parametrizado, papéis mínimos, RLS |
| Host compartilhado | outro projeto comprometido lê volumes/secrets | redes isoladas, sem porta DB, hardening, KMS futuro |
| Backups | perda/roubo | cifrados com `age`, destino externo, chave separada |
| Admin | abuso de privilégio | menor privilégio, auditoria, sem leitura de respostas |
| LLM | vazamento de saúde ao provedor | R-LLM-1..5 |

Baseline: OWASP ASVS 5.0 nível 2; OWASP API Security Top 10 2023.

## 9. Estratégia de testes

Testes derivam dos critérios abaixo (TDD após aprovação). Dados **sempre sintéticos**. Negativos são **obrigatórios** e bloqueiam merge.

| Tipo | Cenários |
|---|---|
| Unit | Argon2id parâmetros/rehash; TOTP janela e anti-replay; política de senha; AEAD (AAD trocada → falha); HMAC normalização/versão; matriz de política; regras de supressão |
| Integração (PG real) | RLS com `integra_app` sem BYPASSRLS; grants (`integra_app` não lê `identity`; não faz UPDATE em `audit`); cadeia de hash detecta adulteração |
| API | fluxos de login/MFA/bloqueio/CSRF; consentimento; DSR; acesso assistencial |
| Segurança/negativos | ver tabela abaixo |

**Negativos obrigatórios:**

| ID | Categoria | Cenário | Esperado |
|---|---|---|---|
| NT-01 | BOLA | Usuário Empresa A pede indicador da Empresa B (UUID no path, query e body) | 404, evento `deny` auditado |
| NT-02 | BOLA | Bot usa `participant_ref` de participante de outra campanha/tenant inativo | 404 |
| NT-03 | IDOR | Admin com escopo Tenant A altera campanha do Tenant B | 404 |
| NT-04 | Propriedade | Body com `tenant_id`/`role` extra em criação de usuário/campanha | 422 (extra proibido) |
| NT-05 | Função | Empresa chama `/admin/*` ou `/integrations/*`; bot chama `/admin/*` | 403/401 |
| NT-06 | Consentimento | Escrita de resposta sem `health.data` | 403 `consent_required`, nada gravado |
| NT-07 | Consentimento | Registro para versão de aviso não vigente | 409/422 |
| NT-08 | Revogação | Após `REVOKED`, check-in/answer/leitura de panorama | 403 imediato (mesma transação) |
| NT-09 | Revogação | Lembretes/eventos após saída | nenhum evento `checkin.due` emitido |
| NT-10 | Agregados | Célula com n = k − 1 | suprimida |
| NT-11 | Agregados | Ataques A1–A7 com dados sintéticos | nenhum valor individual derivável |
| NT-12 | Agregados | Parâmetros de filtro arbitrários/cruzados | 400/ignorados |
| NT-13 | Agregados | Alteração de k abaixo de 5 | rejeitada |
| NT-14 | Assistencial | Leitura sem grant / grant expirado / caso de outro tenant | 404 + alerta |
| NT-15 | Assistencial | Quebra de vidro sem justificativa ou sem step-up | 400/401 |
| NT-16 | Assistencial | Listagem/busca livre de participantes | inexistente/403 |
| NT-17 | Admin | Admin sem grant tenta ler respostas de saúde | 403 |
| NT-18 | Enumeração | `resolve` com telefone inexistente × recusado × ativo de outro tenant | respostas e tempos indistinguíveis |
| NT-19 | Sessão | Cookie reutilizado após logout; sem token CSRF; Origin externo | 401/403 |
| NT-20 | Bloqueio | 10 falhas em 15 min | bloqueio temporário, resposta idêntica |
| NT-21 | Token | JWT expirado, `aud` errada, `kid` desconhecido, alg `none` | 401 |
| NT-22 | Logs | Varredura de logs de teste por padrões de telefone/CPF/respostas | 0 ocorrências |
| NT-23 | Auditoria | UPDATE/DELETE em `audit_event` com `integra_app` | erro de permissão |
| NT-24 | Menor | Autodeclaração < 18 | sem consentimento possível, sem coleta |

## 10. Monitoramento e observabilidade

| Métrica/alerta | Limiar [PROPOSTA] |
|---|---|
| Falhas de login por conta/IP | > 20/min por IP; bloqueios > 5/h |
| Negações 403/404 por política, por principal | > 10 em 5 min → possível BOLA |
| `consent_required` por client | pico > 3× média → bug do bot ou abuso |
| Leituras de identidade decifrada | fora do padrão (> 50/h por principal) |
| Quebra de vidro | todo evento → alerta imediato |
| Falha na verificação da cadeia de auditoria | qualquer → P1 |
| Idade do último backup / último teste de restore | > 26 h / > 35 dias |
| Expiração de segredo do bot | 14 dias antes |

Logs JSON com allowlist de campos; redaction testada (NT-22).

## 11. Rollback
Feature flags por capacidade (`ASSIST_ACCESS_ENABLED`, `DSR_SELF_SERVICE_ENABLED`, `AGG_SECTOR_BREAKDOWN_ENABLED`). Migrations expand/contract; nunca apagar eventos de consentimento/auditoria em rollback. Rotação de chave reversível enquanto versão antiga não for descartada. Gatilho de incidente: qualquer suspeita de exposição → `INCIDENT_RESPONSE.md`, não rollback silencioso.

## 12. Métricas de sucesso
100% das rotas com teste negativo de autorização; 0 achados críticos/altos abertos em revisão de segurança antes de dados reais; 100% dos DSR atendidos no prazo proposto; 0 PII em logs (varredura automatizada); restore e recuperação de KEK testados.

## 13. Glossário
**AEAD** (cifra autenticada); **DEK/KEK** (chave de dados / chave de envelope); **HMAC** (MAC com chave); **BOLA/IDOR** (acesso a objeto de outro titular/tenant); **k** (tamanho mínimo de célula); **supressão complementar**; **quebra de vidro** (acesso emergencial justificado e auditado); **DSR** (requisição de titular); **pseudonimização** × **anonimização** (§5.7); **step-up** (reautenticação).

## 14. Alternativas consideradas

| Tema | Alternativa | Por que não (MVP) |
|---|---|---|
| Admin auth | OIDC gerenciado | Dependência/custo externos; porta mantida (OQ-PROD-05) |
| MFA | WebAuthn | Melhor contra phishing; complexidade de enrolment — V2 |
| Sessão | JWT no navegador | Revogação difícil; risco de storage (ADR-0007) |
| CSRF | Somente SameSite | Defesa única; navegadores antigos |
| HMAC | Chave por tenant | Bot não sabe o tenant no `resolve`; exigiria N cálculos — reavaliar se tenants > 20 |
| Chaves | KMS/Vault já no MVP | Custo/operação na VM pequena; previsto |
| Respostas | Cifrar respostas por campo | Inviabiliza agregação/consulta; pseudonimização + cofre + volume cifrado (OQ-SEC-05) |
| Agregados | Privacidade diferencial | Interpretação difícil para gestor; reavaliar |
| Auditoria | Serviço externo WORM | Custo; hash-chain + âncora externa equivalente no MVP |

## 15. Dependências
OQ-LGPD-01/02/05/07 (jurídico); OQ-SCI-03/04 (científico); OQ-PRIV-01; OQ-INF-01/02 (hardening VM); destino de backup (OQ-SEC-05); contrato com o 2º dev incluindo R-LLM-3; `openapi.yaml` com novos endpoints/scopes.

## 16. Desempenho
Argon2id ~200–500 ms por login (baixa frequência); AEAD/HMAC < 1 ms por operação; overhead de política + RLS < 10 ms p95; gate de consentimento por view indexada `(participant_id, purpose)`.

## 17. Migração
Sem dados reais. Do modelo MySQL **não** se migram: `cpf_hash`, `telefone_e164` em claro, `consentimento` mutável, `aceite_lgpd` com IP/UA, perguntas Q01/Q03/Q05_DIAG/Q25 (minimização).

## 18. Questões em aberto
Existentes: OQ-LGPD-01..09, OQ-PRIV-01, OQ-SCI-03/04, OQ-PROD-04/05, OQ-GOV-01. **Novas (propostas para `OPEN_QUESTIONS.md`):**

| ID | Questão | Hipótese | Dono |
|---|---|---|---|
| OQ-LGPD-10 | Lista e granularidade das finalidades de consentimento (§5.5) | 6 finalidades; `research.secondary` e `assist.contact` opcionais | DPO/Jurídico |
| OQ-LGPD-11 | Agregados publicados com k/supressão são dados anonimizados? | Tratar como "protegidos" (não anonimizados) até avaliação | DPO |
| OQ-LGPD-12 | Base legal e vínculo do profissional assistencial (INTEGRA × empresa/SESMT) | Profissional vinculado à INTEGRA, nunca à empresa; contato só com `assist.contact` | Jurídico + Científico |
| OQ-LGPD-13 | Manter lista de supressão (HMAC do telefone) após recusa/eliminação? | Sim, mínima, para não reabordar | Jurídico |
| OQ-LGPD-14 | Canal do encarregado, prazos internos de DSR, verificação de identidade | Posse do número; prazos de DATA_SUBJECT_REQUESTS | DPO |
| OQ-LGPD-15 | Aceitar host compartilhado para dados reais no piloto; contratos com provedor de VM/backup; localização/transferência internacional | Aceitável só com hardening VM-01/02 concluído e RIPD | DPO + Gestão |
| OQ-LGPD-16 | Critérios e responsável pela comunicação de incidente à ANPD/titulares | Avaliação jurídica caso a caso | Jurídico/DPO |
| OQ-LGPD-17 | Coletar apelido/nome de tratamento do participante? | Opcional, informado pelo titular, no cofre | Produto + DPO |
| OQ-SEC-01 | MFA obrigatório para usuários Empresa? | Sim | Gestão |
| OQ-SEC-02 | Custodiantes da KEK/chave de restore e procedimento de recuperação | 2 custodiantes, envelopes `age` offline | Gestão + TI |
| OQ-SEC-03 | Restrição de rede do bot (allowlist IP/mTLS) | Allowlist se o 2º dev tiver IP fixo | TI + 2º dev |
| OQ-SEC-04 | Papéis de resposta a incidente (comandante, contato DPO, comunicação) | Ver INCIDENT_RESPONSE | Gestão |
| OQ-SEC-05 | Destino de backup (provedor, região), cifragem de disco da VM | Object storage externo cifrado; disco da VM a confirmar | TI |
| OQ-SEC-06 | Onde ancorar o hash-cabeça diário da auditoria | Mesmo destino externo do backup, credencial distinta | TI |

## 19. Roadmap
M1: este TDD + docs de privacidade/segurança aprovados → M2: F4 implementado com negativos verdes → M3: revisão de segurança + RIPD aprovado → M4: dados reais do piloto.

## 20. Aprovações

| Papel | Nome | Status | Data |
|---|---|---|---|
| Tech Lead | TBD | Pendente | — |
| DPO/Jurídico | TBD | Pendente | — |
| Responsável científico | TBD | Pendente | — |
| Gestão INTEGRA | TBD | Pendente | — |
| Dev WhatsApp (scopes, DSR, R-LLM) | TBD | Pendente | — |

**Checklist (skill):** Obrigatórias 7/7 ✔ · Críticas: Segurança ✔, Testes ✔, Monitoramento ✔, Rollback ✔ · Sugeridas 12–20 ✔ · Pendências: nomes (OQ-GOV-01), decisões "a validar".
