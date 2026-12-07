# Dicionário de Dados: INTEGRA Sono (MVP)

Versão 0.1.0 · IN_REVIEW · 2026-12-07 · Estrutura completa: `POSTGRESQL_DESIGN.md`. Classificação: `IDENT` identificador direto · `PESS` pessoal (inclui pseudônimo) · `SAUDE` sensível de saúde · `NEG` negócio · `TEC` técnico. Módulos conforme TDD-000 §4.3.

## 1. Entidades (ordem alfabética por `schema.tabela`)

| Entidade | Significado de negócio | Cl. | Módulo dono |
|---|---|---|---|
| assessment.answer | Resposta de um participante a um item de instrumento, com `answer_state` | SAUDE | Assessments |
| assessment.answer_option | Opção(ões) escolhida(s) em resposta de escolha | SAUDE | Assessments |
| assessment.assessment | Avaliação de um timepoint (T0 Scan, T1 reavaliação) para uma matrícula | SAUDE | Assessments |
| assessment.assessment_part | Aplicação de uma versão de instrumento dentro de uma avaliação (ex.: Scan, ESS) | SAUDE | Assessments |
| assessment.display_rule | Regra que exibe um item conforme a opção escolhida em outro | NEG | Assessments |
| assessment.instrument | Instrumento (Scan T0/T1, Epworth) e situação de licença | NEG | Assessments |
| assessment.instrument_version | Versão aprovada e imutável de um instrumento | NEG | Assessments |
| assessment.item | Pergunta com código estável, tipo de resposta e dimensão | NEG | Assessments |
| assessment.item_option | Opção de resposta com código estável e valor numérico | NEG | Assessments |
| assessment.module | Bloco do instrumento, unidade de retomada | NEG | Assessments |
| assessment.module_progress | Progresso do participante por bloco (retomada exata) | SAUDE | Assessments |
| assessment.score | Escore calculado (ex.: total ESS 0–24) ou marcado incompleto | SAUDE | Assessments |
| audit.analytics_event | Evento de produto (scan_started … reassessment_completed) | PESS | Audit & Observability |
| audit.audit_event | Registro de quem fez o quê, quando e em que escopo, sem conteúdo | PESS | Audit & Observability |
| campaign.campaign | Ciclo do programa em uma empresa (datas, fuso, k, catálogos) | NEG | Campaigns |
| campaign.campaign_instrument | Versões de instrumento aplicadas em cada timepoint da campanha | NEG | Campaigns |
| campaign.enrollment | Matrícula de um participante numa campanha, com setor congelado | PESS | Campaigns |
| campaign.invitation | Convite com token (link) para uma matrícula | TEC | Campaigns |
| checkin.answer | Resposta a item de check-in | SAUDE | Check-ins |
| checkin.answer_option | Opção(ões) escolhida(s) no check-in | SAUDE | Check-ins |
| checkin.catalog_version | Versão aprovada do catálogo de check-ins | NEG | Check-ins |
| checkin.checkin | Check-in de um tipo (matinal, diurno, noturno…) para uma data de referência | SAUDE | Check-ins |
| checkin.display_rule | Pergunta extra condicional (ex.: sono ruim) | NEG | Check-ins |
| checkin.item | Item do check-in com tipo e rotação semanal | NEG | Check-ins |
| checkin.item_option | Opção de item de check-in | NEG | Check-ins |
| content.content_item | Identidade estável de um conteúdo/estratégia | NEG | Content |
| content.content_version | Texto versionado com nível de evidência, responsável e aprovação | NEG | Content |
| content.delivery | Entrega/visualização de conteúdo a um participante, com regra que a motivou | PESS | Content |
| content.personalization_rule | Regra determinística aprovada com texto "Por que estou recebendo isso?" | NEG | Content |
| content.theme | Tema de conteúdo | NEG | Content |
| experiment.daily_log | Registro diário Sim/Parcialmente/Não do experimento | SAUDE | Experiments |
| experiment.experiment | Experimento de 7 dias do participante (meta, lembrete, decisão final) | SAUDE | Experiments |
| experiment.template | Modelo de experimento ligado a uma estratégia aprovada | NEG | Experiments |
| iam.mfa_totp | Segredo TOTP cifrado do usuário administrativo | TEC | Identity & Access |
| iam.role | Papel de acesso (plataforma ou empresa) | NEG | Identity & Access |
| iam.role_assignment | Concessão de papel a usuário, global ou por empresa | NEG | Identity & Access |
| iam.service_client | Credencial OAuth2 do bot com scopes | TEC | Identity & Access |
| iam.session | Sessão web administrativa (cookie HttpOnly) | TEC | Identity & Access |
| iam.user_account | Usuário administrativo (INTEGRA, científico, assistencial, gestor) | PESS | Identity & Access |
| identity.contact_lookup | HMAC de telefone/e-mail/CPF para busca por tenant | IDENT | Participants (cofre) |
| identity.participant_identity | Identificadores diretos cifrados do participante | IDENT | Participants (cofre) |
| insights.aggregate_indicator | Indicador agregado por campanha/período/setor com supressão | NEG | Insights |
| insights.computation_run | Execução do job de agregação (k e regras aplicados) | TEC | Insights |
| insights.indicator_definition | Definição de indicador do painel corporativo | NEG | Insights |
| integration.ai_interaction | Registro mínimo de interação do bot/IA (tipo, contexto, regra, resultado) | PESS | Integration API |
| integration.consumer_cursor | Posição de leitura da outbox por consumidor | TEC | Integration API |
| integration.idempotency_key | Chave de idempotência por principal, com hash do corpo e resposta | TEC | Integration API |
| integration.outbox_event | Evento de domínio gravado na mesma transação, com cursor `seq` | PESS | Integration API |
| integration.participant_ref | Identificador opaco do participante para o bot | PESS | Integration API |
| org.activity_sector | Lista de setores de atuação da empresa | NEG | Organizations |
| org.communication_channel | Lista de canais internos de comunicação | NEG | Organizations |
| org.company | Empresa contratante, raiz do tenant | NEG | Organizations |
| org.company_contact | Responsável do piloto e DPO da empresa | PESS | Organizations |
| org.company_logo | Metadados do logo validado | NEG | Organizations |
| org.company_size | Lista de portes (MEI…Grande) | NEG | Organizations |
| org.contract_acceptance | Aceite contratual da empresa a uma versão de termo | NEG | Organizations |
| org.contract_term_version | Versão de termo contratual (DPA, marca, comunicação) | NEG | Organizations |
| org.department | Setor da empresa com número de colaboradores | NEG | Organizations |
| org.pilot_channel | Canais escolhidos pela empresa para divulgar o piloto | NEG | Organizations |
| org.pilot_context | Contexto do piloto informado no cadastro | NEG | Organizations |
| participant.contact_window | Janela semanal em que o participante aceita mensagens | PESS | Participants |
| participant.participant | Participante pseudônimo (sem identificadores diretos) | PESS | Participants |
| participant.preference | Janela de sono, desaceleração e frequência | PESS | Participants |
| participant.reminder_setting | Lembrete ligado/desligado por tipo e horário | PESS | Participants |
| participant.status_history | Histórico de pausa, retomada e saída | PESS | Participants |
| privacy.consent_event | Manifestação do titular (concessão, recusa, revogação), imutável | PESS | Privacy & Consent |
| privacy.data_subject_request | Pedido de direito do titular e seu prazo | PESS | Privacy & Consent |
| privacy.notice | Aviso de privacidade (identidade) | NEG | Privacy & Consent |
| privacy.notice_version | Texto versionado e publicado do aviso | NEG | Privacy & Consent |
| privacy.notice_version_purpose | Finalidades cobertas por versão de aviso | NEG | Privacy & Consent |
| privacy.purpose | Finalidade de tratamento | NEG | Privacy & Consent |
| privacy.v_consent_current (view) | Estado atual de consentimento por participante e finalidade | PESS | Privacy & Consent |
| safety.care_access_grant | Autorização temporária e justificada de acesso assistencial individual | PESS | Safety & Referrals |
| safety.referral | Encaminhamento com orientação, motivo e estado | SAUDE | Safety & Referrals |
| safety.rule | Regra de segurança aprovada com mensagem de orientação | NEG | Safety & Referrals |
| safety.safety_event | Alerta disparado por resposta ou relato do bot | SAUDE | Safety & Referrals |
| insights.v_company_indicator (view) | Indicadores visíveis à empresa (sem `n_exact`) | NEG | Insights |

## 2. Campos de negócio relevantes (ordem alfabética)

| Campo | Onde | Significado | Cl. | Módulo dono |
|---|---|---|---|---|
| adherence | experiment.daily_log | Fez a estratégia no dia: YES / PARTIAL / NO | SAUDE | Experiments |
| adult_attested_at | participant.participant | Momento em que a maioridade foi atestada (RS-17) | PESS | Participants |
| answer_state | assessment.answer, checkin.answer | ANSWERED, SKIPPED (pulou), DECLINED (prefere não responder), NOT_APPLICABLE (regra não exibiu), NOT_ASKED (não apresentado) | SAUDE | Assessments / Check-ins |
| audience | integration.outbox_event | Quem consome o evento: BOT, INTERNAL, BOTH | TEC | Integration API |
| channel | várias | Canal de origem: WHATSAPP ou WEB | TEC | vários |
| cnpj | org.company | CNPJ (14 dígitos) da empresa | NEG | Organizations |
| code (item/opção) | assessment.item, item_option, checkin.* | Código estável, nunca o rótulo (CONF-14) | NEG | Assessments / Check-ins |
| concept_code | assessment.item, checkin.item | Conceito medido, estável entre versões (comparação T0×T1) | NEG | Assessments / Check-ins |
| content_sha256 / body_sha256 | catálogos, avisos, termos | Hash do conteúdo aprovado (prova de imutabilidade) | TEC | vários |
| decision | privacy.consent_event | GRANTED, DENIED, REVOKED | PESS | Privacy & Consent |
| department_id | campaign.enrollment | Setor do participante na campanha (congelado, OQ-DB-08) | PESS | Campaigns |
| dimension_code | assessment.item | Dimensão do Scan (15 + 6 do PRD) | NEG | Assessments |
| duration_days | campaign.campaign | Duração do ciclo (default 30, CONF-03) | NEG | Campaigns |
| end_reason | campaign.enrollment | Motivo do fim da matrícula | PESS | Campaigns |
| evidence_level | content.content_version | EVIDENCE, HYPOTHESIS, NOT_YET_KNOWN (OQ-DB-05) | NEG | Content |
| evidence_ref | privacy.consent_event | Id da mensagem do provedor que prova a manifestação, sem conteúdo | PESS | Privacy & Consent |
| exclusive | item_option | Opção que exclui as demais (ex.: "Nenhuma das opções") | NEG | Assessments / Check-ins |
| final_decision | experiment.experiment | KEEP, ADAPT, TRY_OTHER | SAUDE | Experiments |
| goal_days | experiment.experiment | Meta de dias: 3, 5 ou 7 | SAUDE | Experiments |
| hmac / hmac_key_version | identity.contact_lookup | HMAC-SHA-256 do identificador e versão da chave | IDENT | Participants (cofre) |
| k_threshold / k_applied | campaign.campaign, insights.* | Limiar mínimo de respondentes para exibir célula (≥ 5, default 10) | NEG | Campaigns / Insights |
| kek_version / wrapped_dek | identity.participant_identity, iam.mfa_totp | Versão da chave-mestra e chave de dados cifrada | TEC | Participants / IAM |
| kind (checkin) | checkin.item, checkin.checkin | MORNING, DAYTIME, EVENING, WEEKLY, MONTHLY | NEG | Check-ins |
| license_status | assessment.instrument | Situação de licença do instrumento. ESS inicia como PENDING | NEG | Assessments |
| n_exact / n_reported | insights.aggregate_indicator | Número real de respondentes (restrito) / arredondado base 5 (exibido) | NEG | Insights |
| participant_ref (ref) | integration.participant_ref, outbox_event | Identificador opaco usado pelo bot, que não é o id interno | PESS | Integration API |
| period_type | insights.* | WEEK ou CYCLE (períodos fixos, ADR-0009) | NEG | Insights |
| phone_ct | identity.participant_identity | Telefone cifrado (AES-256-GCM) | IDENT | Participants (cofre) |
| purpose_code | privacy.* | Finalidade (exemplos propostos: PROGRAM_PARTICIPATION, HEALTH_DATA, WHATSAPP_CONTACT) | NEG | Privacy & Consent |
| reason_text | content.personalization_rule | Explicação exibida ao participante | NEG | Content |
| reference_date | checkin.checkin | Data civil da noite avaliada, no fuso do participante | SAUDE | Check-ins |
| response_type | assessment.item, checkin.item, *.answer | INTEGER, DECIMAL, TIME, TIME_RANGE, TEXT, BOOLEAN, SINGLE_CHOICE, MULTI_CHOICE | NEG | Assessments / Check-ins |
| seq | integration.outbox_event | Cursor monotônico para polling | TEC | Integration API |
| severity | safety.rule, safety.safety_event | LOW, MEDIUM, HIGH | SAUDE | Safety & Referrals |
| sleep_window_start / _end | participant.preference | Janela habitual de sono (horário local, cruza meia-noite se início > fim) | PESS | Participants |
| suppression | insights.aggregate_indicator | NONE, PRIMARY (< k), COMPLEMENTARY (evita dedução) | NEG | Insights |
| tenant_id | todas as tabelas de tenant | Empresa dona do dado (= org.company.id), base do RLS | TEC | todos |
| timepoint | assessment.assessment, campaign.campaign_instrument | T0 (Scan), T1 (reavaliação), T2 (reservado) | NEG | Assessments / Campaigns |
| timezone / timezone_snapshot | org.company, campaign.campaign, participant.participant, checkin.checkin | Fuso IANA (ex.: America/Sao_Paulo) / fuso usado no cálculo da data | PESS/NEG | vários |
| trigger_definition | safety.rule | Condição estruturada (conceitos, opções, escores) que dispara o alerta | NEG | Safety & Referrals |
| value_* | *.answer | Valor tipado da resposta, nulo quando estado ≠ ANSWERED | SAUDE | Assessments / Check-ins |
