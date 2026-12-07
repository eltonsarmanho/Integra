# Inventário de Dados do INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Fontes | PROTOTYPES_REVIEW §1.2/§2.2, SQL_DER_REVIEW, PRD §4–6, TDD-003 |
| Responsável técnico | Tech Lead (TBD, OQ-GOV-01) · Validação: DPO/Jurídico |

> **Base legal:** toda coluna "Base legal" é **hipótese sugerida, a validar pelo controlador/DPO** (OQ-LGPD-01/02). Medidas técnicas não demonstram conformidade por si sós. Os valores de retenção são os do `RETENTION_AND_DELETION.md` (**proposta**). Os exemplos são sempre sintéticos.

**Legenda de categoria:** ID = identificador direto · P = pessoal · S = sensível-saúde · E = empresarial · T = técnico.
**Titulares:** COL = colaborador participante · REP = representante/contato da empresa · ADM = usuário do painel · — = pessoa jurídica.
**Acesso:** papéis de `docs/security/ACCESS_CONTROL_MATRIX.md` (ADMIN, CIENT, ASSIST, EMPRESA, SVC_WA, OPS, COL).

## 1. Empresa contratante (protótipo 1, Organizations)

| Campo | Finalidade | Cat. | Titular | Fonte | Fluxo | Base legal (sugestão, a validar) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|---|
| CNPJ, razão social, nome fantasia, setor de atuação, porte | Identificar a contratante, contrato | E | — | Formulário admin/empresa, lookup CNPJ (provedor a definir) | Painel → API → `org.company` | Não é dado pessoal (PJ). MEI pode identificar pessoa natural → execução de contrato (art. 7º, V) | ADMIN, EMPRESA (próprio tenant) | DB, backups | Contrato + 5 anos | Eliminação |
| Site, telefone institucional, endereço da sede | Contato institucional | E | — | Formulário | idem | idem | ADMIN, EMPRESA | DB | Contrato + 5 anos | Eliminação |
| Logo (PNG re-encodado, hash, dimensões) | Comunicações do projeto | E | — | Upload | Painel → API → storage privado | Autorização de uso de marca (aceite opcional, PROT-C-05) | ADMIN, EMPRESA, bot (URL assinada temporária, se usada) | Storage privado | Até revogação do aceite ou fim do contrato | Eliminação do objeto |
| Total de colaboradores, setores (nome, quantidade) | Dimensionar piloto e recortes agregados | E | — | Formulário | `org.sector` | Execução de contrato | ADMIN, EMPRESA, job de agregados | DB | Contrato + 5 anos | Eliminação |
| Programa de bem-estar (s/n, nome), restrição de WhatsApp (s/n, descrição), canais internos, início/duração do piloto | Planejar piloto | E | — | Formulário | `org.pilot_context` | Execução de contrato | ADMIN, EMPRESA | DB | Contrato + 5 anos | Eliminação |
| Responsável pelo piloto: nome, cargo, e-mail, telefone | Contato operacional | ID/P | REP | Formulário | `org.contact` | Execução de contrato / legítimo interesse (art. 7º, V/IX) | ADMIN, EMPRESA (próprio) | DB | Contrato + 2 anos | Eliminação |
| Encarregado (DPO) da empresa: nome, e-mail | Contato de privacidade entre controladores/partes | ID/P | REP | Formulário | `org.contact` | Execução de contrato / obrigação legal | ADMIN, EMPRESA | DB | Contrato + 2 anos | Eliminação |
| Contato de TI (`tiNome`, `tiEmail`) | Sem UI no protótipo | ID/P | REP | — | — | — | — | — | **Não coletar** até haver finalidade (PROT-C-10) | — |
| Aceites contratuais (código do termo, versão, aceito_em, aceito_por = usuário) | Prova de aceite contratual | T | REP/ADM | Painel | `org.contract_acceptance` (append-only) | Execução de contrato | ADMIN | DB | Contrato + 5 anos | Eliminação |
| IP/user-agent no aceite | Prova reforçada | T/P | REP | Requisição | — | — | — | — | **Não guardar** por padrão (OQ-LGPD-06) | — |

## 2. Participante: identidade e matrícula (Participants / cofre)

| Campo | Finalidade | Cat. | Titular | Fonte | Fluxo | Base legal (sugestão) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|---|
| Telefone E.164 (cifrado AEAD) | Convite e contato WhatsApp | ID | COL | Lista da empresa por canal seguro (OQ-PROD-02) | Upload admin → cofre | Fase de convite: legítimo interesse/contrato da empresa (a validar). Após adesão: consentimento | Módulo Identity (papel `integra_identity`), ASSIST com grant + `assist.contact` | `identity.*`, bot (já possui o número) | Ciclo + 90 dias, ou até eliminação | Eliminação + crypto-shredding da DEK |
| `phone_lookup_hmac` + versão | Resolver participante sem decifrar | ID (pseudônimo com chave) | COL | Derivado | cofre | idem | Módulo Identity | `identity.*` | Igual ao telefone | Eliminação |
| HMAC de supressão (recusa/saída) | Não reabordar quem recusou | ID (pseudônimo) | COL | Derivado | `privacy.suppression` | Legítimo interesse / exercício de direitos (a validar, OQ-LGPD-13) | Módulo Privacy | DB | Duração do contrato com a empresa | Eliminação |
| Apelido (opcional) | Personalizar mensagens | P | COL | Titular via bot | cofre | Consentimento | Identity, bot | `identity.*` | Igual ao telefone | Eliminação |
| CPF | — | ID | COL | — | — | — | — | — | **Não coletar** (OQ-LGPD-03) | — |
| `participant_id` (UUID) | Chave interna | P (pseudônimo) | COL | Gerado | todos os módulos | — (acessório) | Módulos internos | DB | Até anonimização | Desvinculação/eliminação |
| `participant_ref` | Identificador opaco para o bot | P (pseudônimo) | COL | Gerado | API → bot | — | SVC_WA | DB, bot | Igual ao telefone | Eliminação do mapeamento |
| Tenant, campanha, setor, estado da matrícula (convidado/ativo/pausado/saiu) | Operar a jornada e gerar recortes agregados | P | COL | Admin/bot | `campaign.enrollment` | Consentimento / execução de programa | ADMIN (sem respostas), SVC_WA (estado mínimo) | DB | Ciclo + 12 meses | Anonimização/eliminação |
| Autodeclaração ≥ 18 anos (booleano) | Elegibilidade | P | COL | Bot, antes do aviso | Privacy | Obrigação/proteção (art. 14, a validar) | Privacy | DB | Igual à matrícula | Eliminação |
| Preferências: timezone, janela de sono, desaceleração, lembretes on/off, pausa | Respeitar rotina (US1.2) | P | COL | Bot | `participant.preferences` | Consentimento | SVC_WA, jobs | DB | Ciclo + 90 dias | Eliminação |
| Turno de trabalho | Contexto ocupacional e recortes | P | COL | Scan | Assessments | Consentimento | CIENT (agregado), job agregados | DB | Igual às respostas | Anonimização/eliminação |

## 3. Participante: consentimento e privacidade

| Campo | Finalidade | Cat. | Titular | Fonte | Fluxo | Base legal (sugestão) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|---|
| Evento de consentimento (finalidade, ação, versão do aviso + hash, canal, origem, timestamp, `evidence_ref`) | Provar manifestação e gerir gate | T/P | COL | Bot | API → `privacy.consent_event` (append-only) | Obrigação de demonstrar consentimento / exercício regular de direitos (a validar) | Privacy, ADMIN (metadados), DPO | DB, backups | Fim do tratamento + 5 anos | Eliminação |
| Avisos versionados (texto, hash, vigência) | Transparência | T | — | CIENT/DPO | `privacy.notice` | — | Todos (público) | DB | Permanente enquanto referenciados | — |
| Pedidos de titular (tipo, estado, prazos, resposta enviada, sem conteúdo de saúde) | Atender art. 18 e provar atendimento | T/P | COL | Bot/e-mail | `privacy.dsr_request` | Obrigação legal | ADMIN (`privacy.dsr.manage`), DPO | DB | 5 anos após conclusão | Eliminação |
| Ledger de eliminação (`participant_id`, data) | Reaplicar eliminações após restore | T | COL | Job | `privacy.erasure_ledger` | Obrigação legal | OPS (restore), job | DB | Até expirar o backup mais antigo + 30 dias | Eliminação |

## 4. Participante: dados de saúde e hábitos (pseudonimizados por `participant_id`)

| Dado | Finalidade | Cat. | Fonte | Fluxo | Base legal (sugestão) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|
| Scan T0/T1: horários de sono (dia útil/fim de semana), latência, despertares, qualidade, recuperação, humor, concentração, cafeína, telas, ambiente, preocupações, ronco/pausas respiratórias | Devolutiva individual, regras de personalização/safety e agregados | S | Bot (respostas estruturadas) | API → `assessment.*` | Consentimento específico (art. 11, I), OQ-LGPD-02 | Próprio titular (via bot), jobs de insight/agregado, CIENT só microdados autorizados, ASSIST só itens do gatilho | DB, backups | Ciclo + 12 meses → anonimizar ou eliminar | Anonimização/eliminação |
| Epworth (8 itens 0–3, escore 0–24) | Sonolência habitual (US2.2) | S | Bot | `assessment.*` | idem | idem | DB | idem | idem |
| Diagnóstico prévio, medicações, gênero, texto livre "outros" | — | S | — | — | — | — | — | **Não coletar** (OQ-SCI-03) | — |
| Check-in matinal (horas, qualidade, recuperação, humor, `data_referencia`) | Acompanhamento diário | S | Bot | `checkin.*` | idem | Titular, jobs | DB | idem | idem |
| Check-in diurno (energia, fadiga, concentração, função) | idem | S | Bot | `checkin.*` | idem | idem | DB | idem | idem |
| Check-in noturno (cafeína, tela, desaceleração) | idem | S/P | Bot | `checkin.*` | idem | idem | DB | idem | idem |
| Experimentos 7 dias (estratégia, meta, registros S/P/N, avaliação final, comentário) | Experimento comportamental | S/P | Bot | `experiment.*` | idem | Titular, jobs | DB | idem | idem |
| Comentário livre do experimento | Avaliação qualitativa | S (texto livre) | Bot | `experiment.*` | idem | Titular, CIENT só agregado/autorizado | DB | Proposta: **não coletar** texto livre no MVP ou limitar a 280 caracteres com aviso | Eliminação |
| Insights individuais (panorama, associações) | Devolutiva | S (derivado) | Job | `insights.*` | idem | Titular (via bot) | DB | Recalculável, 90 dias | Eliminação |
| Eventos de safety (regra, gravidade, orientação enviada, estado do encaminhamento) | Segurança do participante (US8.1) | S | Regras sobre respostas | `safety.*` (acesso restrito) | Consentimento / tutela da saúde (a validar, OQ-LGPD-12) | ASSIST com grant, CIENT (regras, agregados) | DB | 5 anos (proposta, a validar) | Eliminação |
| Grants e justificativas de acesso assistencial | Responsabilização | T/P | ASSIST | `safety.access_grant` | Obrigação/legítimo interesse (a validar) | DPO, auditoria | DB | 5 anos | Eliminação |
| Registro de interação IA (tipo, regra, resultado, sem texto) | US8.2 | T/P | Bot | `integration.interaction_log` | Consentimento/legítimo interesse (a validar) | CIENT (agregado), ADMIN (operacional) | DB | 12 meses | Eliminação |
| Quiz/palestra (educação, PRD US7.1) | Indicador de educação | P | **não modelado** (lacuna) | — | — | — | — | Definir antes de coletar | — |

## 5. Dados agregados e analytics

| Dado | Finalidade | Cat. | Fluxo | Base legal (sugestão) | Quem acessa | Retenção (proposta) | Observação |
|---|---|---|---|---|---|---|---|
| Indicadores publicados (snapshot por período, n arredondado, células suprimidas) | Painel corporativo (US7.1) | Protegido, **não** presumir anônimo (OQ-LGPD-11) | Job → `insights.published_*` | Depende de OQ-LGPD-11 | EMPRESA (próprio tenant), ADMIN, CIENT | Contrato + 5 anos | ADR-0009 |
| Eventos de analytics (scan_started, checkin_completed, …) | Métricas de produto (RNF-07) | P (pseudônimo) | Outbox → tabela de eventos | Legítimo interesse / consentimento (a validar) | ADMIN (agregado) | 12 meses, depois agregação | Sem conteúdo de resposta |

## 6. Usuários do painel e serviços

| Dado | Finalidade | Cat. | Titular | Quem acessa | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|
| Nome, e-mail, papel, escopo, registro profissional (ASSIST) | Autenticar/autorizar | ID/P | ADM | ADMIN | Vigência + 2 anos | Eliminação/desativação |
| Hash Argon2id, segredo TOTP (cifrado), códigos de recuperação (hash) | Autenticação | T (credencial) | ADM | Ninguém em claro | Até troca/desativação | Eliminação imediata na desativação |
| Sessões (hash do ID, criação, último uso, IP, user-agent) | Segurança de sessão | T/P | ADM | OPS (agregado), segurança | 30 dias após expiração | Eliminação |
| Clients de serviço (client_id, hash do segredo, scopes, validade) | Autenticar bot | T | — | ADMIN | Vigência + 1 ano (metadados) | Eliminação do hash na revogação |

## 7. Dados técnicos, logs e backups

| Dado | Conteúdo permitido | Proibido | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|
| Trilha de auditoria | quem/quando/ação/recurso (UUID)/resultado/correlation-id | respostas, telefone, justificativa clínica | ADMIN (auditor), DPO | `audit.*` + âncora externa | 5 anos | Expurgo por partição |
| Logs de aplicação (JSON) | rota, status, latência, correlation-id, client_id, papel | PII, saúde, payloads, tokens | OPS | stdout → coletor local | 30 dias | Rotação |
| Log de segurança (login, bloqueio, IP do admin) | eventos de autenticação | senhas, códigos TOTP | Segurança/OPS | DB/arquivo | 90 dias | Eliminação |
| Métricas | contadores/histogramas sem labels pessoais | IDs de participante como label | OPS | Prometheus/local | 90 dias | Rotação |
| Idempotency keys + hash do corpo | Deduplicação | corpo em claro | Sistema | DB | 24 h (+7 dias purge) | Eliminação |
| Outbox | eventos de domínio com IDs | conteúdo de respostas | Sistema, SVC_WA (polling) | DB | 30 dias após entrega | Eliminação |
| Backups `pg_dump` cifrados (`age`) | Cópia de todo o banco (inclui cofre cifrado) | chaves KEK/HMAC | OPS (restore com custódia dupla) | Destino externo (OQ-SEC-05) | 7 diários + 4 semanais + 3 mensais (≈ 90 dias) | Expiração + eliminação no destino |
| Segredos (KEK, HMAC, JWT, DB) | — | — | OPS (2 custodiantes) | Docker secrets + escrow offline | Vigência + período de transição | Destruição documentada |

## 8. Fluxo resumido

```mermaid
flowchart LR
  EMP[Empresa: lista de telefones] -->|canal seguro| ADM[Admin] --> VAULT[(identity: cifrado + HMAC)]
  COL[Colaborador] --> WA[WhatsApp/Meta] --> BOT[Bot 2º dev] -->|participant_ref + respostas estruturadas| API
  API --> PRIV[(privacy: consent_event)]
  API --> HEALTH[(assessment/checkin/experiment: pseudonimizados)]
  HEALTH --> JOB[Job agregados] --> PUB[(insights.published)] --> EMPV[Painel Empresa]
  HEALTH --> SAF[(safety)] --> ASSIST[Profissional assistencial c/ grant]
  API -.backup age.-> BK[(Destino externo)]
```

Terceiros/operadores potenciais (a confirmar no ROPA): provedor da VM, provedor WhatsApp (Meta/BSP), hospedagem do bot, eventual provedor de LLM do bot, provedor de lookup de CNPJ, destino de backup, provedor de e-mail transacional.
