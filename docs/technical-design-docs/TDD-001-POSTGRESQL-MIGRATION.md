# TDD-001 — Migração do modelo MySQL para PostgreSQL 18 (INTEGRA Sono MVP)

## 1. Cabeçalho e metadados

| Campo | Valor |
|---|---|
| Autor | Agente de engenharia |
| Tech Lead | TBD (OQ-GOV-01) |
| Revisores | TBD (Tech Lead, DPO/Jurídico, Responsável científico) |
| Time | Dev plataforma (backend/infra); Dev WhatsApp (consumidor indireto, via Integration API) |
| Épico/Ticket | TBD |
| Status | IMPLEMENTING |
| Versão | 0.2.0 |
| Criado / Atualizado | 2026-12-07 / 2026-12-11 |
| Tamanho | Grande (> 1 mês, fase F3 do TDD-000 + suporte a F4–F8) |
| Documentos companheiros | `docs/database/POSTGRESQL_DESIGN.md` (schema lógico), `docs/database/MYSQL_TO_POSTGRESQL_MAPPING.md` (mapeamento), `docs/database/DATA_DICTIONARY.md` (dicionário) |
| Gerado com | skill `technical-design-doc-creator` (modo não interativo, lacunas em §18) |

### 1.1 Histórico de versões

| Versão | Data | Status | Mudança |
|---|---|---|---|
| 0.1.0 | 2026-12-07 | IN_REVIEW | Redesenho do rascunho MySQL: 75 tabelas, 2 views, 14 revisões Alembic |
| 0.2.0 | 2026-12-11 | IN_REVIEW | PRD 2.3 e rascunho PostgreSQL V2 (`docs/audit/V2_DELTA_REVIEW.md`): cadastro da empresa por convite com rascunho no servidor, Termo de Compromisso com estados e gate de ativação, convites por setor, links de formulário e sessões web, Termo de Consentimento em 8 etapas com comprovante, CPF e telefone no cofre, sessão de preenchimento com expiração de 3 dias, regra de pontuação, evento de acesso, limiar fixo n ≥ 10, catálogo T0 v9. Passa a 87 tabelas, 3 views e 17 revisões. Corrige SQL2-01 a SQL2-21 |

## 2. Contexto

O rascunho `Doc/Rascunho/codigo-gerado (mysql8).sql` (849 linhas, 25 tabelas, 8 triggers, 2 procedures, seed T0 de 38 perguntas) é o único modelo de dados existente. A auditoria `docs/audit/SQL_DER_REVIEW.md` concluiu que ele é um bom ponto de partida estrutural (UUID, FKs compostas de tenant, catálogo com vigência), mas tem 4 achados críticos (SQL-C01..C04) e 12 altos que impedem uso com dados reais.

O TDD-000 e os ADRs fixaram: PostgreSQL 18 em container próprio sem porta pública (ADR-0003), monólito modular com schemas por módulo (ADR-0001), cofre de identidade com AES-256-GCM + HMAC (ADR-0006), outbox transacional (ADR-0005), consentimento append-only (ADR-0010), agregados pré-computados com supressão (ADR-0009). Não há dados em produção: a "migração" é **redesenho** do modelo, não transferência de linhas.

Na versão 0.2.0, chegaram o PRD 2.3 e um novo rascunho de banco em PostgreSQL (`Doc/Rascunho/V2/codigo-gerado_postgree.sql`, 31 tabelas). A revisão `docs/audit/V2_DELTA_REVIEW.md` registrou 21 achados (SQL2-01 a SQL2-21, seis críticos). O script V2 não executa, porque usa 34 enums não definidos, e não tem schemas, RLS nem papéis. Por decisão do responsável, ele continua sendo rascunho: este TDD ajusta o modelo-alvo, e o arquivo em `Doc/` não é editado.

**Domínio:** dados pessoais sensíveis de saúde (LGPD art. 5º II, 11), multi-tenant (empresa contratante = tenant).
**Stakeholders:** Dev plataforma (implementa), DPO/Jurídico (retenção, base legal), Responsável científico (catálogos, Epworth, regras de safety), Dev WhatsApp (consome `participant_ref`, eventos), Operação (backup/restore).

## 3. Problema e motivação

| ID | Problema | Impacto |
|---|---|---|
| P1 | Identificadores (CPF, telefone) e consentimento modelados como perguntas do questionário (SQL-C01, C03) | Dado de saúde ao lado de identificador em claro; coleta antes do consentimento |
| P2 | Pseudonimização ineficaz (SHA-256 de CPF, telefone em claro, unicidade global — SQL-C02, A01, A02) | CPF recuperável por dicionário; enumeração entre tenants |
| P3 | Isolamento de tenant incompleto (SQL-A03, A04, A05) e sem defesa em profundidade | Vazamento cruzado entre empresas por erro de código |
| P4 | `ON DELETE CASCADE` em evidências (SQL-A07); consentimento atualizável (SQL-A06) | Perda de prova de consentimento e trilhas |
| P5 | Respostas sem semântica de ausência (SQL-M01), catálogo sem garantia de versão (SQL-M02, M05, CONF-14) | Dados longitudinais não interpretáveis; T0×T1 incomparáveis |
| P6 | Faltam entidades do PRD (SQL-A09, A10): preferências, experimentos, conteúdo aprovado, safety, IA, outbox, idempotência, auditoria, IAM | Requisitos essenciais sem suporte |
| P7 | Lógica crítica em triggers MySQL (Epworth parcial — SQL-C04; soma de setores com corrida — SQL-M08) | Escores incorretos, regras não testáveis |

**Por que agora:** F3 (Dados) é pré-requisito de F4–F8; o contrato do bot depende de `participant_ref`, idempotência e outbox.
**Se não resolver:** nenhum uso com dados reais é defensável (RIPD), e cada módulo reinventaria persistência.

## 4. Escopo

### Dentro
- Schema PostgreSQL 18 com 14 schemas de módulo + schema utilitário `app` (somente funções).
- Papéis de banco, grants, RLS como defesa em profundidade.
- Transformação das 25 tabelas do rascunho MySQL e das 31 do rascunho PostgreSQL V2, mais as novas entidades exigidas pelo PRD 2.3 (lista completa em `POSTGRESQL_DESIGN.md`, mapeamento V2 em `MYSQL_TO_POSTGRESQL_MAPPING.md` §6).
- Estratégias: UUID, tempo/timezone, enums, catálogo versionado imutável, `answer_state`, FKs compostas, imutabilidade de evidências.
- Plano de migrations Alembic, seeds idempotentes, verificação pós-migration, testes de migration, backup/restore, Compose de desenvolvimento, scripts de bootstrap (descritos, não escritos).

### Fora
- Código (models SQLAlchemy, migrations, scripts) — só após `APPROVED`.
- Conteúdo dos catálogos (Scan, Epworth, check-ins, regras de safety, conteúdos): depende de aprovação científica (OQ-SCI-01..06).
- Prazos de retenção (OQ-LGPD-04): aqui apenas **categorias**.
- Transferência de dados do MySQL (não há dados).
- Tabelas do V2 sem previsão no PRD 2.3 (`video_mia`, `silencio`, `feedback_qualitativo`, `feedback_snapshot`), até decisão em CONF-32 e OQ-PROD-10.
- Réplicas, particionamento, banco gerenciado (OQ-INF-05).

### Futuro
Particionamento de `audit.audit_event`/`audit.analytics_event` por mês; KMS/Vault para KEK; réplica de leitura para agregados; `pg_stat_statements` em produção.

## 5. Solução técnica

### 5.1 Visão geral

```mermaid
flowchart LR
  API[integra-api\nFastAPI] -- integra_app\nSET LOCAL app.tenant_id --> DB[(integra-db\nPostgreSQL 18)]
  API -- integra_identity\npool dedicado --> DB
  API -- integra_safety\npool dedicado --> DB
  JOBS[integra-jobs] -- integra_app / integra_readonly_agg --> DB
  MIG[Alembic] -- integra_owner --> DB
  BK[backup job] -- integra_backup\npg_dump -Fc + age --> EXT[(Destino externo)]
```

### 5.2 Schemas

| Schema | Módulo (TDD-000 §4.3) | Conteúdo | Isolamento |
|---|---|---|---|
| `app` | utilitário | funções `current_tenant()`, `actor_scope()`, `touch_updated_at()`, `forbid_mutation()`, `k_min()`, collation `ci_ai`, domínios | sem tabelas |
| `iam` | Identity & Access | usuários admin, MFA, papéis, atribuições, sessões, clients de serviço | plataforma (sem RLS), grants restritos |
| `org` | Organizations | empresa (raiz do tenant), setores, contatos (responsável e DPO), logo, contexto do piloto, aceites contratuais, Termo de Compromisso e seus eventos, convite, sessão e rascunho do cadastro | RLS (cadastro antes do tenant: plataforma, sem RLS) |
| `campaign` | Campaigns | campanhas com estado de conformidade, instrumentos por timepoint, matrículas, convites por setor, links de formulário e sessões web do colaborador | RLS |
| `participant` | Participants | participante pseudônimo, preferências, janelas, lembretes, histórico de estado | RLS |
| `identity` | Participants/Identity (cofre) | identificadores cifrados, HMAC de busca | RLS + **somente** `integra_identity` |
| `privacy` | Privacy & Consent | finalidades, Termo de Consentimento versionado em etapas, etapas vistas, `consent_event`, comprovante, DSR | RLS (eventos), catálogo global |
| `assessment` | Assessments | catálogo versionado com licença e regra de pontuação, Scan por timepoint, sessões de preenchimento, respostas, escores | RLS (runtime), catálogo global |
| `checkin` | Check-ins | catálogo versionado, check-ins, respostas | RLS (runtime), catálogo global |
| `content` | Content | temas, conteúdos versionados com evidência, regras de personalização, entregas | RLS (entregas), catálogo global |
| `experiment` | Experiments | modelos, experimentos de 7 dias, registros diários | RLS |
| `safety` | Safety & Referrals | regras aprovadas, eventos, encaminhamentos, concessões de acesso | RLS + **somente** `integra_safety` |
| `insights` | Insights | definições de indicadores, execuções, indicadores agregados, view para empresa | RLS, com view para `integra_readonly_agg` |
| `integration` | Integration API | `participant_ref`, idempotência, outbox, cursores, log mínimo de IA | RLS (exceto idempotência/cursores) |
| `audit` | Audit & Observability | `audit_event`, `access_event`, `analytics_event` | append-only, RLS com escopo plataforma |

**FKs entre schemas** são permitidas (integridade referencial), mas o código de um módulo não lê tabelas de outro (ADR-0001, verificado por import-linter). Leituras cruzadas passam por ports.

### 5.3 Papéis de banco

| Papel | LOGIN | Atributos | Uso | Grants |
|---|---|---|---|---|
| `integra_owner` | sim | NOSUPERUSER, NOBYPASSRLS, NOCREATEROLE | Alembic, dono de todos os objetos | DDL nos schemas |
| `integra_app` | sim | NOSUPERUSER, **NOBYPASSRLS**, NOINHERIT | API e jobs | DML por tabela conforme matriz, **sem** grants em `identity` e `safety` e sem UPDATE/DELETE em tabelas append-only |
| `integra_readonly_agg` | sim | NOBYPASSRLS | leitura do painel da empresa | SELECT apenas em `insights.v_company_indicator` |
| `integra_identity` (novo, OQ-DB-01) | sim | NOBYPASSRLS | pool exclusivo do adaptador do cofre | DML em `identity.*` e EXECUTE nas funções de resolução |
| `integra_safety` (novo, OQ-DB-01) | sim | NOBYPASSRLS | pool exclusivo do módulo Safety | DML em `safety.*` runtime e SELECT em `safety.rule` |
| `integra_backup` (novo, OQ-DB-01) | sim | **BYPASSRLS**, membro de `pg_read_all_data`, sem escrita | `pg_dump` | leitura total |

Justificativa de `integra_backup`: com `FORCE ROW LEVEL SECURITY`, `pg_dump` falha (ele usa `row_security=off`) sem BYPASSRLS. Dar BYPASSRLS ao owner ou ao app ampliaria a superfície. Senhas via Docker secrets, `REVOKE ALL ON SCHEMA public FROM PUBLIC` e `ALTER DEFAULT PRIVILEGES` por schema. Parâmetros por papel: `integra_app` com `statement_timeout=5s`, `idle_in_transaction_session_timeout=15s`, `lock_timeout=2s`.

### 5.4 RLS (defesa em profundidade)

- Toda tabela com `tenant_id`: `ENABLE` + `FORCE ROW LEVEL SECURITY`.
- Contexto por transação: a camada de persistência executa `SET LOCAL app.tenant_id = '<uuid>'` (via `set_config(..., true)`) no início de cada unidade de trabalho, a partir do tenant já autorizado pela aplicação. `SET LOCAL` evita vazamento de contexto entre requisições no pool.
- `app.current_tenant()` = `NULLIF(current_setting('app.tenant_id', true), '')::uuid`. Sem contexto → `NULL` → **nenhuma linha** (fail-closed).
- Políticas (modelos):

| Modelo | USING / WITH CHECK | Tabelas |
|---|---|---|
| `P_TENANT` | `tenant_id = app.current_tenant()` | todas as tabelas tenant (padrão) |
| `P_TENANT_OR_PLATFORM_READ` | SELECT: `tenant_id = app.current_tenant() OR app.actor_scope() = 'platform'`. Escrita: `P_TENANT` | `org.company` (coluna `id`), `campaign.campaign`, `integration.outbox_event`, `audit.audit_event` |
| `P_INSERT_ONLY` | INSERT com `P_TENANT` ou `tenant_id IS NULL AND actor_scope='platform'`, com SELECT conforme acima | `audit.*` |

- `app.actor_scope` (`tenant` padrão | `platform`) só é definido pela aplicação para papéis plataforma (Admin INTEGRA) e jobs, em casos de uso enumerados (OQ-DB-04).
- **Bootstrap de tenant** sem contexto prévio (bot só conhece telefone ou `participant_ref`): funções `SECURITY DEFINER` com `search_path` fixo, de saída mínima:
  - `identity.resolve_contact(kind, hmac, key_version) → (tenant_id, participant_id)`: só retorna se houver exatamente 1 matrícula ativa (OQ-DB-02). EXECUTE só para `integra_identity`.
  - `integration.resolve_participant_ref(ref) → (tenant_id, participant_id)`: EXECUTE para `integra_app`.
  - `campaign.resolve_invite(token_sha256)`, `campaign.resolve_form_link(token_sha256)` e `campaign.resolve_link_session(token_sha256)` → `(tenant_id, id, estado, prazo)`: EXECUTE para `integra_app` (acesso por link, ADR-0011).
  - `identity.match_cpf(tenant_id, hmac, key_version)`: deduplicação no consentimento e confirmação de CPF na retomada, com resposta que não revela se o CPF existe (RS-12). EXECUTE só para `integra_identity`.
- **Tabelas de plataforma sem RLS:** `org.registration_invite`, `org.registration_session` e `org.registration_draft` existem antes do tenant e só são acessadas pelos casos de uso de onboarding e de administração.
- Views com `security_invoker = true` (RLS do chamador se aplica).
- RLS **não** substitui a autorização da aplicação (RS-04): testes BOLA/IDOR continuam obrigatórios, e a RLS é a segunda barreira.

### 5.5 Estratégia de UUID

**Decisão:** UUIDs gerados na **aplicação** (testável, independente do banco, permite idempotência antes do INSERT), tipo nativo `uuid`, sem `DEFAULT` no banco (exceto tabelas preenchidas por SQL puro, que usam `uuidv7()` nativo do PG18).

| Classe | Versão | Tabelas | Justificativa |
|---|---|---|---|
| Identificadores **expostos** ou ligados à identidade | **v4** (122 bits aleatórios) | `participant.participant.id`, `integration.participant_ref.ref`, `campaign.invite.id`, `campaign.form_link.id`, `campaign.link_session.id`, `org.registration_invite.id`, `org.registration_session.id`, `privacy.consent_receipt.id`, `iam.session.id` | Não vazam instante de criação nem ordem e não são correlacionáveis (ADR-0006, TDD-000 §4.6) |
| Demais PKs (internas, alto volume, append-only) | **v7** (48 bits de tempo + 74 aleatórios) | respostas, check-ins, eventos, auditoria, outbox, catálogos | Localidade de índice B-tree (inserção no fim), menos page splits e WAL. Ordenação aproximada útil para depuração |

Vazamento de tempo do v7 é aceitável onde o ID nunca sai da API administrativa autenticada. O ponto está registrado em OQ-DB-03 por divergir parcialmente do "UUID aleatório" do TDD-000. Resolve SQL-B01.

### 5.6 Tempo e timezone

| Dado | Tipo | Regra |
|---|---|---|
| Instantes (criação, envio, resposta, consentimento) | `timestamptz` | servidor em UTC (`timezone = 'UTC'`), nunca `timestamp` sem fuso |
| Data civil da noite avaliada (`reference_date`) | `date` | calculada na aplicação no fuso do participante, com o fuso usado gravado junto (`timezone_snapshot`), conforme RNF-04 |
| Horários de rotina (janela de sono, lembretes) | `time` (sem fuso) | horário de parede local, interpretado com o fuso IANA do participante (fallback: campanha → empresa). Janela que cruza meia-noite: `start > end` é válido e `start = end` é proibido |
| Fuso | `text` via domínio `app.iana_tz` | CHECK de formato (`^[A-Za-z_]+(/[A-Za-z0-9_+-]+)*$` ou `UTC`), com validação real (`zoneinfo`) na aplicação |
| Duração/vigência | `smallint` dias, `date` | `campaign.duration_days` de 1 a 90, sem default (PRD 2.3: 30, 60 ou 90 dias). Enquanto CONF-25 estiver aberto, o caso de uso limita a 84 dias. `start_date` só existe após a ativação, e a data prevista fica em `planned_start_date` |
| Prazo do rascunho do T0 | `timestamptz` | `assessment_session.expires_at ≤ started_at + 3 dias` (PRD §6.3). **Hipótese:** o prazo conta do início da sessão, e não da última atividade. A confirmação é de Produto |
| Validade de links | `timestamptz` | `form_link`: até 24 horas. Sessão web: até 2 horas absolutas (ADR-0011). Convites e rascunho do cadastro: prazo configurável (CONF-34, OQ-PROD-07) |

Resolve SQL-M10.

### 5.7 Enums: lookup table × CHECK

**Regra:** tipos `ENUM` nativos do PostgreSQL **não** são usados (não removem valores, `ALTER TYPE ... ADD VALUE` tem restrições transacionais, atrito com Alembic). Escolha por caso:

| Critério | Estratégia |
|---|---|
| Máquina de estados ou semântica codificada na aplicação (mudar = mudar código) | `text` + `CHECK (col IN (...))` |
| Lista de negócio editável, com rótulo exibido, ordenação, ou referenciada por regras/catálogo | tabela lookup (`code text PK`, `label`, `ordinal`, `active`) + FK |

| Caso | Estratégia | Motivo |
|---|---|---|
| `status` de empresa, campanha, matrícula, participante, avaliação, check-in, experimento, safety, DSR, outbox | CHECK | transições validadas no domínio |
| `answer_state`, `decision` do consentimento, `adherence`, `suppression` | CHECK | semântica fixa do modelo |
| `event_type` do Termo de Compromisso, `compliance_status`, `storage_target` do item, `result` do evento de acesso, `event_name` de analytics | CHECK | estados e listas fechadas pelo PRD 2.3 (seções 9 e 10) |
| limiar de agregação | função `app.k_min()` = 10 e `CHECK (k_applied = 10)` | PRD 2.3 US7.1 fixa n ≥ 10. A coluna `k_threshold` da campanha foi removida |
| `response_type` de itens | CHECK | determina colunas de valor (CHECKs por tipo) |
| `evidence_level` | CHECK | conjunto definido pelo PRD (OQ-DB-05) |
| porte da empresa, setor de atuação, canais de comunicação | lookup (`org.*`) | rótulos de UI, podem mudar sem deploy |
| finalidades de consentimento | lookup `privacy.purpose` | referenciadas por avisos e por `require_consent(purpose)`, definidas pelo jurídico |
| papéis IAM | lookup `iam.role` | referenciados por atribuições, com matriz em TDD-003 |
| temas de conteúdo, definições de indicador | lookup | catálogo editorial/científico |
| `period_type` de agregados | CHECK (`WEEK`, `CYCLE`) | ADR-0009 (períodos fixos), remove `DIA`/`MES` |

### 5.8 Catálogo versionado imutável (CONF-14, SQL-M02, M03, M05)

```
instrument (code estável: SCAN_T0, SCAN_T1, ESS)
  └─ instrument_version (version_label, status DRAFT→APPROVED→PUBLISHED→RETIRED, content_sha256)
       ├─ module (code, ordinal)                       -- substitui etapa/secao
       ├─ item (code estável, concept_code, response_type, required, dimension_code)
       │    └─ item_option (code estável, label, numeric_value, exclusive)
       └─ display_rule (item alvo ← item origem + opção)  -- substitui condicional_de
```

- Código canônico exposto: `<instrument.code>.<version_label>.<item.code>`, e opções com `code` independente do rótulo. Rótulos nunca são chave.
- `concept_code` liga itens equivalentes entre versões/instrumentos (T0×T1, check-in × scan) para comparação longitudinal.
- **Imutabilidade:** trigger `app.forbid_mutation_if_published` em `module`, `item`, `item_option`, `display_rule` bloqueia UPDATE/DELETE quando a versão pai não está em `DRAFT`. A `instrument_version` só permite transições de status e `retired_at`. Correção = nova versão.
- Licença: `instrument.license_status` (`NOT_REQUIRED|PENDING|APPROVED|DENIED`). A publicação de versão de instrumento com `license_status <> APPROVED/NOT_REQUIRED` é bloqueada por CHECK via trigger. Epworth inicia `PENDING` (OQ-SCI-01), e nenhum texto de item é presumido.
- Campanha fixa as versões por timepoint (`campaign.campaign_instrument`), e a avaliação só aceita respostas de itens dessas versões (FK composta).
- Mesmo desenho para check-ins (`checkin.catalog_version` → `item` → `item_option`, `display_rule`), cobrindo CA-3.1.3 (pergunta extra condicional).
- **Versão 0.2.0 (PRD 2.3 §6.3 e §9):** a versão registra o responsável científico (`scientific_owner_user_id`, diferente do aprovador, CONF-35). O instrumento registra o titular da licença. A regra de pontuação sai de uma coluna livre e vira `assessment.scoring_rule` (método, itens, faixa 0 a 24 da ESS, sem soma parcial), o que corrige SQL2-12 e SQL2-13.
- **Destino da resposta.** O módulo 0 do T0 v9 mistura identificação (Q03 CPF, Q04 telefone), contexto ocupacional (Q02, Q05, Q06) e dado pessoal (Q01). Cada item declara `storage_target`: `ANSWER` grava em `assessment.answer`, `PARTICIPANT_PROFILE` grava em `participant.participant` e `IDENTITY_VAULT` grava no cofre. A FK de `answer` inclui `storage_target = 'ANSWER'`, de modo que o banco recusa CPF ou telefone como resposta de saúde.
- **Catálogo T0 v9:** `SCAN_T0` 9.0 (módulos M0 a M3, Q01 a Q25) e `ESS` 1.0 (módulo M4, ESS-01 a ESS-08), com opções e códigos em `POSTGRESQL_DESIGN.md` §18. Q01 fica fora do seed até CONF-24. A opção "Menos de 18 anos" (Q02) aguarda CONF-26. Q05 e Q11 aguardam CONF-29, CONF-33 e OQ-SCI-07.

### 5.9 `answer_state` (RNF-03, SQL-M01)

| Estado | Significado | Valores |
|---|---|---|
| `ANSWERED` | apresentado e respondido (inclui respostas "negativas", ex.: opção `NAO`) | exatamente um grupo de valor coerente com `response_type` (ou ≥1 linha em `answer_option`) |
| `SKIPPED` | apresentado, mas o participante avançou sem responder (item opcional) | todos nulos |
| `DECLINED` | escolha explícita "prefiro não responder" | todos nulos |
| `NOT_APPLICABLE` | não apresentado porque regra de exibição o tornou inaplicável | todos nulos |
| `NOT_ASKED` | não apresentado por outro motivo (abandono, feature flag desligada, fluxo encerrado) | todos nulos |

- Durante `IN_PROGRESS`, ausência de linha = pendente. Ao concluir/expirar, a aplicação **materializa** `NOT_APPLICABLE`/`NOT_ASKED` para todos os itens sem linha, de modo que análises distingam "ausente" de "não aplicável".
- Coerência tipo × coluna no banco: `answer` carrega `response_type` com FK composta `(item_id, instrument_version_id, response_type) → item(id, instrument_version_id, response_type)`. Há CHECKs por tipo (ex.: `TIME_RANGE` exige `value_time` e `value_time_end` ambos não nulos, SQL-M07).
- Multi-opção: tabela associativa `answer_option` com FK composta `(answer_id, item_id) → answer` e `(option_id, item_id) → item_option` (a opção pertence ao item). Opção `exclusive` e `max_selections` verificados por constraint trigger `DEFERRABLE INITIALLY DEFERRED`.
- `SINGLE_CHOICE` também usa `answer_option` (uniformidade), com unicidade garantida pelo trigger.
- Q07 e Q08 usam `TIME_RANGE`: `value_time` é o horário de dormir e `value_time_end` o de acordar, com passo verificado pelo trigger (corrige SQL2-11). "Outros (informar)" de Q22 grava `answer_option.free_text`, limitado e fora de agregados e do LLM (CONF-31). "Nenhuma das opções" (Q22) e "Indiferente" (Q06) são exclusivas (SQL2-19).

### 5.10 FKs compostas de tenant e deleção

- Toda tabela-pai referenciada por tabela tenant expõe `UNIQUE (id, tenant_id)`, e toda FK de tabela tenant para outra tabela tenant é `(x_id, tenant_id) → parent(id, tenant_id)`, inclusive `safety.*` (SQL-A03, SQL2-14), `insights.aggregate_indicator` (SQL-A04, SQL2-15), `campaign.enrollment.department_id` (SQL-A05) e os novos vínculos obrigatórios `participant.participant.department_id` e `campaign.invite.department_id` (SQL2-09).
- FKs para catálogos globais são simples (catálogo não tem tenant).
- **Sem `ON DELETE CASCADE`** em nenhuma tabela de evidência ou dado de participante (SQL-A07, e as 35 cascatas do V2). Padrão: `ON DELETE RESTRICT`. `CASCADE` só em filhos puramente estruturais e efêmeros (`iam.session` de usuário). Eliminação/anonimização = caso de uso explícito (OQ-LGPD-07), auditado.
- Anonimização: apaga `identity.*` do participante e `integration.participant_ref`, mantém dados pseudônimos conforme decisão jurídica e define `participant.status = ANONYMIZED`.

### 5.11 Append-only

`privacy.consent_event`, `privacy.consent_step_view`, `privacy.consent_receipt`, `org.contract_acceptance`, `org.commitment_signature_event`, `participant.status_history`, `audit.audit_event`, `audit.access_event`, `audit.analytics_event`, `assessment.score` (recálculo = nova linha, vigente = a mais recente): (a) `REVOKE UPDATE, DELETE` de `integra_app`, (b) trigger `app.forbid_mutation()` BEFORE UPDATE/DELETE e (c) estado atual derivado por view (`privacy.v_consent_current` com `DISTINCT ON (participant_id, purpose_code) ORDER BY recorded_at DESC, id DESC`, e `org.v_commitment_current` com `DISTINCT ON (campaign_id)`). Expurgo por retenção roda como `integra_owner` em job de manutenção com trigger desabilitado na sessão, auditado.

### 5.12 Cofre de identidade (ADR-0006)

- `identity.participant_identity`: `wrapped_dek` (DEK AES-256 cifrada pela KEK), `kek_version`, `cpf_ct` (obrigatório, gravado no aceite do Termo) e `phone_ct` (gravado no módulo 0 do T0), em `bytea` (nonce‖ciphertext‖tag), AAD = `participant_id || nome_do_campo`. Não há nome nem e-mail do participante (PRD 2.3, SQL2-04).
- `identity.contact_lookup`: `kind` (`CPF|PHONE`), `hmac bytea` (32 bytes), `hmac_key_version`. Há `UNIQUE (tenant_id, kind, hmac_key_version, hmac) WHERE retired_at IS NULL` (unicidade **por tenant**, SQL-A01) e índice não único `(kind, hmac_key_version, hmac)` para a função de resolução cross-tenant.
- Rotação de HMAC: nova linha por versão, e a resolução tenta versões ativas.
- CPF: o PRD 2.1 resolveu CONF-04 e OQ-LGPD-03. O CPF identifica o aceite do Termo, é guardado cifrado, deduplica o participante na campanha e confirma a retomada de formulários. A única forma persistida fora do cofre é a mascarada (`***.999.999-**`) do comprovante. A retenção após o ciclo segue em OQ-LGPD-19.
- Telefone **nunca** em claro fora do cofre (SQL-A02).

### 5.13 Novas entidades (SQL-A09, A10)

| Necessidade (PRD/ADR) | Tabelas |
|---|---|
| Preferências US1.2 | `participant.preference`, `participant.contact_window`, `participant.reminder_setting`, `participant.status_history` |
| Experimentos US5.1/5.2 | `experiment.template`, `experiment.experiment`, `experiment.daily_log` |
| Conteúdo com evidência/aprovação US4.1/4.2 | `content.theme`, `content.content_item`, `content.content_version`, `content.personalization_rule`, `content.delivery` |
| Safety US8.1 / RS-16 | `safety.rule`, `safety.safety_event`, `safety.referral`, `safety.care_access_grant` |
| Log mínimo de IA US8.2 | `integration.ai_interaction` (tipo, contexto, regra, resultado, **sem conteúdo**) |
| Outbox ADR-0005 | `integration.outbox_event`, `integration.consumer_cursor` |
| Idempotência ADR-0004 | `integration.idempotency_key` |
| Service clients ADR-0004 | `iam.service_client` |
| IAM US7.2 | `iam.user_account`, `iam.mfa_totp`, `iam.role`, `iam.role_assignment`, `iam.session` |
| Auditoria RS-13 | `audit.audit_event` |
| Analytics RNF-07 | `audit.analytics_event` |
| Consentimento ADR-0010 | `privacy.purpose`, `privacy.notice`, `privacy.notice_version`, `privacy.notice_version_purpose`, `privacy.consent_event`, `privacy.data_subject_request` |
| Cadastro da empresa por link com rascunho (PRD §6.2, ADR-0011) | `org.registration_invite`, `org.registration_session`, `org.registration_draft` |
| Termo de Compromisso com estados (PRD §6.4, ADR-0012) | `org.contract_term_version` (código `INDIVIDUAL_ACCESS_COMMITMENT`), `org.commitment_signature_event`, view `org.v_commitment_current`, `campaign.campaign.compliance_status` |
| Convite por setor, link de formulário e sessão web (ADR-0011) | `campaign.invite` (substitui `campaign.invitation`), `campaign.form_link`, `campaign.link_session` |
| Termo de Consentimento em 8 etapas com comprovante (PRD §6.1) | `privacy.notice_step`, `privacy.consent_step_view`, `privacy.consent_receipt` |
| Sessão de preenchimento e pontuação (PRD §6.3 e §9) | `assessment.assessment_session`, `assessment.scoring_rule` |
| Evento de acesso (PRD §9, Termo de Compromisso cláusulas 4 a 6) | `audit.access_event` |

**Fluxo de dados da versão 0.2.0.** O admin emite `org.registration_invite`. O responsável preenche `org.registration_draft` e, no envio, uma transação cria a empresa, os setores, os contatos, o contexto, os três aceites, a campanha em `PENDING_REVIEW` e o evento SIGNED (ou DECLINED) do compromisso. A campanha só passa a ACTIVE com cadastro aprovado e `compliance_status = 'IN_FORCE'`. Com a campanha ativa, o admin gera convites por setor. O colaborador abre o convite, recebe uma `campaign.link_session`, vê as etapas (`privacy.consent_step_view`) e, ao aceitar, uma transação cria `participant.participant` (com o setor do convite), `campaign.enrollment`, o cofre com o CPF, o comprovante e os três eventos GRANTED. O T0 abre uma `assessment.assessment_session` com prazo de 3 dias. Ao concluir, o módulo 0 grava telefone no cofre e faixa etária, turno e horário preferido no participante, e a outbox publica `participant.whatsapp_optin_ready`.

### 5.14 Outbox e cursor

`integration.outbox_event` tem `seq bigint GENERATED ALWAYS AS IDENTITY` para cursor do polling. Como a sequência não segue a ordem de commit, a leitura só entrega eventos com `seq` abaixo do menor xid em andamento: grava-se `txid xid8 DEFAULT pg_current_xact_id()` e o consumidor filtra `txid < pg_snapshot_xmin(pg_current_snapshot())`. Payload `jsonb` validado por schema allowlist (apenas `participant_ref`, códigos e timestamps, nunca respostas, telefone ou texto livre).

### 5.15 Modelo ER (núcleo)

```mermaid
erDiagram
  org_company ||--o{ org_department : "tenant"
  org_company ||--o{ campaign_campaign : "tenant"
  org_company ||--o{ participant_participant : "tenant"
  participant_participant ||--|| identity_participant_identity : "cofre"
  participant_participant ||--o{ identity_contact_lookup : "HMAC"
  participant_participant ||--|| integration_participant_ref : "ref opaco"
  participant_participant ||--o| participant_preference : ""
  campaign_campaign ||--o{ campaign_enrollment : ""
  participant_participant ||--o{ campaign_enrollment : ""
  org_department ||--o{ campaign_enrollment : "(department_id, tenant_id)"
  org_department ||--o{ participant_participant : "setor obrigatorio"
  org_registration_invite ||--o| org_company : "cadastro"
  org_company ||--o{ org_contract_acceptance : "3 aceites"
  campaign_campaign ||--o{ org_commitment_signature_event : "compromisso"
  campaign_campaign ||--o{ campaign_invite : ""
  org_department ||--o{ campaign_invite : "setor"
  campaign_invite ||--o{ participant_participant : "origem"
  campaign_enrollment ||--o{ campaign_form_link : "T1 ou retomada"
  campaign_campaign ||--o{ campaign_campaign_instrument : "T0/T1"
  assessment_instrument_version ||--o{ campaign_campaign_instrument : ""
  privacy_notice_version ||--o{ privacy_consent_event : ""
  privacy_notice_version ||--o{ privacy_notice_step : "8 etapas"
  participant_participant ||--o{ privacy_consent_receipt : "comprovante"
  privacy_consent_receipt ||--o{ privacy_consent_event : "GRANTED"
  participant_participant ||--o{ privacy_consent_event : "append-only"
  assessment_instrument ||--o{ assessment_instrument_version : ""
  assessment_instrument_version ||--o{ assessment_item : ""
  assessment_item ||--o{ assessment_item_option : ""
  campaign_enrollment ||--o{ assessment_assessment : ""
  assessment_assessment ||--o{ assessment_assessment_session : "tentativas"
  assessment_assessment_session ||--o{ assessment_assessment_part : "por versao"
  assessment_assessment_part ||--o{ assessment_answer : ""
  assessment_item ||--o{ assessment_answer : "(item, versao, tipo)"
  assessment_answer ||--o{ assessment_answer_option : ""
  assessment_item_option ||--o{ assessment_answer_option : "(opcao, item)"
  assessment_assessment_part ||--o{ assessment_score : ""
  assessment_instrument_version ||--o{ assessment_scoring_rule : ""
  assessment_scoring_rule ||--o{ assessment_score : ""
  campaign_enrollment ||--o{ checkin_checkin : ""
  checkin_checkin ||--o{ checkin_answer : ""
  campaign_enrollment ||--o{ experiment_experiment : ""
  safety_rule ||--o{ safety_safety_event : ""
  campaign_enrollment ||--o{ safety_safety_event : "(enrollment, tenant)"
  safety_safety_event ||--o{ safety_referral : ""
  campaign_campaign ||--o{ insights_aggregate_indicator : "(campaign, tenant)"
```

## 6. Riscos

| Risco | Impacto | Prob. | Mitigação |
|---|---|---|---|
| Contexto de tenant esquecido/vazado no pool | Alto | Média | `SET LOCAL` (escopo de transação); fail-closed sem contexto; teste que roda query sem contexto e espera 0 linhas; teste de reuso de conexão |
| Função `SECURITY DEFINER` mal escrita (injeção de `search_path`, enumeração) | Alto | Baixa | `SET search_path = pg_catalog, <schema>`; saída mínima; resposta indistinguível; revisão de segurança; testes |
| RLS degrada desempenho | Médio | Baixa | `tenant_id` como primeira coluna dos índices; função `STABLE`; EXPLAIN nos testes de carga |
| Catálogo científico não aprovado a tempo | Alto | Alta | Seeds de catálogo bloqueados; desenvolvimento com catálogo sintético `SYNTH_*`; feature flags `ESS_ENABLED`, `SAFETY_RULES_ENABLED` |
| Migration destrutiva acidental | Alto | Baixa | Expand/contract; revisão manual (sem autogenerate cego, ADR-0002); `pg_dump` antes de migration em produção; CI com upgrade incremental |
| Backup sem restore válido | Alto | Média | Teste de restore mensal automatizado + verificação pós-restore |
| Perda de KEK/chave HMAC | Alto | Baixa | Chaves fora do banco com cópia de custódia separada do backup (OQ-DB-11); backup sem chave não expõe identidade |
| Complexidade (87 tabelas) para 1 dev | Médio | Alta | Migrations por módulo em ordem de dependência; entrega incremental por fase F3–F7 |
| Interpretação divergente de `NOT_ASKED`/`SKIPPED` entre bot e backend | Médio | Média | Semântica no OpenAPI; contract tests |
| Vazamento de token de convite ou de link | Alto | Média | Só o SHA-256 do token é gravado. Uso único, prazo curto (24 h para `form_link`), sessão de 2 h, limite de tentativas de CPF e funções de resolução com saída mínima |
| `compliance_status` divergente do último evento do compromisso | Alto | Baixa | Gravação na mesma transação do evento, CHECKs de coerência na campanha e verificação pós-migration contra `org.v_commitment_current` |
| Rascunho expirado mantido além do prazo | Médio | Média | Job de expurgo R-DRAFT idempotente e auditado, com métrica de rascunhos vencidos não eliminados |
| Catálogo T0 v9 publicado com item pendente (Q01, Q02 menor de 18, Q05, Q11) | Alto | Média | Seed bloqueado até aprovação científica e decisões CONF-24, 26, 29 e 33. Teste que falha se o seed contiver item marcado como pendente |

## 7. Plano de implementação (após APPROVED)

| Fase | Entrega | Depende | Est. |
|---|---|---|---|
| D0 | Compose dev, `check_environment.sh`, `bootstrap_dev.sh`, init de papéis | F2 | 1 d |
| D1 | Migration 0001 (schemas, `app.*`, collation, domínios, default privileges) + verificador | D0 | 1 d |
| D2 | 0002 `iam`, 0003 `org` de plataforma (lookups, termos, convite, sessão e rascunho do cadastro), 0004 `org` do tenant | D1 | 3 d |
| D3 | 0005 catálogos globais (avisos em etapas, catálogo de avaliação com regra de pontuação, check-ins, conteúdo, `safety.rule`, indicadores) | D1 | 2 d |
| D4 | 0006 campanha e compromisso, 0007 convite e sessão web, 0008 `participant` + `identity` + funções de resolução, 0009 matrícula e `form_link` | D2, D3 | 4 d |
| D5 | 0010 `privacy` runtime, 0011 `assessment` runtime com sessão de preenchimento, 0012 `checkin` runtime | D4 | 4 d |
| D6 | 0013 `content.delivery` + `experiment`, 0014 `safety` runtime, 0015 `insights` | D5 | 3 d |
| D7 | 0016 `integration`, 0017 `audit` (com `access_event`) | D4 | 2 d |
| D8 | Seeds idempotentes (lookups técnicos, fixtures sintéticas), testes de migration, RLS, append-only, gate de ativação, expurgo de rascunhos | D1–D7 | 4 d |
| D9 | Backup/restore automatizado + teste de restore | D8 | 1 d |

Total ≈ 25 dias úteis (1 dev). Ordem detalhada em §17.

## 8. Segurança

- **Autenticação no banco:** SCRAM-SHA-256; `pg_hba` só aceita a rede interna do stack; sem porta publicada (ADR-0003); TLS interno opcional (rede Docker overlay isolada).
- **Autorização:** papéis mínimos (§5.3); RLS fail-closed (§5.4); grants por coluna onde necessário (ex.: `insights.aggregate_indicator.n_exact` sem grant para `integra_readonly_agg`).
- **Cifragem:** identificadores com AES-256-GCM (envelope) na aplicação; HMAC-SHA-256 com chave versionada; backups cifrados com age; volume em disco da VM (cifragem de disco: OQ-INF-05).
- **Minimização:** CPF e telefone só no cofre, nunca como resposta (`storage_target`, SQL-C01, C03). Nome do participante não é coletado. Gênero (Q01) fora do seed até CONF-24. A faixa menor de 18 anos nunca é gravada (CONF-26). Medicações e texto livre de Q22 mantidos conforme o PRD, com registro no RIPD (CONF-31). IP e user-agent não são armazenados em aceites (OQ-LGPD-06). Tokens de link só como hash.
- **Vedação de acesso individual:** a empresa só lê `insights.v_company_indicator`, sem `n_exact` e `eligible_n`, e apenas com compromisso vigente. Todo acesso, permitido ou bloqueado, gera `audit.access_event`.
- **Logs do PostgreSQL:** `log_statement = 'none'`, `log_min_duration_statement = 500ms`, `log_parameter_max_length = 0`, `log_parameter_max_length_on_error = 0` (evita parâmetros com dados pessoais em log); `log_connections = on`.
- **Texto livre** (`value_text`, comentários de experimento): limite de tamanho, nunca agregado, nunca enviado ao LLM (RS-15), revisão em OQ-DB-10.
- **Auditoria:** `audit.audit_event` registra quem/quando/o quê/escopo, sem conteúdo (RS-13); acesso assistencial exige `safety.care_access_grant` válido (RS-16).
- **Conformidade:** LGPD art. 6º III (minimização), art. 11 (saúde), art. 46 (segurança), art. 18 (DSR → `privacy.data_subject_request`).

## 9. Estratégia de testes

| Tipo | Escopo | Critério |
|---|---|---|
| Migration — banco vazio | `upgrade head` em PG18 limpo | sucesso + verificador pós-migration verde |
| Migration — incremental | `upgrade` revisão a revisão com fixtures sintéticas inseridas entre passos | dados preservados; verificador verde em cada passo |
| Migration — drift | comparação metadata SQLAlchemy × banco | zero diferenças |
| Downgrade | só em dev/CI para a última revisão | reversível ou marcado `irreversible` explicitamente |
| RLS | sem contexto → 0 linhas; tenant A não lê/escreve B; `WITH CHECK` bloqueia INSERT com `tenant_id` alheio; reuso de conexão não herda contexto | 100% das tabelas tenant (gerado a partir do catálogo do PG) |
| Grants | `integra_app` sem acesso a `identity`/`safety`; sem UPDATE/DELETE em append-only; `integra_readonly_agg` só a view | matriz verificada |
| Integridade | FK composta impede setor/ciclo de outro tenant; resposta de item fora da versão; tipo × valor; opção exclusiva; `answer_state` sem valor | casos negativos |
| Imutabilidade | UPDATE em item de versão publicada falha; UPDATE/DELETE em `consent_event` falha | — |
| Escore | ESS só com 8 itens 0–3 válidos; senão `INCOMPLETE` (UNIT-ESS-01..05) | — |
| Compromisso e ativação | campanha não vai a ACTIVE sem `compliance_status = 'IN_FORCE'`, evento após RESCINDED falha, `compliance_status` igual ao da view após cada evento, convite não é emitido sem compromisso vigente | casos negativos |
| Cadastro | setor com `headcount = 0` falha, soma ≠ total falha no COMMIT (constraint diferida), empresa sem DPO ou sem responsável não é criada | casos negativos |
| Consentimento web | GRANTED sem comprovante falha, GRANTED com `source = 'whatsapp_bot'` falha, comprovante com CPF fora do formato mascarado falha, UPDATE em comprovante falha | casos negativos |
| Sessão de preenchimento | `expires_at` acima de 3 dias falha, duas sessões OPEN para o mesmo Scan falham, respostas de sessão expirada são eliminadas pelo expurgo | — |
| Destino da resposta | resposta para item `IDENTITY_VAULT` ou `PARTICIPANT_PROFILE` falha pela FK, Q06 com `ANY` e outra janela falha, Q22 com `NONE` e outra opção falha, "Outros" sem texto falha, Q07 sem horário de acordar falha | casos negativos |
| Agregados | célula com `n_exact < 10` e `suppression = 'NONE'` falha, `k_applied <> 10` falha, `integra_readonly_agg` não lê `n_exact` nem `eligible_n` | — |
| Links | `form_link` com validade acima de 24 h falha, segundo link aberto do mesmo propósito falha, sessão web acima de 2 h falha | — |
| Seeds | executar 2× produz o mesmo estado (hash do conteúdo) | idempotência |
| Backup/restore | dump cifrado → restore em container novo → verificador + contagens | mensal + CI semanal |

Dados de teste: **somente sintéticos** (factories com telefones da faixa reservada de ficção, ex.: `+55 11 90000-0000` a `…-0999`; CNPJs gerados com DV válido marcados `SYNTH`).

## 10. Monitoramento e observabilidade

| Métrica | Alerta |
|---|---|
| Conexões ativas / `max_connections` | > 80% por 5 min |
| Duração de transação mais longa | > 60 s |
| Locks aguardando | > 10 por 1 min |
| Backlog da outbox (não consumido) | > 1.000 eventos ou idade > 15 min |
| Idade do último backup bem-sucedido | > 26 h |
| Último teste de restore | > 35 dias |
| Tamanho do banco / volume | > 70% do disco |
| Erros de RLS/permissão (`42501`) no log da API | pico > 5/min (possível BOLA) |
| Queries lentas (> 500 ms) | > 20/h |

Fonte: `pg_stat_activity`, `pg_stat_database`, `pg_locks`, consultas da aplicação; `pg_stat_statements` opcional (normaliza parâmetros).

## 11. Rollback

- Migrations **expand/contract**: nenhuma remoção de coluna/tabela no mesmo release que deixa de usá-la.
- Antes de cada migration em produção: `pg_dump` cifrado (gatilho no pipeline de deploy).
- Falha de migration → transação DDL do PostgreSQL reverte a revisão; deploy interrompido; imagem anterior permanece.
- Falha detectada após migration → redeploy da imagem anterior (compatível por expand/contract); se necessário, `downgrade` da última revisão **apenas** se marcada reversível e sem perda; caso contrário, restore do dump (RPO ≤ 24 h, RTO ≤ 4 h — RNF-08).
- Gatilhos: falha de migration; verificador pós-migration vermelho; erro 5xx > 5% por 5 min; suspeita de exposição (→ incidente LGPD).

## 12. Métricas de sucesso

| Métrica | Alvo |
|---|---|
| Achados SQL-C*/A* resolvidos no design | 100% (rastreado em `MYSQL_TO_POSTGRESQL_MAPPING.md` §5) |
| Achados SQL2-01 a SQL2-21 corrigidos no modelo-alvo | 100% (rastreado em `MYSQL_TO_POSTGRESQL_MAPPING.md` §6.2) |
| Tabelas tenant com RLS + teste negativo | 100% |
| Migrations testadas vazio + incremental no CI | 100% |
| Restore testado | mensal, verificador verde |
| p95 de query nas rotas WA | < 50 ms (parcela do p95 de 300 ms da API) |

## 13. Glossário

| Termo | Definição |
|---|---|
| Tenant | Empresa contratante (`org.company.id`); `tenant_id` em toda tabela de dados de participante |
| RLS | Row-Level Security do PostgreSQL |
| `SET LOCAL` | Configuração válida só até o fim da transação |
| Raiz do tenant | `org.company`; seu `id` é o `tenant_id` |
| Catálogo | Definições versionadas (instrumentos, check-ins, conteúdo, regras), globais e imutáveis após publicação |
| Timepoint | T0 (Scan), T1 (reavaliação), T2 (reservado) |
| `answer_state` | Estado de uma resposta (§5.9) |
| DEK/KEK | Chave de dados por registro / chave de cifragem de chaves (fora do banco) |
| Expand/contract | Migrations em duas fases para manter compatibilidade com a versão anterior do código |

## 14. Alternativas consideradas

| Tema | Alternativa | Por que não |
|---|---|---|
| UUID | v4 em tudo | fragmentação de índice em tabelas de alto volume sem benefício de privacidade para IDs internos |
| UUID | v7 em tudo | expõe instante de criação em IDs ligados ao participante |
| UUID | `bigint identity` | enumerável; exige mapeamento externo |
| UUID | gerado no banco | dificulta idempotência e testes; ADR-0002 usa SQLAlchemy com geração no domínio |
| Enum | `ENUM` nativo | não remove valores; `ADD VALUE` com restrições em transação |
| Isolamento | banco por tenant / schema por tenant | sobrecarga operacional na VM; migrações N× |
| Isolamento | só aplicação, sem RLS | sem defesa em profundidade (RS-04 pede RLS) |
| Epworth | trigger que recalcula (MySQL) | soma parcial (SQL-C04); lógica fora dos testes de domínio |
| Soma de setores | trigger | corrida (SQL-M08); regra (= ou ≤) indefinida (OQ-DB-06) → caso de uso com `SELECT … FOR UPDATE` na empresa |
| Vigência por datas + coluna gerada | manter `vigencia_inicio/fim` + `codigo_vigente` | versão explícita com status é mais clara; publicação única por instrumento via índice único parcial |
| Gate de consentimento por trigger no banco | constraint trigger consultando `privacy` ao inserir respostas | acoplamento entre módulos; gate fica no caso de uso (ADR-0010) com testes negativos |
| Collation | `lower()` + `unaccent` | `unaccent` não é IMMUTABLE; collation ICU não determinística `ci_ai` resolve unicidade sem extensão |

## 15. Dependências

| Dependência | Tipo | Estado |
|---|---|---|
| Imagem `postgres:18` (fixada por digest) | infra | disponível na VM (OQ-INF-03) |
| Docker secrets para senhas, KEK, chave HMAC | infra | a criar (D0) |
| Destino externo de backup + chave age | infra | OQ-DB-11 |
| Aprovação de catálogos (inclui T0 v9) | científico | OQ-SCI-01..09, CONF-24, CONF-26, CONF-29, CONF-33 |
| Distribuição dos convites e vínculo com o setor | produto | OQ-PROD-06, CONF-28 |
| Prazos de rascunho e duração da campanha | produto | CONF-25, CONF-34, OQ-PROD-07 |
| Retenção, base legal, finalidades | jurídico | OQ-LGPD-02, 04, 07 |
| Matriz de papéis IAM | arquitetura | TDD-003 |
| Contrato `participant_ref`/eventos | 2º dev | TDD-002 / OpenAPI |

## 16. Desempenho

Volume do piloto (≤ 500 participantes, 30 dias): ~15 mil check-ins, ~60 mil respostas de check-in, ~25 mil respostas de avaliação, < 200 mil eventos de auditoria/analytics. Cabe em memória com `shared_buffers = 256MB`. Configuração inicial: `max_connections = 50` (pools: app 10, identity 3, safety 3, jobs 3), `work_mem = 4MB`, `effective_cache_size = 1GB`, `random_page_cost = 1.1`, `wal_compression = on`, autovacuum padrão. Índices: `tenant_id` primeiro nas consultas tenant; índices parciais para estados ativos (ver `POSTGRESQL_DESIGN.md`). Sem particionamento no MVP.

## 17. Plano de migração

### 17.1 Ordem das revisões Alembic

| Rev. | Conteúdo | Pré-requisito |
|---|---|---|
| 0001 | schemas, `app.*` (funções, `k_min()`, domínios `iana_tz`, `e164`, `sha256`, collation `ci_ai`), `REVOKE` em `public`, default privileges | papéis existentes (bootstrap) |
| 0002 | `iam.*` | 0001 |
| 0003 | `org` de plataforma: lookups, `contract_term_version`, `registration_invite`, `registration_session`, `registration_draft` | 0002 |
| 0004 | `org` do tenant: `company` (com constraint trigger da soma de setores), `company_logo`, `department`, `company_contact`, `pilot_context`, `pilot_channel`, `contract_acceptance` | 0003 |
| 0005 | catálogos globais: `privacy.purpose/notice/notice_version/notice_step/notice_version_purpose`, `assessment.instrument…display_rule` + `scoring_rule`, `checkin.catalog_version…display_rule`, `content.theme/content_item/content_version/personalization_rule`, `experiment.template`, `safety.rule`, `insights.indicator_definition` | 0002 |
| 0006 | `campaign.campaign` (sem `k_threshold`, com `compliance_status` e trigger de ativação), `campaign.campaign_instrument`, `org.commitment_signature_event`, view `org.v_commitment_current` | 0004, 0005 |
| 0007 | `campaign.invite`, `campaign.link_session` (FKs para participante e `form_link` adiadas), `resolve_invite()`, `resolve_link_session()` | 0006 |
| 0008 | `participant.*`, `identity.*`, `integration.participant_ref`, `resolve_contact()`, `match_cpf()`, `resolve_participant_ref()`, FKs adiadas `invite.participant_id` e `link_session.participant_id` | 0007 |
| 0009 | `campaign.enrollment`, `campaign.form_link`, `resolve_form_link()`, FK adiada `link_session.form_link_id` | 0008 |
| 0010 | `privacy.consent_step_view`, `privacy.consent_receipt`, `privacy.consent_event`, `privacy.data_subject_request`, view `v_consent_current` | 0007, 0008, 0005 |
| 0011 | `assessment.assessment`, `assessment_session`, `assessment_part`, `module_progress`, `answer`, `answer_option`, `score` | 0009 |
| 0012 | `checkin.checkin`, `checkin.answer`, `checkin.answer_option` | 0009 |
| 0013 | `content.delivery`, `experiment.experiment`, `experiment.daily_log` | 0009 |
| 0014 | `safety.safety_event`, `safety.referral`, `safety.care_access_grant` | 0011, 0012 |
| 0015 | `insights.computation_run`, `insights.aggregate_indicator`, view `v_company_indicator` | 0006 |
| 0016 | `integration.idempotency_key`, `outbox_event`, `consumer_cursor`, `ai_interaction` | 0008 |
| 0017 | `audit.audit_event`, `audit.access_event`, `audit.analytics_event` | 0009 |

Os ciclos de referência (convite ↔ participante e sessão web ↔ link de formulário) são resolvidos com FKs criadas por `ALTER TABLE … ADD CONSTRAINT` na revisão do alvo. Nenhuma tabela fica sem RLS entre revisões. Como não há banco em produção, as revisões 0001 a 0017 substituem a numeração da 0.1.0 sem migração de dados.

Regras: cada revisão cria tabela **já** com RLS, políticas, grants e triggers (nunca tabela sem RLS em revisão intermediária), com uma revisão por módulo, sem autogenerate cego e com nomes de constraints determinísticos (`pk_`, `fk_`, `uq_`, `ck_`, `ix_`) via naming convention do SQLAlchemy.

### 17.2 Seeds idempotentes

| Seed | Quando | Mecanismo |
|---|---|---|
| Lookups técnicos (`iam.role`, `org.company_size`, `org.activity_sector` com os 10 setores do PRD §6.2, `org.communication_channel`) | migration de dados na revisão do módulo | `INSERT … ON CONFLICT (code) DO UPDATE` só de `label/ordinal/active` |
| `privacy.purpose` (`TERMS`, `VOLUNTARINESS`, `WHATSAPP_CONTACT`) | após validação jurídica das bases legais (D8 da revisão V2) | idem, com `active=false` até aprovação. O quarto aceite só após CONF-22 |
| Termo de Consentimento (8 etapas) e Termo de Compromisso (8 cláusulas) | após aprovação de Produto e Jurídico (CONF-22, OQ-PROD-08, OQ-LGPD-18) | versão `DRAFT` com `body_sha256` e `parameters` → publicação. Mesmo hash = no-op |
| Catálogo T0 v9 (`SCAN_T0` 9.0 e `ESS` 1.0, `POSTGRESQL_DESIGN.md` §18) | **somente após aprovação científica** e decisão de CONF-24, CONF-26, CONF-29 e CONF-33. A ESS também depende da licença (OQ-SCI-01) | como os demais catálogos científicos. Itens pendentes não entram na versão publicada |
| Catálogos científicos (Scan, ESS, check-ins, conteúdos, regras de safety, indicadores) | **somente após aprovação científica** registrada | arquivo versionado (YAML/JSON) com `content_sha256`. O comando de carga cria versão `DRAFT` → publica. Reexecução com mesmo hash = no-op, e hash diferente com versão publicada = erro (força nova versão). Datas fixas, nunca `CURRENT_DATE` (SQL-M04) |
| Fixtures sintéticas | só dev/CI, nunca em produção (guarda por variável de ambiente + verificação de `current_database()`) | factories determinísticas (seed fixa), prefixo `SYNTH` |

### 17.3 Verificação pós-migration (plano do script `scripts/db/verify_schema`)

Consulta o catálogo do PostgreSQL e falha se: (1) tabela com coluna `tenant_id` sem `relrowsecurity` e `relforcerowsecurity` ou sem política, (2) FK com `confdeltype = 'c'` (cascade) fora da allowlist, (3) `integra_app` com `rolbypassrls`/`rolsuper`, (4) tabela sem PK, (5) coluna `timestamp without time zone` ou `json`, (6) tabela pai referenciada por FK tenant sem `UNIQUE (id, tenant_id)`, (7) grant fora da matriz (UPDATE/DELETE em append-only, qualquer grant de `integra_app` em `identity`/`safety`), (8) tabelas append-only sem trigger `forbid_mutation`, (9) função `SECURITY DEFINER` sem `search_path` fixo, (10) objeto no schema `public`, (11) tipo `ENUM` criado em qualquer schema (SQL2-01), (12) campanha cujo `compliance_status` diverge de `org.v_commitment_current` ou (13) linha de `insights.*` com `k_applied <> 10`. Substitui o bloco SELECT do DDL MySQL (SQL-B05). Executado no CI, após cada deploy e após cada restore.

### 17.4 Backup e restore

- Diário: `pg_dump -Fc` como `integra_backup` → `age` (chave pública no servidor, privada fora da VM) → destino externo (OQ-DB-11), com retenção da cópia conforme OQ-LGPD-04.
- Globais (papéis, sem senhas) versionados no repositório, não no dump.
- Restore mensal automatizado: container PG18 efêmero → criação de papéis → `pg_restore` → verificador §17.3 → contagens por tabela comparadas ao manifesto do dump → descarte. Resultado registrado (métrica "último restore").
- Antes de cada migration em produção: dump extra.

### 17.5 Docker Compose (dev)

Serviço `integra-db`: `postgres:18` por digest, volume nomeado, porta só em `127.0.0.1` (dev) e **nenhuma** em produção, healthcheck `pg_isready`, `POSTGRES_PASSWORD_FILE` via secret, scripts de init criam papéis e banco `integra`, arquivo de configuração com os parâmetros de §8/§16 e limites `mem_limit` 768 MB. Serviços `integra-api`/`integra-jobs` dependem de `integra-db` saudável e rodam `alembic upgrade head` em job separado (não no start da API).

### 17.6 Scripts de bootstrap (descritos, não escritos)

| Script | Função |
|---|---|
| `scripts/infra/check_environment.sh` | somente leitura: verifica Docker/Compose, versão, portas livres, existência dos secrets necessários (sem imprimir valores), espaço em disco, imagem `postgres:18`. Sai ≠ 0 com lista do que falta |
| `scripts/infra/bootstrap_dev.sh` | idempotente: gera secrets aleatórios de dev se ausentes (arquivos 0400 fora do Git), sobe `integra-db`, aguarda saúde, cria papéis, roda migrations, verificador e fixtures sintéticas. Nunca roda em host com `INTEGRA_ENV=production` e nunca apaga volumes sem flag explícita |

## 18. Questões em aberto

Existentes que afetam este TDD: OQ-LGPD-04 (retenção), OQ-LGPD-06 (IP/UA), OQ-LGPD-07 (revogação → anonimizar/eliminar), OQ-LGPD-18 (assinatura eletrônica do compromisso), OQ-LGPD-19 (retenção de CPF e telefone), OQ-LGPD-20 (gênero e menores), OQ-SCI-01..09 (catálogos, Epworth, gatilhos do T0), OQ-PROD-04 (pessoa em 2 empresas), OQ-PROD-06 (convites e setor), OQ-PROD-07 (prazo do rascunho do cadastro), OQ-PROD-08 (versão do Termo), OQ-PROD-09 (revisão do cadastro), OQ-PROD-10 (escopo extra do V2), OQ-INF-03/05/07, OQ-GOV-01. Conflitos: CONF-22 a CONF-36.

Encerradas pelo PRD 2.1 a 2.3 e refletidas na 0.2.0: OQ-LGPD-03 (CPF identifica o aceite), OQ-PRIV-01 (n ≥ 10 fixo), OQ-LGPD-05 e OQ-PROD-03 (substituídas por CONF-26 e CONF-25). A OQ-DB-06 é respondida pelo PRD 2.3 §6.2 (soma igual ao total, com bloqueio de avanço), e o registro em `OPEN_QUESTIONS.md` precisa ser atualizado.

Novas (propostas para `OPEN_QUESTIONS.md`):

| ID | Questão | Hipótese de trabalho | Responsável | Bloqueia |
|---|---|---|---|---|
| OQ-DB-01 | Aprovar papéis adicionais `integra_identity`, `integra_safety`, `integra_backup` além dos 3 do ADR-0003 | Sim; ADR-0003 atualizado | Tech Lead | 0001 |
| OQ-DB-02 | Telefone com matrícula ativa em > 1 tenant: como resolver? | Função retorna "não resolvido" (indistinguível de inexistente) e audita; depende OQ-PROD-04 | Produto + Jurídico | 0005 |
| OQ-DB-03 | UUIDv7 em IDs internos diverge de "UUID aleatório" (TDD-000 §4.6) | v7 interno, v4 exposto/identidade | Tech Lead | Não |
| OQ-DB-04 | Casos de uso que exigem escopo `platform` (leitura cross-tenant) | só `org.company`, `campaign.campaign`, outbox, auditoria | Tech Lead + DPO | TDD-003 |
| OQ-DB-05 | "Mito" é nível de evidência ou formato de conteúdo? (CA-4.1.3 × SQL-A10) | `evidence_level` ∈ {EVIDENCE, HYPOTHESIS, NOT_YET_KNOWN}; "Mito × Evidência" = `content_item.kind = MYTH_FACT` | Científico | Seed de conteúdo |
| OQ-DB-06 | Soma dos setores: igual ao total (protótipo) ou ≤ total (SQL)? | Respondida pelo PRD 2.3 §6.2: igual ao total, verificada por constraint trigger diferido. Divergência só no rascunho | Produto | Não |
| OQ-DB-07 | Retenção técnica: idempotência e outbox consumida | 24 h / 30 dias | Tech Lead + DPO | Não |
| OQ-DB-08 | Setor do participante para agregados quando muda no ciclo | setor congelado na matrícula | Produto + Privacidade | Insights |
| OQ-DB-09 | Guardar `n` exato no agregado (sem grant para empresa) para auditoria do cálculo? | Sim, sem grant para `integra_readonly_agg` | Privacidade | Não |
| OQ-DB-10 | Manter campos de texto livre ("Outros" de Q22 no T0 v9, comentários de experimento)? | Manter com limite de 500 caracteres, fora de agregados/LLM (CONF-31) | Científico + Jurídico | Seed |
| OQ-DB-11 | Destino externo do backup e custódia das chaves (age, KEK, HMAC) | bucket externo cifrado; chaves com 2 custodiantes | TI + Gestão | Produção |

## 19. Roadmap

| Marco | Entrega | Condição |
|---|---|---|
| M-DB-0 | Este TDD + 3 documentos de banco `APPROVED` | revisão humana; OQ-DB-01/02 respondidas |
| M-DB-1 | D0–D4: fundação, IAM, org, catálogos vazios, participante/cofre | — |
| M-DB-2 | D5–D7: runtime de consentimento, avaliações, check-ins, integration | habilita F6 (sandbox do bot) |
| M-DB-3 | D8–D9: seeds, testes, backup/restore | habilita F8 |
| M-DB-4 | Seeds de catálogo científico (T0 v9, ESS, check-ins) e dos dois Termos | aprovação OQ-SCI-*, CONF-22, CONF-24, CONF-26, CONF-29, CONF-33 |

## 20. Aprovações

| Papel | Nome | Status | Data |
|---|---|---|---|
| Tech Lead | TBD | Pendente | — |
| DPO/Jurídico | TBD | Pendente | — |
| Responsável científico | TBD | Pendente | — |
| Gestão INTEGRA (produto) | TBD | Pendente | — |

Critérios: OQ-DB-01, OQ-DB-02 respondidas. Matriz de grants revisada por segurança. Conferência de que todos os SQL-C*/A* e SQL2-01 a SQL2-21 estão cobertos.

## Checklist de validação (skill)
Obrigatórias 7/7 ✔ · Críticas: Segurança ✔, Testes ✔, Monitoramento ✔, Rollback ✔ · Sugeridas (12–20) ✔ · Pendências: revisores nominais (TBD), respostas OQ-DB-*.
