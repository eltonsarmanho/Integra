# TDD-003 — Identidade, Acesso, Consentimento e LGPD

| Campo | Valor |
|---|---|
| Tech Lead | TBD (OQ-GOV-01) |
| DPO/Encarregado | TBD (OQ-GOV-01) — decisões jurídicas marcadas "a validar" |
| Time | Dev plataforma (backend/frontend/infra); Dev WhatsApp (bot, externo) |
| Épico/Ticket | TBD |
| Status | IMPLEMENTING |
| Versão | 0.2.0 (histórico no §21) |
| Criado / Atualizado | 2026-12-07 / 2026-12-11 |
| Depende de | TDD-000, ADR-0004, ADR-0006, ADR-0007, ADR-0009, ADR-0010, ADR-0011, ADR-0012 |
| Documentos irmãos | `docs/privacy/{DATA_INVENTORY,ROPA,DPIA_RIPD,RETENTION_AND_DELETION,DATA_SUBJECT_REQUESTS}.md`, `docs/security/{THREAT_MODEL,INCIDENT_RESPONSE,ACCESS_CONTROL_MATRIX}.md` |
| Gerado com | skill `technical-design-doc-creator` (20 seções) |

> **Aviso.** Este documento descreve **medidas técnicas e organizacionais propostas**. Medidas técnicas não demonstram, sozinhas, conformidade com a LGPD. Base legal, papéis (controlador/operador), prazos de retenção, comunicação de incidentes e tratamento pós-revogação são decisões do controlador/DPO/jurídico e estão marcadas **"a validar"** com responsável.

## 1. Cabeçalho e metadados
Ver tabela acima. Convenção: **[PROPOSTA]** = valor sugerido pela engenharia, sem aprovação; **[A VALIDAR: dono]** = decisão alheia à engenharia.

## 2. Contexto

O INTEGRA Sono trata respostas autorrelatadas sobre sono, sonolência (Epworth), humor, fadiga, cognição, hábitos, contexto pessoal e sinais de alerta. São dados pessoais sensíveis referentes à saúde (LGPD art. 5º, II, e art. 11) de colaboradores de empresas contratantes. Pelo PRD 2.3, o Termo de Consentimento, o T0 e o T1 são formulários web abertos por link individual (ADR-0011), e o bot WhatsApp externo, que consome a Integration API v1 (TDD-000, ADR-0004), fica com as interações curtas: check-ins, conteúdo, experimentos e as palavras-chave MEUS DADOS, PAUSAR e SAIR.

A empresa contratante é a **controladora** e a Morpheus é a **operadora** (PRD 2.3 §6.1, etapa 2). O DPO é o indicado pela controladora no cadastro, e o canal de privacidade é o da operadora. Há relação de emprego entre titular e controladora, o que fragiliza a voluntariedade. Como controladora, a empresa teria em tese direito de acesso aos dados que trata. Por isso a garantia de que ela **nunca** verá dados individuais se apoia no Termo de Compromisso de Vedação de Acesso Individual (ADR-0012), no limiar fixo n ≥ 10 (ADR-0009), no RBAC e na auditoria imutável.

**Situação atual:** os rascunhos de origem guardam CPF com hash simples (SQL-C02, SQL2-02), telefone em claro (SQL2-03), consentimento mutável (SQL2-05) e rascunhos no navegador (PROT-D-01). Os ADRs 0004, 0006, 0007 e 0009 a 0012 definem a direção, e este TDD detalha o desenho.

**Domínio:** Identity & Access, Participants (cofre de identidade), Privacy & Consent, Organizations (Termo de Compromisso), Audit (eventos de acesso), Insights (proteção de agregados) e Safety (acesso assistencial desativado por feature flag, CONF-27).

**Stakeholders:** titulares (colaboradores), empresa contratante (controladora) e o seu DPO, administrador INTEGRA, responsável científico, Dev WhatsApp, operadora (jurídico e privacidade), operação e infraestrutura. O profissional assistencial é pendente (CONF-27).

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
| Step-up | Reautenticação TOTP se última verificação > 5 min para: quebra de vidro, exportação, gestão de usuários/clients, operações de chave, ativação de campanha, suspensão ou rescisão do Termo de Compromisso | Auditado |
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

**Termo de Consentimento web (PRD 2.3 §6.1).** O Termo é apresentado em 8 etapas (voluntariedade, agentes de tratamento, dados coletados, finalidades e bases legais, perfis de acesso e pseudonimização, canal, IA e segurança, natureza e limites, direitos, retenção e aceite). Cada versão é publicada em `privacy.notice_version` com as etapas, os textos, o hash SHA-256 e a vigência, e fica imutável depois de usada. A versão a publicar e o quarto aceite do protótipo estão em CONF-22.

**Finalidades e aceites** (três aceites obrigatórios, que encerram OQ-LGPD-10). As bases legais são as do PRD 2.3, com validação jurídica recomendada (OQ-LGPD-02):

| Código | Aceite | Cobre | Base legal (PRD 2.3, etapa 4) |
|---|---|---|---|
| `terms` | Concordância com o Termo | Avaliação T0 e T1, check-ins, quizzes, experimentos e devolutivas | Consentimento específico e destacado (art. 11, I) |
| `voluntariness` | Ciência de que a participação é voluntária e sem penalidade | Condição do aceite | — |
| `whatsapp_contact` | Autorização de contato pelo WhatsApp | Template de opt-in depois do T0 e interações curtas (CONF-36) | Consentimento |

Os tratamentos que não dependem de aceite têm base própria: indicadores agregados e anonimizados para o PGR (NR-1) pelo art. 12 e pelo art. 11, II, a (a classificação como anônimo depende de OQ-LGPD-11), e auditoria, logs e segurança pelo art. 11, II, a e d. As antigas finalidades `research.secondary` e `assist.contact` saem do MVP: o uso científico secundário exige finalidade nova, e o acesso assistencial depende de CONF-27.

**Registro.** `privacy.consent_step_view` guarda cada etapa visualizada (`consent_step_viewed`). `privacy.consent_event` (imutável) guarda `id`, `participant_id`, `tenant_id`, `purpose`, `action` (GRANTED, DENIED ou REVOKED), `notice_version_id`, `channel` (`web` na concessão, `web` ou `whatsapp_bot` na revogação), `origin_client_id`, `occurred_at` (UTC), `evidence_ref` (sem conteúdo) e `recorded_by`. **Sem IP nem user-agent** (OQ-LGPD-06). O estado atual é o último evento por finalidade (view).

**Comprovante.** `POST /participant/consent` recebe o CPF e os três aceites, grava o CPF no cofre (§5.6.1), cria os eventos GRANTED e emite no servidor o comprovante `privacy.consent_receipt`, com hash do conteúdo, versão, data e hora e CPF mascarado (`***.999.999-**`). O titular o consulta em `GET /participant/consent/receipt`.

**Regras do gate:**
1. `require_consent(purpose)` em todo caso de uso que grava **ou lê** dados do titular, exceto registrar consentimento, exercer direitos e `resolve`. Consentimento ausente ou revogado resulta em 403 `consent_required` (Problem Details), sem dados. O T0 só abre com consentimento válido (PROT-V2-04).
2. O texto é servido pela API (`GET /participant/consent/notice`). Só se aceita a versão vigente. O bot não registra consentimento desde a versão 0.2.0.
3. Cada aceite é uma ação afirmativa explícita. Silêncio, uso do WhatsApp ou vínculo empregatício **não** são consentimento. O aceite contratual da empresa nunca substitui o do titular.
4. Mudança material do Termo gera nova versão e exige reconsentimento antes de novas coletas.
5. Revogação (SAIR no WhatsApp ou `POST /participant/consent/withdraw`): efeito **imediato** (o gate nega na mesma transação), evento `participant.consent_revoked` na outbox, cancelamento de lembretes e exclusão dos agregados **futuros**. O gestor não é notificado. O destino dos dados já coletados segue OQ-LGPD-07 (RETENTION_AND_DELETION §4).
6. PAUSAR suspende os envios sem revogar o consentimento.
7. Recusa (`DENIED`) grava evento mínimo para não reabordar (lista de supressão por HMAC, OQ-LGPD-13).

### 5.6 Cofre de identidade (ADR-0006)

#### 5.6.1 Dados no cofre (`identity` schema)
| Campo | Armazenamento | Necessidade |
|---|---|---|
| CPF | AES-256-GCM (AEAD) + `cpf_lookup_hmac` com `hmac_key_version`, unicidade por tenant | Identificar o titular no aceite do Termo, deduplicar na campanha e confirmar a retomada (PRD 2.1, ADR-0006). Exibido só mascarado (`***.999.999-**`). Nunca enviado ao bot nem gravado em log. Retenção em OQ-LGPD-19 |
| Telefone E.164 | AES-256-GCM (AEAD) + `phone_lookup_hmac` | Contato e resolução pelo bot. Coletado no módulo 0 do T0 (CONF-23). Exibido só mascarado (`**99-**99`) |
| Nome e apelido | **não coletados** | PRD 2.1 (OQ-LGPD-17 resolvida) |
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
| CPF | PRD 2.1 e 2.3 (Termo, etapa 8) | **Coletar uma única vez**, no Termo, como identificador do aceite. O T0 exibe o CPF mascarado sem pedi-lo de novo (CONF-23) | Decidido pelo PRD. Retenção em OQ-LGPD-19 |
| Nome | PRD 2.1 | **Não coletar** | Decidido pelo PRD |
| Telefone, faixa etária, turno, janela preferida | T0, módulo 0 | Coletar no T0 (fonte única proposta em CONF-23). Setor vem do convite (CONF-28) | Produto |
| Medicações e texto livre "Outros (informar)" de Q22 | T0 v9 | **Manter** conforme o PRD 2.3, com limite de tamanho. O texto livre não vai ao LLM, não entra em agregados e tem retenção curta | [A VALIDAR: Científico + DPO, CONF-31] |
| Gênero (Q01) | T0 v9 | Item **desabilitado** no catálogo até constar do Termo ou sair do instrumento | [A VALIDAR: Produto + Jurídico, CONF-24, OQ-LGPD-20] |
| Faixa "Menos de 18 anos" (Q02) | T0 v9 | A escolha encerra o formulário com agradecimento e não grava respostas | [A VALIDAR: Jurídico, CONF-26] |
| Apetite, vontade de doces, atividade física | PRD v1 | **Fora do MVP** | Decidido pelo PRD 2.3 (D7) |
| IP e user-agent em aceites | SQL `aceite_lgpd`, PROT-C-05 | Não guardar para titulares. No aceite contratual, IP só no log de segurança (90 dias) | [A VALIDAR: Jurídico, OQ-LGPD-06] |
| Conteúdo de mensagens | Bot | A plataforma **não** recebe texto livre de conversa, só respostas estruturadas, comandos (`keyword_command`) e IDs de mensagem | — |
| Rascunhos | Protótipos (PROT-D-01) | Somente no servidor, com `expires_at` (T0: 3 dias). Nada em `localStorage` ou `sessionStorage` | — |

### 5.9 Fluxos de direitos do titular
Detalhe em `docs/privacy/DATA_SUBJECT_REQUESTS.md`. A controladora responde pelos direitos, e a operadora os atende operacionalmente conforme instrução contratual.
- **Palavras-chave no WhatsApp (PRD 2.3, D6):** MEUS DADOS vira `POST …/participants/{participant_ref}/data-requests` com tipo `ACCESS` (scope `wa.dsr.write`), PAUSAR vira `pause` e SAIR vira `withdraw`. Cada comando é registrado como interação `keyword_command` (evento `keyword_command_received`). A verificação é a posse do número, sem documento extra.
- **Web do participante:** revogação em `POST /participant/consent/withdraw`, comprovante em `GET /participant/consent/receipt` e **histórico de acessos** em `GET /api/v1/participant/access-history`, que atende a cláusula 6 do Termo de Compromisso. A rota lê `audit.access_event` e a trilha de auditoria filtradas pelo participante da sessão e devolve data, perfil (não o nome da pessoa), finalidade e resultado, sem conteúdo. A sessão vem do link e, na retomada, exige o CPF.
- **Canal de privacidade da operadora** (contato@morpheus.com.br) e **DPO da controladora:** o admin com a função DPO registra o pedido sem ver respostas. A verificação usa código pelo WhatsApp do número cadastrado ou confirmação do CPF contra o HMAC.
- Cada pedido vira `privacy.dsr_request` com estado e prazo. A empresa nunca é informada de pedidos, pausas ou saídas individuais [PROPOSTA, a validar pelo jurídico].

### 5.10 Retenção e eliminação
Detalhe em `docs/privacy/RETENTION_AND_DELETION.md`. Mecanismo: job diário `retention_sweeper` dirigido por tabela `privacy.retention_policy` (categoria → prazo → ação: ELIMINAR/ANONIMIZAR/BLOQUEAR), com dry-run, contagem auditada e sem `ON DELETE CASCADE` em evidências (SQL-A07). Eliminação de identidade = apagar linhas do cofre (crypto-shredding da DEK) — dados pseudonimizados remanescentes deixam de ser vinculáveis ao telefone. Backups expiram por rotação; restore reaplica a lista de eliminações (`privacy.erasure_ledger`, contendo só `participant_id` e data).

### 5.11 Proteção de agregados (ADR-0009)

**Regras.** O limiar é **fixo em n ≥ 10** (PRD 2.3 US7.1, que encerra OQ-PRIV-01). Nenhum papel pode alterá-lo, e nos exemplos abaixo k vale sempre 10. Demais regras [PROPOSTA]:
- Somente indicadores pré-computados por job e publicados por período fixo (semana ISO ou ciclo) como **snapshot imutável**.
- O setor é a única dimensão organizacional de recorte (PRD 2.3 §8). Recortes por turno ou faixa etária só no nível da empresa, nunca cruzados com setor.
- Supressão primária (célula com n < 10) e complementar.
- Uma tentativa de recorte que resultaria em grupo menor que 10 é **bloqueada** com 422 `aggregate_scope_blocked` e registrada em `audit.access_event`, e não apenas exibida vazia (US7.1, critério 6).
- Contagens de alcance e adesão arredondadas para múltiplo de 5 e apenas no nível da empresa.
- Comparação T0–T1 só para coorte pareada com n ≥ 10 nos dois tempos, com tratamento de perdas documentado.
- Distribuições categóricas suprimidas se uma categoria concentrar n − 1 respondentes ou mais (dominância) [regra a validar].
- Nenhum filtro livre, exportação de microdados, endpoint de contagem por parâmetro, ranking de saúde, produtividade ou sono, nem uso para avaliação de desempenho (art. 6º, IX).

**Gate do Termo de Compromisso (ADR-0012).** O painel da empresa só responde com compromisso vigente para a campanha. Sem ele, toda rota de `/api/v1/company/*` devolve 403 `commitment_required` e grava `panel_access_blocked`. A verificação ocorre a cada requisição, de modo que a suspensão tem efeito imediato. A campanha também não é ativada nem gera convites sem compromisso vigente. Pedidos de acesso individual da empresa, por qualquer canal, são recusados e registrados como `individual_access_attempted`. A suspensão ou rescisão por descumprimento gera `individual_access_sanctioned` e segue o PB-07 do INCIDENT_RESPONSE.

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

### 5.12 Acesso assistencial (desativado por feature flag)

O PRD 2.3 define quatro perfis no Termo e deixa o profissional assistencial como decisão pendente (CONF-27). No MVP, a feature flag `assist_access_enabled` fica **desligada**: as rotas `/admin/assist/*` respondem 404, o papel ASSIST não pode ser atribuído e nenhum registro profissional é coletado. O encaminhamento apenas orienta o participante (US8.1): mensagens aprovadas, convite à avaliação profissional e, diante de menção a autolesão ou ideação suicida, protocolo imediato de acolhimento com CVV (188), SAMU (192) e orientação de contato com a equipe de saúde. O sistema nunca se apresenta como serviço de emergência, e o encaminhamento registra orientação, motivo e estado, sem presumir atendimento.

O desenho abaixo fica documentado para o caso de o perfil ser aprovado. A ativação exige nova versão do Termo com finalidade própria e decisão de OQ-LGPD-12.

| Elemento | Desenho [PROPOSTA, inativo] |
|---|---|
| Quem | Usuário com papel ASSIST, MFA, registro profissional como metadado e escopo por tenant |
| Quando | Apenas em **casos** (`safety.case`) originados por regra aprovada (OQ-SCI-04, OQ-SCI-09) que exige acompanhamento, com finalidade de contato aceita |
| Concessão | `access_grant {user, case_id, purpose_code, justificativa sem dado clínico, expires_at}`, com duração padrão de 24 h e máximo de 72 h. A renovação exige nova justificativa |
| Quebra de vidro | Acesso sem caso aberto: step-up MFA, justificativa obrigatória, duração de 1 h, alerta imediato ao DPO e ao responsável científico, revisão em até 72 h |
| O que vê | `participant_ref`, regra acionada, orientação enviada, estado do encaminhamento e respostas **dos itens que dispararam** a regra. Telefone só com finalidade de contato aceita, com decifragem auditada. CPF nunca |
| Proibições | Sem listagem ou busca livre, sem exportação, sem compartilhamento com a empresa |
| Encerramento | Expiração automática ou revogação manual. Acesso depois da expiração resulta em 404 |
| Auditoria | Cada leitura gera evento (quem, caso, campos, grant), com relatório semanal ao DPO |

### 5.13 Auditoria append-only

- Tabela `audit.audit_event` (particionada por mês): `event_id`, `occurred_at`, `actor_type` (user/service/job), `actor_id`, `actor_role`, `tenant_id`, `action`, `resource_type`, `resource_id` (UUID; nunca telefone/CPF), `outcome` (allow/deny/error), `reason_code`, `grant_id`, `correlation_id`, `prev_hash`, `row_hash`.
- **Nunca** conteúdo: respostas, texto de justificativa clínica, telefone, segredos. Justificativas ficam em `safety.access_grant` (acesso restrito) e o evento referencia o `grant_id`.
- Imutabilidade: `integra_app` só tem `INSERT`; trigger bloqueia `UPDATE/DELETE/TRUNCATE`; **cadeia de hash** `row_hash = HMAC-SHA-256(K_audit, prev_hash ‖ conteúdo canônico)`; job diário exporta o hash-cabeça para destino externo (junto ao backup, OQ-SEC-06) e verifica a cadeia.
- Eventos obrigatórios: login/falha/MFA/bloqueio; criação/alteração de usuários, papéis, clients, chaves; consentimento; DSR; leituras de identidade decifrada; acessos assistenciais e quebra de vidro; publicação de agregados; eventos do Termo de Compromisso e de acesso (`commitment_signed`, `commitment_declined`, `panel_access_blocked`, `aggregate_scope_blocked`, `individual_access_attempted`, `individual_access_sanctioned`); exportações; negações 403/404 por política (para detecção de BOLA).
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
| `/api/v1/auth/login`, `/auth/mfa/verify`, `/auth/logout`, `/auth/step-up` | POST | Público ou sessão | Rate limit, antienumeração |
| `/api/v1/oauth/token` | POST | Client credentials | Só `grant_type=client_credentials` |
| `/api/v1/participant/sessions` | POST | Token do convite ou do link (e CPF na retomada) | Cookie `__Host-integra_part`. 401 `invalid_link`, 410 `link_expired`, 429. Resposta que não revela se o CPF existe |
| `/api/v1/participant/consent/notice` | GET | Sessão do participante | 8 etapas, versão e hash |
| `/api/v1/participant/consent/steps/{step}/viewed` | POST | Sessão | `consent_step_viewed` |
| `/api/v1/participant/consent` | POST | Sessão, CSRF, Idempotency-Key | CPF e três aceites. 409 `already_consented`, 422 `invalid_cpf`, 422 `acceptance_required` |
| `/api/v1/participant/consent/receipt` | GET | Sessão | CPF mascarado, versão, data e hora, hash |
| `/api/v1/participant/consent/withdraw` | POST | Sessão, CSRF | Revogação imediata |
| `/api/v1/participant/access-history` | GET | Sessão (CPF confirmado) | Histórico de acessos aos dados do titular (cláusula 6), sem conteúdo |
| `/api/v1/participant/assessments/*` | GET/PUT/POST | Sessão e gate de consentimento | 403 `consent_required`, 410 `draft_expired` |
| `/api/v1/onboarding/company/*` | GET/PUT/POST | Sessão do link de cadastro | Rascunho, Termo de Compromisso, `submit` com três aceites e assinatura |
| `/api/v1/integrations/whatsapp/participants/{participant_ref}/consents/status` | GET | `wa.*` | Estado, sem gravação de consentimento pelo bot |
| `/api/v1/integrations/whatsapp/participants/{participant_ref}/pause`, `/resume`, `/withdraw` | POST | `wa.*` | PAUSAR e SAIR |
| `/api/v1/integrations/whatsapp/participants/{participant_ref}/data-requests` | POST | `wa.dsr.write` | MEUS DADOS (tipo `ACCESS`) e demais pedidos |
| `/api/v1/integrations/whatsapp/participants/{participant_ref}/form-links` | POST | `wa.forms.links` | Link de uso único (T1 ou retomada), 24 h |
| `/api/v1/admin/users`, `/admin/service-clients` | CRUD | Admin + step-up | — |
| `/api/v1/admin/dsr/*` | GET/POST | `privacy.dsr.manage` | — |
| `/api/v1/admin/assist/*` | — | — | Desativadas por feature flag (404) |
| `/api/v1/company/*` (inclui `/company/indicators`) | GET | Empresa, tenant fixo, compromisso vigente | 403 `commitment_required`, 422 `aggregate_scope_blocked`. Só snapshots publicados |
| `/api/v1/admin/audit/events` | GET | Admin (auditor) | Sem conteúdo sensível |

Saíram na versão 0.2.0: `POST …/consents`, `GET …/notices/current` (o texto passa a ser servido na superfície do participante), as rotas de assessments da Integration API e o scope `wa.assessments.write` (V2_DELTA_REVIEW §7.4).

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
A fonte das questões é `docs/decisions/OPEN_QUESTIONS.md`. **Encerradas pelo PRD 2.3** (validação jurídica recomendada): OQ-LGPD-01 (papéis), OQ-LGPD-02 (base legal do art. 11), OQ-LGPD-03 (CPF coletado no Termo), OQ-LGPD-10 (três aceites), OQ-LGPD-17 (nome não coletado) e OQ-PRIV-01 (n ≥ 10 fixo). **Parcial:** OQ-LGPD-16 (a controladora comunica em até 3 dias úteis, e falta o prazo interno de aviso da operadora). **Novas da revisão V2:** OQ-LGPD-18 (assinatura eletrônica simples do Termo de Compromisso), OQ-LGPD-19 (retenção do CPF e do telefone), OQ-LGPD-20 (gênero e menores), OQ-INF-07 (AES-256 em repouso na VM compartilhada). Conflitos relacionados: CONF-22 (versão e quarto aceite), CONF-23 (fonte única de CPF e telefone), CONF-24, CONF-26, CONF-27 (perfil assistencial) e CONF-31 (medicações e texto livre).

Questões abertas mantidas:

| ID | Questão | Hipótese | Dono |
|---|---|---|---|
| OQ-LGPD-11 | Agregados publicados com n ≥ 10 e supressão são dados anonimizados (art. 12)? | Tratar como "protegidos" (não anonimizados) até avaliação | DPO |
| OQ-LGPD-12 | Base legal do encaminhamento e vínculo de um eventual profissional assistencial | Perfil desativado até CONF-27. Se ativado, profissional vinculado à operadora, nunca à empresa | Jurídico + Científico |
| OQ-LGPD-13 | Manter lista de supressão (HMAC) depois de recusa ou eliminação? | Sim, mínima, para não reabordar | Jurídico |
| OQ-LGPD-14 | Prazos internos de atendimento de pedidos e divisão de tarefas entre controladora e operadora | Prazos de DATA_SUBJECT_REQUESTS. Operadora atende sem revelar o solicitante à empresa | DPO |
| OQ-LGPD-15 | Aceitar host compartilhado para dados reais no piloto, contratos com provedores de VM e backup, localização e transferência internacional | Aceitável só com hardening VM-01 e VM-02 concluído e RIPD aprovado | DPO + Gestão |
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

## 21. Histórico de mudanças

| Versão | Data | Status | Mudança |
|---|---|---|---|
| 0.1.0 | 2026-12-07 | IN_REVIEW | Versão inicial, baseada no PRD v1 e nos rascunhos da V1 |
| 0.2.0 | 2026-12-11 | IN_REVIEW | Alinhamento ao PRD 2.3 (V2_DELTA_REVIEW, decisões D1 a D15). Resumo abaixo |

**Mudanças da versão 0.2.0.** O corpo deste TDD (§2, §5.5, §5.6.1, §5.8, §5.9, §5.11, §5.12, §5.15 e §18) e os documentos irmãos de privacidade e segurança foram atualizados juntos.
1. **Papéis (D2).** A empresa contratante é controladora e a Morpheus é operadora. O DPO é o indicado pela controladora no cadastro, e o canal de privacidade é o da operadora. Encerra OQ-LGPD-01 e CONF-16, com validação jurídica recomendada.
2. **Identidade (D5, ADR-0006).** O CPF é coletado na etapa 8 do Termo como identificador do aceite, guardado no cofre com AES-256-GCM e HMAC versionado com unicidade por tenant, e exibido só mascarado. O nome não é coletado. O telefone vem do módulo 0 do T0 (CONF-23). A retenção do CPF está em OQ-LGPD-19.
3. **Consentimento (D1, D8, ADR-0010, ADR-0011).** O Termo passa a ser um formulário web em 8 etapas, com três aceites por finalidade (`terms`, `voluntariness`, `whatsapp_contact`), etapas visualizadas e comprovante emitido pelo servidor. O quarto aceite do protótipo está em CONF-22. Bases legais por finalidade: art. 11, I, para avaliação, check-ins, quizzes, experimentos e devolutivas, art. 12 e art. 11, II, a, para os agregados do PGR (NR-1), e art. 11, II, a e d, para auditoria e segurança. O bot deixa de gravar consentimento e respostas do Scan.
4. **Acesso por link (ADR-0011).** Novas superfícies `/api/v1/participant/*` e `/api/v1/onboarding/company/*`, com token de 256 bits guardado só em hash, sessão restrita à finalidade e confirmação do CPF na retomada. Ameaças tratadas no THREAT_MODEL (TB2-L): link encaminhado, enumeração de CPF e token em log.
5. **Termo de Compromisso (D3, ADR-0012).** Assinatura versionada e append-only, com estados vigente, suspenso e rescindido. Sem compromisso vigente, a campanha não é ativada e o painel responde 403 `commitment_required`. Eventos novos: `panel_access_blocked`, `aggregate_scope_blocked`, `individual_access_attempted` e `individual_access_sanctioned`. Novo playbook PB-07 no INCIDENT_RESPONSE.
6. **Agregados (D4, ADR-0009).** Limiar fixo em n ≥ 10, sem configuração. Recorte menor é bloqueado e auditado. A condição C3 da matriz deixou de permitir alteração de k.
7. **Perfis (D9, CONF-09, CONF-27, CONF-35).** Os 4 perfis do PRD foram mapeados para COL, EMPRESA, ADMIN e CIENT (com a função DPO/auditor), mais SVC_WA e OPS. O perfil ASSIST fica desativado por feature flag até a decisão.
8. **Direitos do titular (D6).** Palavras-chave MEUS DADOS, PAUSAR e SAIR. Revogação imediata, sem notificação ao gestor. Histórico de acessos a pedido do titular (cláusula 6 do compromisso).
9. **Minimização (D7, CONF-24, CONF-26, CONF-31).** Medicações e texto livre de Q22 mantidos, com limite de tamanho, fora do LLM e dos agregados. Gênero desabilitado até decisão. Faixa "Menos de 18 anos" encerra o formulário sem gravar respostas (proposta). Apetite, doces e atividade física fora do MVP.
10. **Retenção.** Ciclo de 30 dias extensível até 12 semanas (CONF-25), exclusão ou anonimização conforme o RIPD e manutenção apenas de séries agregadas para o PGR.
11. **Incidentes (D11).** Comunicação à ANPD pela controladora, com apoio da operadora, em até 3 dias úteis (Resolução CD/ANPD nº 15/2024). Prazo interno de aviso da operadora em proposta (OQ-LGPD-16).
12. **Criptografia (D12).** TLS 1.3 em trânsito e AES-256 em repouso, no volume e nos backups, além da cifragem de campo do cofre (OQ-INF-07).
13. **Segurança do participante (US8.1).** Protocolo de autolesão com CVV 188 e SAMU 192. O sistema nunca se apresenta como serviço de emergência. Proibição de uso discriminatório (art. 6º, IX).
14. **RIPD.** R-17 caiu de Alto para Médio (inerente) e para Baixo (residual). R-14 subiu de 8 para 12 no risco inerente, sem mudar de nível. Novos riscos R-19 a R-24.