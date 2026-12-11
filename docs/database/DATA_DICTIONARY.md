# Dicionário de Dados: INTEGRA Sono (MVP)

Versão 0.2.0 · IN_REVIEW · 2026-12-11 · Estrutura completa: `POSTGRESQL_DESIGN.md` (87 tabelas e 3 views). A versão 0.2.0 reflete o PRD 2.3 (seção 9) e a revisão `docs/audit/V2_DELTA_REVIEW.md`. Classificação: `IDENT` identificador direto · `PESS` pessoal (inclui pseudônimo) · `SAUDE` sensível de saúde · `NEG` negócio · `TEC` técnico. Módulos conforme TDD-000 §4.3.

## 1. Entidades (ordem alfabética por `schema.tabela`)

| Entidade | Significado de negócio | Cl. | Módulo dono |
|---|---|---|---|
| assessment.answer | Resposta de um participante a um item de instrumento, com `answer_state` | SAUDE | Assessments |
| assessment.answer_option | Opção(ões) escolhida(s) em resposta de escolha | SAUDE | Assessments |
| assessment.assessment | Scan de um timepoint (T0, T1) para uma matrícula, com o estado final | SAUDE | Assessments |
| assessment.assessment_part | Aplicação de uma versão de instrumento dentro de uma sessão de preenchimento (Scan T0 v9, ESS) | SAUDE | Assessments |
| assessment.assessment_session | Sessão de preenchimento: tentativa com módulo atual, rascunho e expiração de 3 dias | SAUDE | Assessments |
| assessment.display_rule | Regra que exibe um item conforme a opção escolhida em outro | NEG | Assessments |
| assessment.instrument | Instrumento (Scan T0/T1, Epworth), titular e situação de licença | NEG | Assessments |
| assessment.instrument_version | Versão aprovada e imutável de um instrumento, com responsável científico | NEG | Assessments |
| assessment.item | Pergunta com código estável (Q01 a Q25, ESS-01 a ESS-08), tipo de resposta e destino da gravação | NEG | Assessments |
| assessment.item_option | Opção de resposta com código estável e valor numérico | NEG | Assessments |
| assessment.module | Bloco do instrumento, unidade de retomada | NEG | Assessments |
| assessment.module_progress | Progresso do participante por bloco (retomada exata) | SAUDE | Assessments |
| assessment.score | Escore calculado (ex.: total ESS 0–24) ou marcado incompleto | SAUDE | Assessments |
| assessment.scoring_rule | Regra de pontuação versionada com o instrumento (ex.: soma dos 8 itens da ESS) | NEG | Assessments |
| audit.access_event | Acesso permitido ou bloqueado (perfil, campanha, recorte, resultado, motivo), inclusive tentativa de acesso individual | PESS | Audit & Observability |
| audit.analytics_event | Evento de produto (os 32 nomes da seção 10 do PRD 2.3) | PESS | Audit & Observability |
| audit.audit_event | Registro de quem fez o quê, quando e em que escopo, sem conteúdo | PESS | Audit & Observability |
| campaign.campaign | Campanha do programa (tema, data prevista, duração, fuso, estado de conformidade, catálogos) | NEG | Campaigns |
| campaign.campaign_instrument | Versões de instrumento aplicadas em cada timepoint da campanha | NEG | Campaigns |
| campaign.enrollment | Matrícula de um participante numa campanha, com setor obrigatório e congelado | PESS | Campaigns |
| campaign.form_link | Link de uso único (24 h) para T1 ou retomada do T0, pedido pelo bot | TEC | Campaigns |
| campaign.invite | Convite individual do colaborador, por campanha e setor, com hash do token | TEC | Campaigns |
| campaign.link_session | Sessão web do colaborador obtida pela troca do token | TEC | Campaigns |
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
| identity.contact_lookup | HMAC versionado de CPF e telefone para busca e deduplicação por tenant | IDENT | Participants (cofre) |
| identity.participant_identity | CPF e telefone cifrados do participante (sem nome) | IDENT | Participants (cofre) |
| insights.aggregate_indicator | Indicador agregado por campanha/período/setor com supressão | NEG | Insights |
| insights.computation_run | Execução do job de agregação (limiar fixo 10 e regras aplicadas) | TEC | Insights |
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
| org.commitment_signature_event | Assinatura, recusa, suspensão ou rescisão do Termo de Compromisso por campanha | NEG | Organizations |
| org.contract_acceptance | Um dos três aceites contratuais da empresa no cadastro | NEG | Organizations |
| org.contract_term_version | Versão de termo contratual (tratamento de dados, marca, comunicação, Termo de Compromisso) | NEG | Organizations |
| org.department | Setor da empresa com número de colaboradores | NEG | Organizations |
| org.pilot_channel | Canais escolhidos pela empresa para divulgar o piloto | NEG | Organizations |
| org.pilot_context | Contexto do piloto: programa de bem-estar, restrição de WhatsApp, início e duração esperados | NEG | Organizations |
| org.registration_draft | Rascunho do cadastro da empresa salvo no servidor | PESS | Organizations |
| org.registration_invite | Link de cadastro emitido pelo admin INTEGRA | TEC | Organizations |
| org.registration_session | Sessão do responsável durante o cadastro | TEC | Organizations |
| org.v_commitment_current (view) | Estado atual do Termo de Compromisso por campanha | NEG | Organizations |
| participant.contact_window | Janela semanal em que o participante aceita mensagens | PESS | Participants |
| participant.participant | Participante pseudônimo com setor, faixa etária, turno, horário preferido e fuso | PESS | Participants |
| participant.preference | Janela de sono, desaceleração e frequência | PESS | Participants |
| participant.reminder_setting | Lembrete ligado/desligado por tipo e horário | PESS | Participants |
| participant.status_history | Histórico de pausa, retomada e saída | PESS | Participants |
| privacy.consent_event | Manifestação do titular por finalidade (concessão, recusa, revogação), imutável | PESS | Privacy & Consent |
| privacy.consent_receipt | Comprovante do aceite com CPF mascarado, versão, etapas, data e hora e hash | IDENT | Privacy & Consent |
| privacy.consent_step_view | Etapa do Termo visualizada durante o aceite | TEC | Privacy & Consent |
| privacy.data_subject_request | Pedido de direito do titular e seu prazo | PESS | Privacy & Consent |
| privacy.notice | Aviso de privacidade (identidade) | NEG | Privacy & Consent |
| privacy.notice_step | Etapa (1 a 8) de uma versão do Termo de Consentimento | NEG | Privacy & Consent |
| privacy.notice_version | Texto versionado e publicado do Termo de Consentimento | NEG | Privacy & Consent |
| privacy.notice_version_purpose | Aceites exigidos por versão do Termo | NEG | Privacy & Consent |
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
| age_band | participant.participant | Faixa etária (T0 Q02). A faixa menor de 18 anos nunca é gravada (CONF-26) | PESS | Participants |
| answer_state | assessment.answer, checkin.answer | ANSWERED, SKIPPED (pulou), DECLINED (prefere não responder), NOT_APPLICABLE (regra não exibiu), NOT_ASKED (não apresentado) | SAUDE | Assessments / Check-ins |
| audience | integration.outbox_event | Quem consome o evento: BOT, INTERNAL, BOTH | TEC | Integration API |
| channel | várias | Canal de origem: WHATSAPP ou WEB | TEC | vários |
| cnpj | org.company | CNPJ (14 dígitos) da empresa | NEG | Organizations |
| compliance_status | campaign.campaign | Projeção do Termo de Compromisso: PENDING, IN_FORCE, SUSPENDED, RESCINDED, DECLINED | NEG | Campaigns |
| cpf_ct / phone_ct | identity.participant_identity | CPF (aceite do Termo) e telefone (T0 Q04) cifrados com AES-256-GCM | IDENT | Participants (cofre) |
| cpf_masked | privacy.consent_receipt | CPF no formato `***.999.999-**`, única cópia mascarada persistida | IDENT | Privacy & Consent |
| current_module_code | assessment.assessment_session | Módulo exato da retomada (M0 a M4) | SAUDE | Assessments |
| code (item/opção) | assessment.item, item_option, checkin.* | Código estável, nunca o rótulo (CONF-14) | NEG | Assessments / Check-ins |
| concept_code | assessment.item, checkin.item | Conceito medido, estável entre versões (comparação T0×T1) | NEG | Assessments / Check-ins |
| content_sha256 / body_sha256 | catálogos, avisos, termos | Hash do conteúdo aprovado (prova de imutabilidade) | TEC | vários |
| decision | privacy.consent_event | GRANTED, DENIED, REVOKED | PESS | Privacy & Consent |
| department_id | participant.participant, campaign.enrollment, campaign.invite | Setor do participante, obrigatório e vindo do convite. Na matrícula fica congelado (OQ-DB-08) | PESS | Participants / Campaigns |
| dimension_code | assessment.item | Dimensão do Scan (15 + 6 do PRD) | NEG | Assessments |
| duration_days | campaign.campaign | Duração da campanha (30, 60 ou 90 dias no PRD, limitada a 84 pelo caso de uso enquanto CONF-25 estiver aberto) | NEG | Campaigns |
| eligible_n | insights.aggregate_indicator | População elegível do recorte (restrita, sem grant para a empresa) | NEG | Insights |
| event_type (compromisso) | org.commitment_signature_event | SIGNED, DECLINED, SUSPENDED, RESCINDED | NEG | Organizations |
| end_reason | campaign.enrollment | Motivo do fim da matrícula | PESS | Campaigns |
| evidence_level | content.content_version | EVIDENCE, HYPOTHESIS, NOT_YET_KNOWN (OQ-DB-05) | NEG | Content |
| evidence_ref | privacy.consent_event | Id da mensagem do provedor que prova a manifestação, sem conteúdo | PESS | Privacy & Consent |
| exclusive | item_option | Opção que exclui as demais ("Nenhuma das opções" em Q22, "Indiferente" em Q06) | NEG | Assessments / Check-ins |
| expires_at (sessão) | assessment.assessment_session | Prazo de retomada do rascunho, no máximo 3 dias após o início | SAUDE | Assessments |
| free_text | assessment.answer_option | Texto de "Outros (informar)" em Q22, limitado e nunca agregado nem enviado ao LLM | SAUDE | Assessments |
| final_decision | experiment.experiment | KEEP, ADAPT, TRY_OTHER | SAUDE | Experiments |
| goal_days | experiment.experiment | Meta de dias: 3, 5 ou 7 | SAUDE | Experiments |
| hmac / hmac_key_version | identity.contact_lookup | HMAC-SHA-256 do CPF ou do telefone e versão da chave, único por tenant | IDENT | Participants (cofre) |
| k_applied | insights.* | Limiar de respondentes usado no cálculo, fixo em 10 (`app.k_min()`, ADR-0012). Não há k configurável | NEG | Insights |
| kek_version / wrapped_dek | identity.participant_identity, iam.mfa_totp | Versão da chave-mestra e chave de dados cifrada | TEC | Participants / IAM |
| kind (checkin) | checkin.item, checkin.checkin | MORNING, DAYTIME, EVENING, WEEKLY, MONTHLY | NEG | Check-ins |
| license_status | assessment.instrument | Situação de licença do instrumento. ESS inicia como PENDING | NEG | Assessments |
| n_exact / n_reported | insights.aggregate_indicator | Número real de respondentes (restrito) / arredondado base 5 (exibido) | NEG | Insights |
| participant_ref (ref) | integration.participant_ref, outbox_event | Identificador opaco usado pelo bot, que não é o id interno | PESS | Integration API |
| period_type | insights.* | WEEK ou CYCLE (períodos fixos, ADR-0009) | NEG | Insights |
| preferred_contact_periods | participant.participant | Horário preferido para mensagens (T0 Q06), com "Indiferente" exclusivo | PESS | Participants |
| profile_field / storage_target | assessment.item | Destino da resposta: ANSWER (saúde), PARTICIPANT_PROFILE (contexto) ou IDENTITY_VAULT (CPF e telefone) | NEG | Assessments |
| purpose_code | privacy.* | Aceite ou finalidade: TERMS, VOLUNTARINESS, WHATSAPP_CONTACT (quarto aceite pendente em CONF-22) | NEG | Privacy & Consent |
| reason_text | content.personalization_rule | Explicação exibida ao participante | NEG | Content |
| reference_date | checkin.checkin | Data civil da noite avaliada, no fuso do participante | SAUDE | Check-ins |
| response_type | assessment.item, checkin.item, *.answer | INTEGER, DECIMAL, TIME, TIME_RANGE, TEXT, BOOLEAN, SINGLE_CHOICE, MULTI_CHOICE | NEG | Assessments / Check-ins |
| seq | integration.outbox_event | Cursor monotônico para polling | TEC | Integration API |
| severity | safety.rule, safety.safety_event | LOW, MEDIUM, HIGH | SAUDE | Safety & Referrals |
| sleep_window_start / _end | participant.preference | Janela habitual de sono (horário local, cruza meia-noite se início > fim) | PESS | Participants |
| result / reason_code | audit.access_event | ALLOWED ou BLOCKED, com motivo (ex.: `commitment_required`, `aggregate_scope_blocked`) | PESS | Audit & Observability |
| suppression / suppression_reason | insights.aggregate_indicator | NONE, PRIMARY (< 10), COMPLEMENTARY (evita dedução), com o motivo registrado na própria célula | NEG | Insights |
| token_sha256 | org.registration_invite, campaign.invite, campaign.form_link, sessões | Hash do token do link. O token nunca é gravado | TEC | Organizations / Campaigns |
| tenant_id | todas as tabelas de tenant | Empresa dona do dado (= org.company.id), base do RLS | TEC | todos |
| timepoint | assessment.assessment, campaign.campaign_instrument | T0 (Scan), T1 (reavaliação), T2 (reservado) | NEG | Assessments / Campaigns |
| timezone / timezone_snapshot | org.company, campaign.campaign, participant.participant, checkin.checkin | Fuso IANA (ex.: America/Sao_Paulo) / fuso usado no cálculo da data | PESS/NEG | vários |
| trigger_definition | safety.rule | Condição estruturada (conceitos, opções, escores) que dispara o alerta | NEG | Safety & Referrals |
| value_* | *.answer | Valor tipado da resposta, nulo quando estado ≠ ANSWERED. Em Q07 e Q08, `value_time` é o horário de dormir e `value_time_end` o de acordar | SAUDE | Assessments / Check-ins |
| work_shifts | participant.participant | Turno habitual (T0 Q05), lista sujeita a CONF-29 | PESS | Participants |
