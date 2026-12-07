# Catálogo de Requisitos — INTEGRA Sono (MVP)

Versão 0.1.0 · IN_REVIEW · 2026-12-07 · Fonte primária: PRD v1 (`Doc/Rascunho/PRD_INTEGRA_Sono_MVP_v1.docx.md`); complementar: Escopo §12.2–16. IDs RF/US preservam a numeração das fontes; RNF e RS (segurança/privacidade) são criados aqui.

## 1. Requisitos funcionais

| ID | Requisito | US (PRD) | Critérios de aceite (resumo, IDs CA) | Prioridade | Módulo |
|---|---|---|---|---|---|
| RF-01 | Ativação voluntária e privacidade | US1.1 | CA-1.1.1 primeira mensagem apresenta programa, MIA, finalidade, voluntariedade · CA-1.1.2 consentimento com versão, data, histórico · CA-1.1.3 sem consentimento nenhum dado pessoal coletado · CA-1.1.4 "sair" a qualquer momento | Essencial | Privacy & Consent, Participants |
| RF-02 | Preferências de horário, frequência, interrupção | US1.2 | CA-1.2.1 janela de sono e desaceleração configuráveis · CA-1.2.2 lembretes ligáveis individualmente · CA-1.2.3 nenhum lembrete fora da rotina (inclui noturnos) · CA-1.2.4 pausa interrompe imediatamente | Essencial | Participants |
| RF-03 | Scan modular com retomada | US2.1 | CA-2.1.1 módulos cobrem 15+6 dimensões · CA-2.1.2 retomada exata do bloco · CA-2.1.3 evento `scan_completed` | Essencial | Assessments |
| RF-04 | Epworth autorizada | US2.2 | CA-2.2.1 T0 e T1 · CA-2.2.2 escore 0–24 conforme versão aprovada · CA-2.2.3 explicação sem diagnóstico · CA-2.2.4 não diária | Essencial | Assessments |
| RF-05 | Check-in matinal | US3.1 | CA-3.1.1 horas, qualidade, recuperação, humor · CA-3.1.2 30–60 s · CA-3.1.3 pergunta extra opcional se sono ruim · CA-3.1.4 data da noite preservada · CA-3.1.5 `checkin_completed` | Essencial | Check-ins |
| RF-06 | Check-in diurno opcional | US3.2 | CA-3.2.1 variáveis distribuídas na semana · CA-3.2.2 ≤ 3–4 por interação · CA-3.2.3 vontade ≠ atividade realizada · CA-3.2.4 sem cobrança | Essencial | Check-ins |
| RF-07 | Hábitos e contexto (noturno) | US3.3 | CA-3.3.1 cafeína, tela, desaceleração, estratégia · CA-3.3.2 horário do participante · CA-3.3.3 não estimular uso de celular · CA-3.3.4 contexto ocupacional no scan e quando mudar | Essencial | Check-ins |
| RF-08 | Biblioteca de estratégias | US4.1 | CA-4.1.1 4 estratégias do escopo · CA-4.1.2 tema, evidência, versão, responsável · CA-4.1.3 Mito/Evidência/Ainda Não Sabemos · CA-4.1.4 `content_viewed` | Essencial | Content |
| RF-10 | Personalização com explicação | US4.2 | CA-4.2.1 8 regras da tabela do escopo · CA-4.2.2 "Por que estou recebendo isso?" · CA-4.2.3 nada fora de regras aprovadas | Essencial | Content (regras) |
| RF-09 | Experimento de 7 dias | US5.1, US5.2 | CA-5.1.1 5 estratégias · CA-5.1.2 meta 3/5/7 · CA-5.1.3 lembretes opcionais · CA-5.1.4 plano antes de confirmar · CA-5.1.5 eventos started/logged/finished · CA-5.2.1 Sim/Parcialmente/Não + comentário · CA-5.2.2 sem penalidade · CA-5.2.3 avaliação final manter/adaptar/outra · CA-5.2.4 sem causalidade | Essencial | Experiments |
| RF-11 | Panorama individual | US6.1 | CA-6.1.1 indicadores por dimensão · CA-6.1.2 período, n, limitações · CA-6.1.3 sem escore global · CA-6.1.4 associações só com n mínimo e linguagem associativa · CA-6.1.5 oportunidade × duração como observação | Essencial | Insights |
| RF-12 | Reavaliação T1 | US6.2 | CA-6.2.1 Epworth + instrumentos T1 · CA-6.2.2 perdas consideradas · CA-6.2.3 evolução ≠ causalidade · CA-6.2.4 `reassessment_completed` | Essencial | Assessments, Insights |
| RF-13 | Painel corporativo agregado | US7.1 | CA-7.1.1 10 grupos de indicadores · CA-7.1.2 k configurável + proteção por filtros · CA-7.1.3 nenhum registro individual/ranking · CA-7.1.4 T0–T1 com perdas | Essencial | Insights |
| RF-15 | Painel administrativo e auditoria | US7.2 | CA-7.2.1 5 perfis · CA-7.2.2 trilha de auditoria · CA-7.2.3 consentimentos versionados | Essencial | Identity & Access, Audit |
| RF-14 | Orientação para atendimento | US8.1 | CA-8.1.1 sinais do protocolo → mensagens aprovadas · CA-8.1.2 nunca emergência · CA-8.1.3 encaminhamento com orientação, motivo, estado | Essencial | Safety & Referrals |
| RF-14b | Limites da IA | US8.2 | CA-8.2.1 proibições testadas · CA-8.2.2 fluxos alternativos · CA-8.2.3 interação registra tipo/contexto/regra/resultado | Essencial | Integration API (registro), bot (execução) |
| RF-ORG | Cadastro de empresa (protótipo 1) | — (protótipo) | Ver PROTOTYPES_REVIEW; validações no backend | Essencial (operacional) | Organizations |
| RF-16 | Tendências multidimensionais avançadas | — | — | Posterior | fora do MVP |
| RF-17 | Wearables | — | — | Posterior | fora do MVP |

## 2. Requisitos não funcionais

| ID | Categoria | Requisito | Fonte |
|---|---|---|---|
| RNF-01 | Integração | WhatsApp Business oficial; bot externo consome API versionada; sem acesso ao banco | PRD §5; Prompt |
| RNF-02 | Dados | Registros longitudinais separados da identificação direta | PRD §5 |
| RNF-03 | Dados | Diferenciar ausente, ignorado, não aplicável, recusado e negativo | PRD §5 |
| RNF-04 | Dados | Preservar data da noite avaliada (`data_referencia`) com timezone explícito | PRD §5 |
| RNF-05 | UX | WCAG 2.2 AA; check-in 30–60 s; alternativa a formulários longos | PRD §5; Prompt |
| RNF-06 | Operação | Monitorar custo por conversa, IA, armazenamento, infraestrutura (sem conteúdo sensível) | PRD §5 |
| RNF-07 | Analytics | Eventos: scan_started, scan_completed, checkin_completed, content_viewed, experiment_started, experiment_logged, experiment_finished, reminder_disabled, reassessment_completed | PRD §5 |
| RNF-08 | Disponibilidade | Piloto: 99% mensal em horário 06–23h local; RPO ≤ 24 h; RTO ≤ 4 h (proposta) | Proposta |
| RNF-09 | Desempenho | API p95 < 300 ms nas rotas de integração com 50 req/s | Proposta |
| RNF-10 | Manutenibilidade | Monólito modular; módulos só se comunicam por interfaces de aplicação | ADR-0001 |

## 3. Requisitos de segurança e privacidade (RS)

| ID | Requisito | Verificação |
|---|---|---|
| RS-01 | Consentimento registrado antes de qualquer coleta de dado pessoal/saúde (gate no backend) | teste negativo API |
| RS-02 | Consentimento append-only, versionado, revogável, com reconsentimento | unit + integração |
| RS-03 | Identificadores diretos cifrados (AEAD) com chave fora do banco; busca por HMAC com chave versionada | integração |
| RS-04 | Isolamento de tenant em toda consulta; FKs compostas; RLS como defesa adicional | testes BOLA/IDOR |
| RS-05 | Empresa contratante só acessa agregados com k configurável e supressão complementar | testes de agregação |
| RS-06 | Bot autenticado como service principal (OAuth2 client credentials), scopes mínimos, rotação/revogação | contract + API tests |
| RS-07 | Idempotency-Key em criações; 409 em conflito; Problem Details (RFC 9457) | contract tests |
| RS-08 | Logs estruturados sem PII/saúde; correlation-id aleatório | teste de redaction |
| RS-09 | Argon2id; MFA (TOTP) para todos os perfis do painel (proposta CONF-18) | API tests |
| RS-10 | Rate limiting por serviço/usuário/IP; 429 + Retry-After | API tests |
| RS-11 | Upload de logo: MIME real, dimensões, tamanho, re-encoding, storage privado | security tests |
| RS-12 | Sem enumeração de telefone/CPF (respostas indistinguíveis) | API tests |
| RS-13 | Auditoria append-only de acessos e alterações (quem/quando/o quê/escopo, sem conteúdo) | integração |
| RS-14 | Backups criptografados com restore testado | runbook + teste |
| RS-15 | Nenhum dado de saúde/identificador enviado a LLM sem avaliação aprovada | revisão de contrato |
| RS-16 | Profissional assistencial: acesso individual mínimo, justificado, temporário e auditado | API tests |
| RS-17 | Elegibilidade ≥ 18 anos salvo decisão jurídica | unit |

## 4. Matriz dimensões do Scan × catálogo SQL (CONF-07)

| Dimensão (PRD US2.1) | Pergunta(s) SQL | Situação |
|---|---|---|
| Duração | Q10, Q11 | parcial (sem horas estimadas) |
| Qualidade | Q17 | ok |
| Recuperação | Q18, Q19 | ok |
| Sonolência | ESS-01..08 | depende OQ-SCI-01 |
| Humor | Q20 | ok |
| Fadiga | — | **ausente** |
| Concentração | Q21 | ok |
| Produtividade percebida | — | **ausente** |
| Apetite | — | **ausente** |
| Atividade física | — | **ausente** |
| Cafeína | Q14, Q15 | ok |
| Telas | Q16 | ok |
| Hábitos noturnos (alimentação, álcool, exercício, desaceleração) | — | **ausente** |
| Regularidade | Q10/Q11 (calculada) | ok |
| Contexto ocupacional (turno, deslocamento, entrada) | Q06 | parcial |
| Continuidade do sono | Q12, Q13, Q22 | ok |
| Ambiente | Q23, Q24 | parcial (temperatura, conforto ausentes) |
| Sono e segurança (dirigir/operar) | — | **ausente** (crítico para Safety) |
| Sinais de distúrbios | Q27, Q28 | ok |
| Contexto pessoal | Q25 | ok (revisar "medicações") |
| Preocupações antes de dormir | Q26 | ok |
