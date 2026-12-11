# Inventário de Dados do INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW · Data: 2026-12-11 |
| Fontes | PRD 2.3 (`Doc/Rascunho/V2/Requisitos.md` §6.1, §6.4, §8, §9 e §10), V2_DELTA_REVIEW, PROTOTYPES_REVIEW, SQL_DER_REVIEW, TDD-003, ADR-0006, ADR-0009 a ADR-0012 |
| Papéis LGPD | Empresa contratante: **controladora**. Morpheus IA Serviços e Produtos de Tecnologia Ltda: **operadora**. Encarregado (DPO): o indicado pela controladora no cadastro. Canal de privacidade da operadora: contato@morpheus.com.br (PRD 2.3 §6.1, etapa 2, decisão D2) |
| Responsável técnico | Tech Lead (TBD, OQ-GOV-01) · Validação: DPO da controladora e jurídico |

> **Bases legais.** As bases da coluna "Base legal" seguem as finalidades do PRD 2.3 (§6.1, etapa 4): consentimento específico e destacado (art. 11, I) para avaliação, check-ins, quizzes, experimentos e devolutivas, dados anonimizados (art. 12) e obrigação legal (art. 11, II, a) para os indicadores agregados do PGR (NR-1), e obrigação legal e exercício regular de direitos (art. 11, II, a e d) para auditoria, logs e segurança. O enquadramento de cada linha é **proposta da engenharia** e depende de validação jurídica (OQ-LGPD-02, OQ-LGPD-10, OQ-LGPD-11). Medidas técnicas não demonstram conformidade por si sós. Os prazos vêm de `RETENTION_AND_DELETION.md` (proposta). Os exemplos são sempre sintéticos.

**Legenda de categoria:** ID = identificador direto · P = pessoal · S = sensível (saúde) · E = empresarial · T = técnico.
**Titulares:** COL = colaborador participante · REP = representante da empresa (responsável pelo piloto, signatário, DPO) · ADM = usuário do painel · — = pessoa jurídica.
**Acesso:** papéis de `docs/security/ACCESS_CONTROL_MATRIX.md` (COL, EMPRESA, ADMIN, CIENT, SVC_WA, OPS e ASSIST, este desativado por feature flag, CONF-27).

## 1. Empresa contratante (cadastro em 5 etapas, Organizations)

| Campo | Finalidade | Cat. | Titular | Fonte | Fluxo | Base legal (proposta) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|---|
| Token do link de cadastro (somente o hash SHA-256), prazo, estado | Autorizar o preenchimento do cadastro | T | REP | Emitido pelo admin INTEGRA | `org.registration_invite` | Execução de contrato (art. 7º, V) | ADMIN | DB | Expiração + 30 dias | Eliminação |
| Rascunho do cadastro (etapas 1 a 4) | Retomar o preenchimento | E, P | REP | Formulário web | `/onboarding/company/*` → `org.registration_draft` | Execução de contrato | Sessão de cadastro, ADMIN | DB | Prazo proposto de 30 dias (CONF-34, OQ-PROD-07) | Eliminação |
| CNPJ, razão social, nome fantasia, setor de atuação, porte | Identificar a contratante e o contrato | E | — | Formulário, consulta assistida de CNPJ (provedor a definir) | `org.company` | Não é dado pessoal (PJ). Se for MEI, execução de contrato (art. 7º, V) | ADMIN, EMPRESA (próprio tenant) | DB, backups | Contrato + 5 anos | Eliminação |
| Site, telefone institucional, endereço da sede | Contato institucional | E | — | Formulário | idem | idem | ADMIN, EMPRESA | DB | Contrato + 5 anos | Eliminação |
| Logo (PNG 1:1, mínimo 512×512, recodificado, com hash e dimensões) | Comunicações do projeto | E | — | Upload | `/onboarding/company/logo` → storage privado | Autorização de uso de marca (aceite `brand_use`) | ADMIN, EMPRESA, bot (URL assinada temporária, se usada) | Storage privado | Até revogação do aceite ou fim do contrato | Eliminação do objeto |
| Total de colaboradores, setores (nome, quantidade maior que zero, soma conferida) | Dimensionar o piloto e definir o único eixo de recorte agregado | E | — | Formulário | `org.sector` | Execução de contrato | ADMIN, EMPRESA, job de agregados | DB | Contrato + 5 anos | Eliminação |
| Programa de bem-estar, restrição de WhatsApp, canais internos, início e duração do piloto | Planejar o piloto | E | — | Formulário | `org.company`, `campaign.campaign` | Execução de contrato | ADMIN, EMPRESA | DB | Contrato + 5 anos | Eliminação |
| Responsável pelo piloto: nome, cargo, e-mail, telefone | Contato operacional e signatário do Termo de Compromisso | ID/P | REP | Formulário | `org.contact` | Execução de contrato e legítimo interesse (art. 7º, V e IX) | ADMIN, EMPRESA (próprio) | DB | Contrato + 2 anos | Eliminação |
| Encarregado (DPO) da controladora: nome, e-mail | Canal de privacidade da controladora e destinatário dos relatórios de auditoria (cláusula 6 do compromisso) | ID/P | REP | Formulário | `org.company` | Obrigação legal (art. 41) e execução de contrato | ADMIN, EMPRESA | DB | Contrato + 2 anos | Eliminação |
| Contato de TI (`tiNome`, `tiEmail`) | Sem finalidade definida | ID/P | REP | — | — | — | — | — | **Não coletar** até haver finalidade (PROT-C-10) | — |
| Aceites do cadastro (`data_processing`, `brand_use`, `employee_communication`), com versão, data e hora e signatário | Prova de aceite contratual | T | REP | Formulário | `org.contract_acceptance` (append-only) | Execução de contrato | ADMIN | DB | Contrato + 5 anos | Eliminação |
| Assinatura do Termo de Compromisso de Vedação de Acesso Individual (versão e hash do texto, campanha, signatário, data e hora, estado SIGNED, DECLINED, SUSPENDED ou RESCINDED, motivo) | Gate da campanha e do painel e prova da obrigação contratual (ADR-0012) | T/P | REP | Etapa 5 do cadastro, ações do admin | `org.commitment_signature_event` (append-only) | Execução de contrato e exercício regular de direitos (art. 7º, V e VI). A validade da assinatura eletrônica simples está em OQ-LGPD-18 | ADMIN, EMPRESA (próprio), DPO | DB, backups | Enquanto houver dados sob guarda (cláusula 8) + 5 anos [PROPOSTA] | Eliminação |
| IP e user-agent no aceite | Prova reforçada | T/P | REP | Requisição | — | — | — | — | **Não guardar** por padrão (OQ-LGPD-06) | — |

## 2. Participante: identidade, convite e matrícula (Participants, cofre e Campaigns)

| Campo | Finalidade | Cat. | Titular | Fonte | Fluxo | Base legal (proposta) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|---|
| Convite individual (hash do token, campanha, setor, canal, prazo, estado) | Dar acesso ao Termo e ao T0 e vincular o participante ao setor (CONF-28, OQ-PROD-06) | T/P | COL | Gerado pelo admin INTEGRA por setor e distribuído pela empresa | `campaign.invite` | Execução de contrato com a controladora | ADMIN (sem saber quem aceitou). EMPRESA recebe o lote, mas não vê o estado individual | DB | Não aceitos: 30 dias após o fim da janela de adesão | Eliminação |
| Link de uso único para T1 e retomada (hash, finalidade, prazo de 24 h, estado) | Reavaliação e retomada (ADR-0011) | T/P | COL | Pedido do bot (`form-links`) | `campaign.form_link` | Consentimento (art. 11, I), acessório | SVC_WA (recebe a URL para enviar) | DB, bot (em trânsito) | Expiração + 30 dias | Eliminação |
| Sessão do participante (cookie `__Host-integra_part`, finalidade, criação, último uso) | Manter o acesso restrito à finalidade do link | T/P | COL | Troca do token | `/participant/sessions` | Acessória às operações | Sistema | DB | 30 dias após expiração | Eliminação |
| **CPF** (cifrado com AES-256-GCM, DEK por registro e KEK fora do banco) | Identificar o titular no aceite do Termo, deduplicar na campanha e confirmar a retomada (ADR-0006, ADR-0011) | ID | COL | Etapa 8 do Termo | Web → API → `identity.participant_identity` | Comprovação do consentimento e exercício regular de direitos (art. 7º, II e VI, proposta). Validação jurídica e prazo em OQ-LGPD-19 | Módulo Identity (papel `integra_identity`). Exibido só mascarado (`***.999.999-**`) no comprovante e em relatórios | `identity.*` | Ciclo + prazo do RIPD (OQ-LGPD-19) | Eliminação e crypto-shredding da DEK |
| `cpf_lookup_hmac` e `hmac_key_version` (unicidade por tenant) | Localizar sem decifrar | ID (pseudônimo com chave) | COL | Derivado | Cofre | idem | Módulo Identity | `identity.*` | Igual ao CPF | Eliminação |
| Telefone celular E.164 (cifrado) | Contato pelo WhatsApp depois do opt-in | ID | COL | Módulo 0 do T0 (fonte única proposta em CONF-23) | Web → API → cofre | Consentimento (aceite `whatsapp_contact`) | Módulo Identity. Exibido mascarado (`**99-**99`). Bot já conhece o número | `identity.*`, bot | Ciclo + prazo do RIPD (OQ-LGPD-19) | Eliminação e crypto-shredding |
| `phone_lookup_hmac` e versão | Resolver o participante do bot sem decifrar | ID (pseudônimo com chave) | COL | Derivado | Cofre | idem | Módulo Identity | `identity.*` | Igual ao telefone | Eliminação |
| HMAC de supressão (recusa ou saída) | Não reabordar quem recusou ou saiu | ID (pseudônimo) | COL | Derivado | `privacy.suppression` | Exercício regular de direitos (proposta, OQ-LGPD-13 e OQ-LGPD-19) | Módulo Privacy | DB | Fim do contrato com a empresa | Eliminação |
| Nome e apelido | — | ID | COL | — | — | — | — | — | **Não coletar** (PRD 2.1, OQ-LGPD-17 resolvida) | — |
| `participant_id` (UUID) | Chave interna | P (pseudônimo) | COL | Gerado | Todos os módulos | Acessória | Módulos internos | DB | Até anonimização | Desvinculação ou eliminação |
| `participant_ref` | Identificador opaco para o bot | P (pseudônimo) | COL | Gerado | API → bot | Acessória | SVC_WA | DB, bot | Igual ao telefone | Eliminação do mapeamento |
| Tenant, campanha, setor (FK composta obrigatória), estado da matrícula (convidado, ativo, pausado, saiu) | Operar a jornada e gerar o recorte agregado por setor | P | COL | Convite e eventos | `participant.participant`, `campaign.enrollment` | Consentimento (art. 11, I) e execução do programa | ADMIN (sem respostas), SVC_WA (estado mínimo) | DB | Ciclo + 12 meses | Anonimização ou eliminação |
| Faixa etária (Q02, sem data de nascimento) | Contexto e elegibilidade. A faixa "Menos de 18 anos" encerra o formulário sem gravar respostas (proposta de CONF-26) | P | COL | Módulo 0 do T0 | `participant.participant` | Consentimento (art. 11, I) | Job de agregados (só como quase-identificador controlado) | DB | Igual às respostas | Anonimização ou eliminação |
| Turno (Q05) | Contexto ocupacional e suporte a trabalho noturno (opções em revisão, CONF-29) | P | COL | Módulo 0 do T0 | `participant.participant` | Consentimento | CIENT (agregado), job de agregados | DB | Igual às respostas | Anonimização ou eliminação |
| Gênero (Q01) | Pendente | P | COL | T0 | — | — | — | — | **Item desabilitado no catálogo** até decisão (CONF-24, OQ-LGPD-20) | — |
| Preferências: fuso, janela preferida (Q06, "Indiferente" exclusivo), lembretes, desaceleração, pausa | Respeitar a rotina (US1.2) | P | COL | Módulo 0 do T0 e bot | `participant.preferences` | Consentimento | SVC_WA, jobs | DB | Ciclo + 90 dias | Eliminação |

## 3. Participante: consentimento, direitos e transparência

| Campo | Finalidade | Cat. | Titular | Fonte | Fluxo | Base legal (proposta) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|---|
| Versão do Termo de Consentimento (8 etapas, textos, hash, vigência) | Transparência e versionamento imutável | T | — | CIENT e DPO | `privacy.notice_version` | — | Público | DB | Permanente enquanto referenciada | — |
| Etapas visualizadas (`consent_step_viewed`) | Demonstrar que o titular percorreu o Termo | T/P | COL | Web | `privacy.consent_step_view` | Obrigação legal e exercício regular de direitos (art. 7º, II e VI, proposta) | Privacy, DPO | DB | Igual aos eventos de consentimento | Eliminação |
| Eventos de consentimento por finalidade (`terms`, `voluntariness`, `whatsapp_contact`), ação, versão e hash, canal, origem (`web` ou `whatsapp_bot`), data e hora | Provar a manifestação e operar o gate (ADR-0010). O quarto aceite do protótipo está em CONF-22 | T/P | COL | Web (concessão), bot (SAIR) | `privacy.consent_event` (append-only) | idem | Privacy, ADMIN (metadados), DPO | DB, backups | Fim do tratamento + 5 anos | Bloqueio e depois eliminação |
| Comprovante (hash do conteúdo, versão, data e hora, CPF mascarado) | Entregar prova ao titular, emitida pelo servidor | T/P | COL | Gerado | `privacy.consent_receipt` | idem | Titular, DPO | DB | Igual aos eventos | Eliminação |
| Pedidos de titular (tipo, canal, estado, prazos, sem conteúdo de saúde) | Atender o art. 18 e as palavras-chave MEUS DADOS, PAUSAR e SAIR | T/P | COL | Bot, web, canal de privacidade | `privacy.dsr_request` | Obrigação legal | ADMIN com função DPO | DB | 5 anos após conclusão | Eliminação |
| Ledger de eliminação (`participant_id`, data) | Reaplicar eliminações após restore | T | COL | Job | `privacy.erasure_ledger` | Obrigação legal | OPS (restore), job | DB | Backup mais antigo + 30 dias | Eliminação |

## 4. Participante: dados de saúde e hábitos (pseudonimizados por `participant_id`)

| Dado | Finalidade | Cat. | Fonte | Fluxo | Base legal (proposta) | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|---|---|---|
| Sessão de preenchimento do T0 ou T1 (módulo atual, respostas parciais, `expires_at` de 3 dias, estado) | Retomada no servidor. Nada fica no navegador (PROT-D-01) | S | Web | `assessment.assessment_session` | Consentimento (art. 11, I) | Titular (sessão do link) | DB | 3 dias, depois eliminação do rascunho | Eliminação |
| T0 v9 e T1: Q01 a Q25 (continuidade do sono, ambiente do quarto, sinais de alerta, contexto pessoal, preocupações antes de dormir, cafeína e horários) com `answer_state` | Devolutiva individual, regras de personalização e de segurança, agregados | S | Web | `/participant/assessments` → `assessment.*` | Consentimento específico e destacado (art. 11, I) | Titular, jobs de insight e de agregados, CIENT só com microdados autorizados (C10) | DB, backups | Ciclo + 12 meses, depois anonimização ou eliminação conforme o RIPD | Anonimização ou eliminação |
| Q22 "Faço uso de medicações" | Contexto pessoal, mantido pelo PRD 2.3 (CONF-31) | S | Web | `assessment.*` | idem | Titular, jobs. Não entra em agregados com menos de 10 | DB | idem | idem |
| Q22 "Outros (informar)", texto livre | Contexto pessoal (CONF-31) | S (texto livre) | Web | `assessment.*` | idem | Titular. **Não vai ao LLM, não entra em agregados** e tem limite de tamanho | DB | Ciclo + 90 dias [PROPOSTA] | Eliminação |
| Epworth (ESS-01 a ESS-08, 0 a 3, escore derivado de 0 a 24) | Sonolência habitual (US2.2). Exibido como "X de 24" (OQ-SCI-08) | S | Web | `assessment.*` | idem | idem | DB | Ciclo + 12 meses | Anonimização ou eliminação |
| Check-in matinal (horários, duração estimada, qualidade, recuperação, `data_referencia`) | Acompanhamento diário | S | Bot | `checkin.*` | idem | Titular, jobs | DB | idem | idem |
| Check-in diurno (energia, sonolência, humor, concentração, raciocínio, cansaço interferindo nas atividades) | idem (US3.2 do PRD 2.3) | S | Bot | `checkin.*` | idem | idem | DB | idem | idem |
| Check-in noturno (cafeína, álcool, telas, desaceleração) | idem | S/P | Bot | `checkin.*` | idem | idem | DB | idem | idem |
| Apetite, vontade de doces, atividade física | — | S | — | — | — | — | — | **Fora do MVP** (PRD 2.3, D7) | — |
| Experimentos de 7 dias (estratégia, período, registros, avaliação final) | Experimento comportamental | S/P | Bot | `experiment.*` | idem | Titular, jobs | DB | Ciclo + 12 meses | Anonimização ou eliminação |
| Comentário livre do experimento | Avaliação qualitativa | S (texto livre) | Bot | `experiment.*` | idem | Titular, CIENT só agregado ou autorizado | DB | Proposta: limitar a 280 caracteres com aviso, ciclo + 90 dias | Eliminação |
| Enquetes, quizzes e Modo Desaceleração Noturna | Engajamento educativo (indicador de educação, US7.1) | P | Bot | **Não modelado** (lacuna) | Consentimento | — | — | Definir antes de coletar | — |
| Insights individuais (panorama, associações) | Devolutiva | S (derivado) | Job | `insights.*` | idem | Titular (via bot) | DB | Recalculável, 90 dias | Eliminação |
| Encaminhamentos e eventos de segurança (regra, gravidade, orientação apresentada, motivo, estado, sem presumir atendimento) | Segurança do participante (US8.1), incluindo o protocolo de autolesão com CVV 188 e SAMU 192 | S | Regras sobre respostas e mensagens | `safety.*` (acesso restrito) | Consentimento (art. 11, I) ou outra hipótese do art. 11, II, a definir pelo jurídico (OQ-LGPD-12) | CIENT (regras e agregados). ASSIST desativado (CONF-27) | DB | 5 anos [PROPOSTA, a validar] | Eliminação |
| Grants de acesso assistencial | Responsabilização | T/P | — | `safety.access_grant` | — | — | — | **Inativo** enquanto a feature flag estiver desligada (CONF-27) | — |
| Interação IA (tipo, contexto autorizado, regra acionada, resultado, sem texto) | US8.2 | T/P | Bot | `integration.interaction_log` | Consentimento e exercício regular de direitos (proposta) | CIENT (agregado), ADMIN (operacional) | DB | 12 meses | Eliminação |

## 5. Dados agregados, auditoria de acesso e analytics

| Dado | Finalidade | Cat. | Fluxo | Base legal (proposta) | Quem acessa | Retenção (proposta) | Observação |
|---|---|---|---|---|---|---|---|
| Indicadores publicados (snapshot por período, n arredondado, células suprimidas, **n ≥ 10 fixo**) | Painel corporativo (US7.1) e séries para o PGR (NR-1) | Agregado protegido. Não presumir anônimo sem teste (OQ-LGPD-11) | Job → `insights.published_*` | Art. 12 e art. 11, II, a (PRD 2.3) | EMPRESA (próprio tenant, com compromisso vigente), ADMIN, CIENT | Contrato + 5 anos | ADR-0009. Sem ranking de saúde, produtividade ou sono |
| Evento de acesso (perfil, campanha, recorte, resultado permitido ou bloqueado, motivo, data e hora) | Auditoria do painel e histórico de acessos a pedido do titular (cláusula 6) | T/P | `audit.access_event` | Art. 11, II, a e d | ADMIN com função DPO, OPS (integridade) | 5 anos | Inclui `panel_access_blocked`, `aggregate_scope_blocked`, `individual_access_attempted` e `individual_access_sanctioned` |
| Eventos de analytics (28 eventos da seção 10 do PRD 2.3) | Métricas de produto (RNF-07) | P (pseudônimo) | Outbox → tabela de eventos | Legítimo interesse ou consentimento (proposta, a validar) | ADMIN (agregado) | 12 meses, depois agregação | Sem conteúdo de resposta nem CPF |

## 6. Usuários do painel e serviços

| Dado | Finalidade | Cat. | Titular | Quem acessa | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|
| Nome, e-mail, papel, escopo | Autenticar e autorizar | ID/P | ADM, REP | ADMIN | Vigência + 2 anos | Eliminação ou desativação |
| Registro profissional (ASSIST) | — | ID/P | ADM | — | **Não coletar** enquanto o perfil estiver desativado (CONF-27) | — |
| Hash Argon2id, segredo TOTP (cifrado), códigos de recuperação (hash) | Autenticação | T (credencial) | ADM | Ninguém em claro | Até troca ou desativação | Eliminação imediata na desativação |
| Sessões (hash do ID, criação, último uso, IP, user-agent) | Segurança de sessão | T/P | ADM | OPS (agregado), segurança | 30 dias após expiração | Eliminação |
| Clients de serviço (client_id, hash do segredo, scopes, validade) | Autenticar o bot | T | — | ADMIN | Vigência + 1 ano (metadados) | Eliminação do hash na revogação |

## 7. Dados técnicos, logs e backups

| Dado | Conteúdo permitido | Proibido | Quem acessa | Destino | Retenção (proposta) | Descarte |
|---|---|---|---|---|---|---|
| Trilha de auditoria | Quem, quando, ação, recurso (UUID), resultado, correlation-id | Respostas, CPF, telefone, justificativa clínica | ADMIN (auditor), DPO | `audit.*` + âncora externa | 5 anos | Expurgo por partição |
| Logs de aplicação (JSON) | Rota (sem query string), status, latência, correlation-id, client_id, papel | PII, saúde, payloads, **tokens de link**, CPF | OPS | stdout → coletor local | 30 dias | Rotação |
| Logs de acesso do proxy (Traefik) | Método, rota sanitizada, status | Tokens de link e query strings com segredo | OPS | Arquivo local | 30 dias | Rotação |
| Log de segurança (login, bloqueio, IP do admin, tentativas de retomada por CPF sem o CPF) | Eventos de autenticação | Senhas, códigos TOTP, CPF digitado | Segurança e OPS | DB ou arquivo | 90 dias | Eliminação |
| Métricas | Contadores e histogramas sem rótulos pessoais | IDs de participante como rótulo | OPS | Prometheus ou local | 90 dias | Rotação |
| Idempotency keys e hash do corpo | Deduplicação | Corpo em claro | Sistema | DB | 24 h (+7 dias para purge) | Eliminação |
| Outbox | Eventos de domínio com IDs | Conteúdo de respostas | Sistema, SVC_WA (polling) | DB | 30 dias após entrega | Eliminação |
| Backups `pg_dump` cifrados (`age`), sobre volume cifrado com AES-256 (OQ-INF-07) | Cópia de todo o banco (inclui o cofre cifrado) | Chaves KEK e HMAC | OPS (restore com custódia dupla) | Destino externo (OQ-SEC-05) | 7 diários + 4 semanais + 3 mensais (cerca de 90 dias) | Expiração e eliminação no destino |
| Segredos (KEK, HMAC, JWT, DB) | — | — | OPS (2 custodiantes) | Docker secrets + escrow offline | Vigência + período de transição | Destruição documentada |

## 8. Fluxo resumido

```mermaid
flowchart LR
  ADM[Admin INTEGRA] -->|convites por setor| EMP[Empresa: distribui convites]
  EMP -->|link individual| COL[Colaborador]
  COL -->|Termo, T0, T1| WEB[Formulários web]
  WEB --> API
  API --> VAULT[(identity: CPF e telefone cifrados + HMAC)]
  API --> PRIV[(privacy: consent_event e comprovante)]
  COL --> WA[WhatsApp/Meta] --> BOT[Bot 2º dev] -->|participant_ref + check-ins e palavras-chave| API
  API --> HEALTH[(assessment/checkin/experiment: pseudonimizados)]
  HEALTH --> JOB[Job agregados n ≥ 10] --> PUB[(insights.published)] --> EMPV[Painel Empresa com compromisso vigente]
  HEALTH --> SAF[(safety)] --> ORI[Orientação aprovada ao participante]
  API -.backup age.-> BK[(Destino externo)]
```

Terceiros e suboperadores potenciais (a confirmar no ROPA): provedor da VM, Meta Cloud API (apenas infraestrutura de mensageria, conforme o PRD), hospedagem do bot, eventual provedor de LLM do bot (sem dado identificável, D13), provedor de consulta de CNPJ, destino de backup e provedor de e-mail transacional.
