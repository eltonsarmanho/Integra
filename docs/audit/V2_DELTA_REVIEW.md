# Revisão V2: rascunhos de 2026-12-11 e impacto na documentação

Versão 0.2.0 · IN_REVIEW · 2026-12-11. Este documento compara os novos rascunhos em `Doc/Rascunho/V2/` com a baseline 0.1.0 e define o que muda em cada artefato técnico. As análises detalhadas estão nas seções 3 e 4.

## 1. Fontes analisadas

| Arquivo | SHA-256 (16) | Papel |
|---|---|---|
| `Requisitos.md` (PRD 2.3) | `ed49edb61d207c82` | Nova fonte de requisitos. Substitui o PRD v1 e segue a precedência PRD > Escopo > SQL > protótipos |
| `0_termo_consentimento.html` | `120a587ca0309565` | Protótipo novo do Termo de Consentimento (8 etapas) |
| `1_cadastro_empresa.html` | `de96400d608c48d5` | Cadastro da empresa. Em relação à V1, mudaram só CSS e um rótulo |
| `2_diagnostico_inicial.html` | `26baa713ab4cadbc` | T0 v9. O módulo 0 mudou bastante |
| `codigo-gerado_postgree.sql` | `6463a2b725e771d4` | Rascunho de banco em PostgreSQL (31 tabelas) |

## 2. Decisões que o PRD 2.3 tomou e que a documentação adota

| # | Decisão do PRD 2.3 | Efeito na arquitetura | Encerra |
|---|---|---|---|
| D1 | Termo de Consentimento, T0, T1 e cadastro da empresa são **formulários web**. O WhatsApp fica com interações curtas | Duas superfícies novas: `/api/v1/participant/*` e `/api/v1/onboarding/company/*` (ADR-0011). O bot deixa de gravar consentimento e respostas do Scan | CONF-01, CONF-02, OQ-PROD-01 |
| D2 | A **empresa contratante é controladora** e a Morpheus é operadora. O DPO é o indicado pela empresa | ROPA, RIPD, avisos e fluxo de incidentes passam a refletir esses papéis | CONF-16, OQ-LGPD-01 |
| D3 | **Termo de Compromisso de Vedação de Acesso Individual** é assinado no cadastro e condiciona a ativação da campanha e o acesso ao painel | Nova entidade versionada com estados vigente, suspenso e rescindido (ADR-0012) | CONF-13 |
| D4 | Limiar de agregação **fixo em n ≥ 10**, com bloqueio auditado de recortes menores | ADR-0009 revisado: k deixa de ser configurável | CONF-12, OQ-PRIV-01 |
| D5 | O **CPF identifica o aceite** do Termo e é guardado cifrado, exibido mascarado. **O nome não é coletado** | ADR-0006 revisado: o cofre guarda CPF e telefone | CONF-04, OQ-LGPD-03, OQ-LGPD-17 |
| D6 | Palavras-chave **MEUS DADOS, PAUSAR e SAIR**. A revogação é imediata e não notifica o gestor | Mapeadas para `data-requests`, `pause` e `withdraw` na Integration API | OQ-WA-03 (parcial) |
| D7 | Escopo do Scan reduzido aos itens instrumentados do T0 v9 (25 itens e Epworth). Apetite, doces e atividade física saem do MVP | Catálogo T0 v9 passa a ser o seed inicial, ainda sujeito a aprovação científica | CONF-07, OQ-SCI-02 (parcial) |
| D8 | Bases legais por finalidade: consentimento específico (art. 11, I), agregados anonimizados para o PGR da NR-1 (art. 12 e art. 11, II, a) e auditoria (art. 11, II, a e d) | Finalidades de consentimento e ROPA atualizadas | OQ-LGPD-02, OQ-LGPD-10 (validação jurídica recomendada) |
| D9 | Quatro perfis no Termo: colaborador, empresa (agregados), responsável científico/admin INTEGRA e DPO/admin técnico. O perfil assistencial fica pendente | Matriz de acesso remapeada. O perfil ASSIST fica atrás de feature flag até decisão | CONF-09 (atualizado) |
| D10 | Meta Cloud API como canal oficial, com templates e janela de 24 horas | O bot inicia a conversa com template de opt-in depois do T0 | OQ-WA-01 (parcial: a hospedagem do bot continua aberta) |
| D11 | Comunicação de incidente à ANPD pela controladora, com apoio da operadora, em até 3 dias úteis (Resolução CD/ANPD nº 15/2024) | INCIDENT_RESPONSE atualizado | OQ-LGPD-16 (parcial) |
| D12 | TLS 1.3 em trânsito e AES-256 em repouso | Exige cifragem de volume e de backup, além da cifragem de campo do cofre | CONF-19 (vira requisito, ver OQ-INF-07) |
| D13 | LLM só recebe o texto necessário, sem dado identificável | RS-15 revisado | OQ-LGPD-08 (parcial: contrato e transferência internacional seguem abertos) |
| D14 | Rascunho do T0 com retomada em até 3 dias, no módulo exato | Sessão de preenchimento com `expires_at` no servidor | — |
| D15 | Eventos de analytics da seção 10 do PRD (32 eventos: 9 da v1, 17 da 2.0 e 6 da 2.2) | RNF-07 e catálogo de eventos atualizados | — |

## 3. Protótipos HTML V2 (achados novos: PROT-V2-xx)

Os achados PROT-C-01 a PROT-C-15 continuam valendo para o cadastro, que quase não mudou. No T0, PROT-D-02, D-03 e D-16 foram resolvidos ou mitigados. Persistem D-01 (localStorage em claro), D-04 (máscara expõe 6 de 11 dígitos), D-05, D-07, D-08, D-14, D-15 e D-17.

| ID | Nível | Achado | Tratamento |
|---|---|---|---|
| PROT-V2-01 | Alto | O Termo exibe a versão **v1.4** e tem **4 aceites**, mas o PRD fala em v1.0 e 3 aceites (e a seção 7 do PRD cita v1.3) | CONF-22 |
| PROT-V2-02 | Alto | O fluxo final do Termo está quebrado: o botão de registro não tem ouvinte válido e um script referencia IDs inexistentes. O comprovante nunca é alcançado | Reimplementar no React, com comprovante emitido pelo servidor |
| PROT-V2-03 | Alto | O Termo declara coletar telefone, setor e turno, mas coleta só o CPF. O T0 volta a pedir CPF e telefone | CONF-23 |
| PROT-V2-04 | Alto | O T0 não tem gate de consentimento: o módulo 0 ainda se chama "Consentimento e contexto" sem vínculo com o Termo | O backend exige consentimento válido (403 `consent_required`) |
| PROT-V2-05 | Médio | O Termo lê nome e CNPJ da empresa de parâmetros da URL, o que permite montar link com empresa arbitrária | Os dados da empresa vêm do servidor, pelo token do convite |
| PROT-V2-06 | Médio | IDs inconsistentes no T0: Q09 a Q21 usam contêineres `q12` a `q24`, Q22 usa `name="q25"` e ESS usa `ess1` no campo e `ESS-01` no atributo | Códigos estáveis no catálogo (Q01 a Q25, ESS-01 a ESS-08) |
| PROT-V2-07 | Médio | Q06 permite "Indiferente" junto com janelas. Q11 tem opções sobrepostas ("Após 18h" e "Após 20h"). Q05 não tem madrugada, escala 12x36 nem turno variável | CONF-29, CONF-30, CONF-33 |
| PROT-V2-08 | Médio | O cadastro não contém o Termo de Compromisso | Incluir na etapa 5 (ADR-0012) |
| PROT-V2-09 | Baixo | O CNPJ da operadora está fixo no texto do Termo | Parâmetro de configuração versionado com o texto |

## 4. SQL V2 (achados novos: SQL2-xx)

O script **não executa**: usa 34 enums que não define. Com os enums simulados, compila 31 tabelas, 91 índices e 44 FKs (validado em container PostgreSQL 16 descartável). Não tem schemas por módulo, RLS, perfis, triggers, views nem seeds, e tem 35 `ON DELETE CASCADE`.

| ID | Nível | Achado |
|---|---|---|
| SQL2-01 | Crítico | 34 enums não definidos. O script falha na linha 11 |
| SQL2-02 | Crítico | `cpf_hash` é hash simples, sem versão de chave e com unicidade global (SQL-C02 persiste) |
| SQL2-03 | Crítico | Telefone em claro na tabela operacional, com unicidade global |
| SQL2-04 | Crítico | `identificacao_pii` no mesmo schema, sem versão de chave, apagada em cascata e com `nome_exibicao` obrigatório, o que contraria o PRD 2.1 |
| SQL2-05 | Crítico | Consentimento mutável (`revogado_em`), sem versão imutável do termo, etapas, comprovante nem reconsentimento |
| SQL2-06 | Crítico | Sem schemas por módulo, RLS nem perfis de banco |
| SQL2-07 | Alto | Termo de Compromisso ausente. `aceite_lgpd` é por empresa, sem estado nem histórico |
| SQL2-08 | Alto | Sem evento de acesso, auditoria, interação IA e eventos de analytics |
| SQL2-09 | Alto | Vínculo participante–setor opcional, com FK simples e `SET NULL` |
| SQL2-10 | Alto | `CHECK (n >= 10)` rejeita a linha em vez de suprimir e registrar. Sem supressão complementar |
| SQL2-11 | Alto | O CHECK de valor único impede gravar o par dormir/acordar (Q07 e Q08) |
| SQL2-12 | Alto | Catálogo sem versão, licença, responsável, regra de pontuação nem imutabilidade |
| SQL2-13 | Alto | `epworth_total` gravado livremente, sem derivação dos 8 itens (SQL-C04 persiste) |
| SQL2-14 | Alto | `alerta_seguranca` sem tenant, com FKs simples, cascata e sem estado de encaminhamento |
| SQL2-15 | Alto | Indicador agregado e snapshot com FKs independentes do tenant |
| SQL2-16 | Médio | Sem `answer_state`. O check-in tem apenas o booleano `pulado` |
| SQL2-17 | Médio | Rascunhos sem expiração nem módulo atual. Sem rascunho do cadastro |
| SQL2-18 | Médio | Setor aceita quantidade 0 e a soma igual ao total não é validada |
| SQL2-19 | Médio | Exclusividade de opção ("Nenhuma") não é imposta |
| SQL2-20 | Médio | Sem fuso horário do participante e sem vínculo do check-in com a matrícula |
| SQL2-21 | Baixo | Duração padrão de 90 dias sem limite, sem tema e sem estado de conformidade |

Status da auditoria anterior: resolvidos B01, B05, M04 e M08. Parciais: C03, A08, A09, M01 e M12. Os demais persistem.

**Ajuste adotado (pedido do responsável):** o SQL V2 continua sendo rascunho. O modelo-alvo é o de `docs/database/POSTGRESQL_DESIGN.md`, atualizado na versão 0.2.0 para cobrir todas as entidades da seção 9 do PRD 2.3 e corrigir SQL2-01 a SQL2-21. As tabelas do SQL V2 que vêm de uma "especificação v1.1" ausente do PRD (`video_mia`, `silencio`, `feedback_qualitativo`, `feedback_snapshot`) ficam fora do MVP até confirmação (CONF-32).

## 5. Conflitos novos e atualizados

Registrados em `docs/decisions/CONFLICTS.md`: CONF-22 a CONF-36. Os conflitos CONF-01, 02, 04, 07, 12, 13 e 16 passam a RESOLVED pelo PRD 2.3. CONF-03 e CONF-11 são substituídos por CONF-25 e CONF-26.

## 6. Impacto por artefato

| Artefato | Mudança |
|---|---|
| Requisitos e rastreabilidade | RF-ORG vira RF-00 (épico E0). RF-01 a RF-15 reescritos com os critérios do PRD 2.3. Novos RS-18 (Termo de Compromisso como gate), RS-19 (acesso por link) e RS-20 (protocolo de autolesão). RNF-07 com os 32 eventos |
| ADRs | 0004, 0006, 0007, 0009 e 0010 revisados. Novos 0011 (formulários web e acesso por link) e 0012 (Termo de Compromisso e gate do painel) |
| TDD-000 | Canais híbridos, superfícies novas, fluxo ponta a ponta e perfis |
| TDD-001 e banco | Novas entidades: convite, token de link, sessão de preenchimento com expiração, rascunho do cadastro, versão e assinatura do Termo de Compromisso, comprovante de consentimento, evento de acesso, catálogo T0 v9. Vínculo obrigatório participante–setor. Mapeamento SQL V2 → modelo-alvo |
| TDD-002, OpenAPI e guias | Saem POST de consentimento e as rotas de assessments. Entra `form-links`. Eventos `participant.whatsapp_optin_ready`. Palavras-chave mapeadas. Superfícies de participante e de onboarding documentadas no OpenAPI |
| TDD-003, privacidade e segurança | Empresa controladora, CPF no cofre, k = 10 fixo, Termo de Compromisso, 4 perfis, incidente em 3 dias úteis, AES-256 em repouso, protocolo CVV 188 e SAMU 192 |
| Relatório LaTeX | Capítulos 0 a 13 e apêndices atualizados para a versão 0.2.0 |

## 7. Contrato-alvo comum (referência para todos os artefatos)

Os nomes abaixo valem para OpenAPI, TDDs, banco, requisitos e relatório. Quem precisar divergir registra a divergência aqui antes.

### 7.1 Superfície do participante: `/api/v1/participant/*` (ADR-0011)
Sessão em cookie `__Host-integra_part`, obtida pela troca do token do convite. Escritas exigem `Idempotency-Key` e CSRF.

| Operação | Descrição | Erros principais |
|---|---|---|
| `POST /participant/sessions` | Troca o token do convite (e, na retomada, o CPF) por sessão. Devolve empresa, campanha e estado (consentimento, T0) | 401 `invalid_link`, 410 `link_expired`, 429 |
| `GET /participant/consent/notice` | Versão vigente do Termo: 8 etapas, textos oficiais, hash e versão | 404 |
| `POST /participant/consent/steps/{step}/viewed` | Registra etapa visualizada (`consent_step_viewed`) | 422 |
| `POST /participant/consent` | CPF e três aceites (`terms`, `voluntariness`, `whatsapp_contact`). Cria eventos GRANTED e o comprovante | 409 `already_consented`, 422 `invalid_cpf`, 422 `acceptance_required` |
| `GET /participant/consent/receipt` | Comprovante com CPF mascarado, versão, data e hora e hash | 404 |
| `POST /participant/consent/withdraw` | Revogação pela web | 409 |
| `GET /participant/access-history` | Histórico de acessos aos dados do próprio participante (cláusula 6 do Termo de Compromisso), sem conteúdo nem identificação de pessoas | 401 |
| `GET /participant/assessments/current` | Sessão de preenchimento do T0 ou T1: módulo atual, prazo, versão do catálogo e itens | 403 `consent_required`, 410 `draft_expired` |
| `PUT /participant/assessments/{assessment_ref}/modules/{module_code}` | Grava e valida um módulo inteiro | 422 por item, 409 `catalog_version_mismatch` |
| `POST /participant/assessments/{assessment_ref}/restart` | Começar do zero | 409 |
| `POST /participant/assessments/{assessment_ref}/complete` | Conclui. Devolve resumo (módulos, Epworth "X de 24", data) | 422 `incomplete_assessment` |

### 7.2 Superfície da empresa no cadastro: `/api/v1/onboarding/company/*`
| Operação | Descrição |
|---|---|
| `POST /onboarding/company/sessions` | Troca o token de cadastro emitido pelo admin INTEGRA por sessão |
| `GET /onboarding/company/draft` e `PUT /onboarding/company/draft/steps/{step}` | Rascunho no servidor (etapas 1 a 4) |
| `GET /onboarding/company/cnpj-lookup/{cnpj}` | Consulta assistida (provedor real a definir) |
| `POST /onboarding/company/logo` | PNG 1:1, mínimo 512×512, revalidado e recodificado no servidor |
| `GET /onboarding/company/commitment-term` | Versão vigente do Termo de Compromisso |
| `POST /onboarding/company/submit` | Três aceites (`data_processing`, `brand_use`, `employee_communication`) e assinatura do Termo de Compromisso. Campanha fica `PENDING_REVIEW` |

### 7.3 Painel administrativo e da empresa (detalhamento na F7)
- Admin: emitir link de cadastro, aprovar cadastro, ativar campanha (exige compromisso vigente), gerar convites por setor, suspender ou rescindir compromisso, publicar versões do Termo e do Termo de Compromisso.
- Empresa: toda rota de `/api/v1/company/*` responde 403 `commitment_required` sem compromisso vigente. Recorte com n < 10 responde 422 `aggregate_scope_blocked` e é auditado.

### 7.4 Integration API (bot) versão 0.2.0
- **Saem:** `POST …/consents`, `GET …/assessments/active`, `POST …/assessments`, `PUT …/answers/{question_code}`, `POST …/complete` e o scope `wa.assessments.write`.
- **Ficam:** `GET …/consents/status`, `pause` (PAUSAR), `resume`, `withdraw` (SAIR) e `data-requests` com tipo `ACCESS` para MEUS DADOS.
- **Entra:** `POST …/participants/{participant_ref}/form-links` (scope `wa.forms.links`), com corpo `{ "form": "T1" | "T0_RESUME" }`. Devolve URL de uso único com validade de 24 horas.
- **Eventos novos** em `GET …/events`: `participant.whatsapp_optin_ready`, `participant.t0_completed`, `participant.reassessment_due` e `participant.consent_revoked`.
- `interactions` aceita o tipo `keyword_command` (evento `keyword_command_received`).

### 7.5 Entidades novas ou alteradas (schema → tabela)
- `org.registration_invite` (hash do token, prazo, estado), `org.registration_draft` (etapas, `expires_at`), `org.company` com DPO, canais internos, programa de bem-estar e restrição de WhatsApp.
- `org.contract_term_version` (inclui o Termo de Compromisso, imutável) e `org.commitment_signature_event` (append-only, estados SIGNED, DECLINED, SUSPENDED, RESCINDED, com signatário e campanha).
- `campaign.invite` (hash do token, campanha, setor, canal, estado, prazo) e `campaign.form_link` (link de uso único para T1 e retomada).
- `privacy.notice_version` com etapas, `privacy.consent_step_view`, `privacy.consent_event` com finalidades `terms`, `voluntariness` e `whatsapp_contact`, e `privacy.consent_receipt` (hash, versão, CPF mascarado).
- `identity.participant_identity` com CPF e telefone cifrados e HMAC, sem nome.
- `participant.participant` com setor obrigatório (FK composta), faixa etária, turno, janela preferida e fuso.
- `assessment.assessment_session` (módulo atual, `expires_at` de 3 dias, estado), catálogo T0 v9 (Q01 a Q25, ESS-01 a ESS-08) com `instrument_version` imutável e licença.
- `audit.access_event` (perfil, campanha, recorte, resultado permitido ou bloqueado, motivo) e eventos de analytics da seção 10 do PRD.
