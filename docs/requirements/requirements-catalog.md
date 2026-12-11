# Catálogo de Requisitos: INTEGRA Sono (MVP)

Versão 0.2.0 · IN_REVIEW · 2026-12-11 · Fonte primária: PRD 2.3 (`Doc/Rascunho/V2/Requisitos.md`). Decisões e contrato-alvo: `docs/audit/V2_DELTA_REVIEW.md` (seções 2 e 7). Os IDs RF e US preservam a numeração do PRD. Os IDs RNF e RS (segurança e privacidade) são criados aqui. Os critérios de aceite (CA) derivam literalmente dos critérios do PRD e seguem o padrão `CA-<épico>.<história>.<item>`. O épico E0 usa `CA-0.x.y`.

## Histórico

| Versão | Data | Descrição |
|---|---|---|
| 0.1.0 | 2026-12-07 | Catálogo inicial a partir do PRD v1 e do Escopo §12.2 a §16 |
| 0.2.0 | 2026-12-11 | Reescrita a partir do PRD 2.3. RF-ORG passa a RF-00 (épico E0). Critérios de aceite das US1.1 a US8.2 atualizados, com os itens novos (8 etapas, 3 aceites, CPF mascarado, comprovante, palavras-chave, rascunho de 3 dias, n ≥ 10 fixo, Termo de Compromisso, recorte bloqueado auditado, protocolo CVV e SAMU). RNF com governança contratual, TLS 1.3 e AES-256. RS-01 a RS-17 revistos e RS-18 a RS-21 novos. A matriz de dimensões passa a cruzar os itens do T0 v9 com as cinco dimensões |

## 1. Requisitos funcionais (resumo)

| ID | Requisito | US (PRD 2.3) | Critérios | Prioridade | Módulo |
|---|---|---|---|---|---|
| RF-00 | Cadastro da empresa e governança do piloto | E0, §6.2, §6.4 | CA-0.1.1 a CA-0.1.8, CA-0.2.1 a CA-0.2.9, CA-0.3.1 a CA-0.3.6 | Essencial | Organizations, Campaigns |
| RF-01 | Termo de Consentimento em 8 etapas | US1.1, §6.1 | CA-1.1.1 a CA-1.1.10 | Essencial | Privacy & Consent, Participants |
| RF-02 | Preferências de mensagens | US1.2 | CA-1.2.1 a CA-1.2.8 | Essencial | Participants |
| RF-03 | Scan modular web com retomada (T0) | US2.1, §6.3 | CA-2.1.1 a CA-2.1.11 | Essencial | Assessments |
| RF-04 | Epworth autorizada | US2.2 | CA-2.2.1 a CA-2.2.7 | Essencial | Assessments |
| RF-05 | Check-in matinal | US3.1 | CA-3.1.1 a CA-3.1.6 | Essencial | Check-ins |
| RF-06 | Check-in diurno opcional | US3.2 | CA-3.2.1 a CA-3.2.3 | Essencial | Check-ins |
| RF-07 | Check-in noturno e hábitos | US3.3 | CA-3.3.1 a CA-3.3.5 | Essencial | Check-ins |
| RF-08 | Biblioteca de estratégias | US4.1 | CA-4.1.1 a CA-4.1.4 | Essencial | Content |
| RF-09 | Experimento de 7 dias | US5.1, US5.2 | CA-5.1.1 a CA-5.1.5, CA-5.2.1 a CA-5.2.4 | Essencial | Experiments |
| RF-10 | Personalização com transparência | US4.2 | CA-4.2.1 a CA-4.2.4 | Essencial | Content (regras) |
| RF-11 | Panorama semanal individual | US6.1 | CA-6.1.1 a CA-6.1.6 | Essencial | Insights |
| RF-12 | Reavaliação T1 e devolutiva | US6.2 | CA-6.2.1 a CA-6.2.5 | Essencial | Assessments, Insights |
| RF-13 | Painel corporativo agregado | US7.1 | CA-7.1.1 a CA-7.1.6 | Essencial | Insights, Organizations |
| RF-14 | Orientação e protocolo de segurança | US8.1 | CA-8.1.1 a CA-8.1.4 | Essencial | Safety & Referrals |
| RF-14b | Limites da IA | US8.2 | CA-8.2.1 a CA-8.2.8 | Essencial | Integration API (registro), bot (execução) |
| RF-15 | Painel administrativo e perfis | US7.2 | CA-7.2.1 a CA-7.2.4 | Essencial | Identity & Access, Audit |
| RF-16 | Tendências multidimensionais avançadas | — | — | Posterior | fora do MVP |
| RF-17 | Wearables e dispositivos (Etapa C) | PRD §2.3 | — | Posterior | fora do MVP |

Fora do MVP também: os campos apetite, vontade de doces e atividade física (retirados pelo PRD 2.3) e as entidades `video_mia`, `silencio`, `feedback_qualitativo` e `feedback_snapshot` do SQL V2 (CONF-32, OQ-PROD-10).

## 2. Critérios de aceite por requisito

### RF-00: Cadastro da empresa e governança do piloto (E0)

Critérios do épico E0:
- **CA-0.1.1** Formulário em 5 etapas com stepper e salvamento automático de rascunho. O rascunho fica no servidor. O prazo do rascunho do cadastro está pendente (CONF-34, OQ-PROD-07).
- **CA-0.1.2** O CNPJ é validado pelos dígitos verificadores, com preenchimento assistido dos dados cadastrais. O provedor da consulta está a definir (`cnpj-lookup`).
- **CA-0.1.3** A soma de colaboradores por setor deve ser igual ao total informado, com bloqueio de avanço em caso de divergência (evento `sector_sum_mismatch`).
- **CA-0.1.4** A logo é obrigatória, em PNG quadrado, com no mínimo 512×512 px.
- **CA-0.1.5** Ao menos um setor é cadastrado.
- **CA-0.1.6** Três aceites obrigatórios para envio: tratamento de dados (`data_processing`), uso do logo e do nome (`brand_use`) e comunicação aos colaboradores (`employee_communication`).
- **CA-0.1.7** O resumo final é editável antes do envio, com retorno a qualquer etapa.
- **CA-0.1.8** A conclusão gera o registro da campanha e libera a geração de convites. No contrato-alvo, a campanha fica `PENDING_REVIEW` até a aprovação do admin INTEGRA e só é ativada com Termo de Compromisso vigente (OQ-PROD-09).

Regras de campo do cadastro (PRD §6.2):
- **CA-0.2.1** CNPJ com 14 dígitos, dois dígitos verificadores e máscara 00.000.000/0000-00. Razão social obrigatória. Nome fantasia opcional.
- **CA-0.2.2** Setor de atuação obrigatório, com as opções Tecnologia da Informação, Saúde, Educação, Indústria, Comércio, Serviços Financeiros, Serviços, Agronegócio, Poder Público e Outro. Porte obrigatório (MEI, ME, EPP, Médio, Grande).
- **CA-0.2.3** Site institucional opcional, com URL completa iniciada por `https://`. Telefone institucional opcional, com 10 ou 11 dígitos. Endereço da sede opcional.
- **CA-0.2.4** A logo tem pré-visualização e mensagem de erro específica por tipo, proporção e resolução, e é validada de novo no servidor (RS-11).
- **CA-0.2.5** Total de colaboradores obrigatório, com mínimo 1. Cada setor tem nome e quantidade maior que zero, e a tela mostra um indicador visual de conferência da soma.
- **CA-0.2.6** Responsável pelo piloto com nome, cargo, e-mail e telefone obrigatórios, e-mail válido e telefone com 10 ou 11 dígitos. DPO da empresa com nome e e-mail obrigatórios e e-mail válido.
- **CA-0.2.7** Programa de bem-estar (Sim ou Não) obrigatório. Se Sim, o nome do programa é obrigatório. Restrição de WhatsApp corporativo (Sim ou Não) obrigatória. Se Sim, a descrição é obrigatória.
- **CA-0.2.8** Canais de comunicação interna em múltipla escolha (E-mail, Mural físico, Intranet, Grupos de WhatsApp, Outro). Expectativa de início obrigatória.
- **CA-0.2.9** Duração do piloto em 30, 60, 90 dias ou Outro, com padrão de 90 dias. A harmonização com o Termo (30 dias extensíveis até 12 semanas) está pendente (CONF-25).

Termo de Compromisso de Vedação de Acesso Individual (PRD §6.4, ADR-0012):
- **CA-0.3.1** A empresa assina eletronicamente o Termo de Compromisso no ato do cadastro, como condição para ativar a campanha (evento `commitment_signed`). A validade da assinatura eletrônica simples está pendente (OQ-LGPD-18).
- **CA-0.3.2** O compromisso é versionado, e a versão assinada fica vinculada à campanha.
- **CA-0.3.3** A recusa em assinar impede a ativação da campanha (evento `commitment_declined`).
- **CA-0.3.4** O Termo de Consentimento do colaborador cita o compromisso como garantia.
- **CA-0.3.5** O descumprimento é tratado como incidente de segurança e segue o fluxo de comunicação à ANPD quando houver risco aos titulares (evento `individual_access_sanctioned`).
- **CA-0.3.6** A regra de recorte mínimo de 10 participantes não integra o compromisso. Ela permanece no Termo de Consentimento (etapa 5), na US7.1 e nos RNF, e é aplicada tecnicamente pelo painel.

### RF-01: Termo de Consentimento em 8 etapas (US1.1)
- **CA-1.1.1** O termo é apresentado em 8 etapas navegáveis, cada uma com narrativa da MIA em linguagem simples e o texto oficial disponível em bloco expansível. Cada etapa visualizada gera `consent_step_viewed`.
- **CA-1.1.2** A barra de progresso indica "Etapa X de 8".
- **CA-1.1.3** Não é possível avançar sem marcar os três aceites finais: termo (`terms`), voluntariedade (`voluntariness`) e autorização de contato por WhatsApp (`whatsapp_contact`). O protótipo exibe um quarto aceite (CONF-22, OQ-PROD-08).
- **CA-1.1.4** O aceite registra CPF, data, hora e versão do termo (v1.0 no PRD, com divergência de versão registrada em CONF-22). O nome do titular não é coletado em nenhuma etapa.
- **CA-1.1.5** É emitido comprovante imprimível e copiável, com CPF mascarado (`***.999.999-**`), data, hora e versão. O comprovante é emitido e arquivado no servidor (PRD §7).
- **CA-1.1.6** Nenhum dado pessoal é coletado antes do aceite.
- **CA-1.1.7** A revogação por palavra-chave é imediata e não notifica o gestor.
- **CA-1.1.8** As palavras-chave de atendimento são MEUS DADOS, PAUSAR e SAIR (PRD §6.1, etapa 8). Cada comando recebido gera `keyword_command_received`.
- **CA-1.1.9** O texto da etapa 2 identifica a empresa contratante como controladora, a Morpheus como operadora e o DPO indicado pela controladora. Os dados da empresa exibidos vêm do servidor, pelo token do convite, e nunca de parâmetros da URL (PROT-V2-05).
- **CA-1.1.10** A etapa 8 informa a retenção: ciclo do piloto de 30 dias, extensível até 12 semanas, com exclusão ou anonimização conforme o RIPD e manutenção apenas de séries agregadas para o PGR (CONF-25, OQ-LGPD-04).

### RF-02: Preferências de mensagens (US1.2)
- **CA-1.2.1** Horário de desaceleração e janela de sono configuráveis.
- **CA-1.2.2** Lembretes ativáveis e desativáveis individualmente (evento `reminder_disabled`).
- **CA-1.2.3** Nenhum lembrete é enviado em horário incompatível com a rotina informada, inclusive para trabalhadores noturnos. As opções de turno do T0 estão pendentes (CONF-29, OQ-SCI-07).
- **CA-1.2.4** O comando de pausa interrompe os envios imediatamente.
- **CA-1.2.5** O horário preferido de resposta é coletado no T0: manhã (6h às 12h), tarde (12h às 18h), noite (18h às 22h) ou indiferente.
- **CA-1.2.6** A janela escolhida limita todo envio.
- **CA-1.2.7** "Indiferente" é mutuamente exclusivo com as demais opções, com validação no backend (CONF-30).
- **CA-1.2.8** Nenhum lembrete é enviado fora da janela, inclusive para trabalhadores noturnos.

### RF-03: Scan modular web com retomada (US2.1)
- **CA-2.1.1** Estrutura em 5 módulos conforme a seção 6.3 do PRD (módulos 0 a 4).
- **CA-2.1.2** 25 itens obrigatórios, com validação por módulo. Gênero (Q01) e a faixa "Menos de 18 anos" (Q02) dependem de CONF-24 e CONF-26. CPF e telefone (Q03, Q04) dependem da fonte única em CONF-23.
- **CA-2.1.3** O rascunho é persistido no servidor com prazo de retomada de 3 dias.
- **CA-2.1.4** O participante tem opção explícita de retomar ou começar do zero.
- **CA-2.1.5** A conclusão é registrada pelo evento `t0_completed`.
- **CA-2.1.6** A retomada abre o módulo exato em que o participante parou (evento `t0_resumed`).
- **CA-2.1.7** O scan cobre as dimensões instrumentadas nos itens da seção 6.3: regularidade de horários, latência, continuidade, duração estimada, qualidade percebida, recuperação, sonolência, humor, clareza mental e concentração no trabalho, cafeína, telas, ambiente de dormir, contexto pessoal, preocupações antes de dormir e sinais de alerta (matriz na seção 5).
- **CA-2.1.8** Todos os itens são obrigatórios para concluir o módulo. Os erros aparecem por item, com foco no primeiro campo inválido (PRD §6.3).
- **CA-2.1.9** A conclusão gera um resumo com módulos concluídos, pontuação Epworth e data.
- **CA-2.1.10** A versão do instrumento aplicada é registrada e fica imutável após o envio (PRD §3, regra c).
- **CA-2.1.11** Em Q22, "Nenhuma das opções" é exclusiva e "Outros (informar)" abre campo de descrição obrigatório (CONF-31).

### RF-04: Epworth autorizada (US2.2)
- **CA-2.2.1** A escala é aplicada no Scan (T0) e reaplicada no encerramento (T1).
- **CA-2.2.2** A pontuação de 0 a 24 é calculada conforme a versão aprovada pelo responsável científico (OQ-SCI-01).
- **CA-2.2.3** A IA explica o resultado como medida autorrelatada, sem comunicar diagnóstico de apneia, insônia ou outros distúrbios.
- **CA-2.2.4** A escala não é repetida diariamente. A sonolência cotidiana usa uma pergunta breve separada.
- **CA-2.2.5** Os 8 itens da versão brasileira validada são aplicados integralmente, com instruções, opções de resposta, licença e condições de reprodução respeitadas (OQ-SCI-01, CONF-06).
- **CA-2.2.6** A pontuação é calculada automaticamente e exibida como "X de 24". A faixa interpretativa é definida pela equipe científica (OQ-SCI-08). A conclusão gera `ess_completed`.
- **CA-2.2.7** A pontuação da Epworth não é repetida nos check-ins diários.

### RF-05: Check-in matinal (US3.1)
- **CA-3.1.1** Perguntas: horas dormidas (estimativa), qualidade percebida (Boa, Razoável, Ruim), sensação de recuperação (Descansado, Um pouco cansado, Muito cansado) e humor ao despertar.
- **CA-3.1.2** Conclusão em 30 a 60 segundos nos testes de usabilidade.
- **CA-3.1.3** Se o sono for ruim, há uma pergunta adicional opcional sobre dificuldade para adormecer ou despertares, sem exigir resposta completa.
- **CA-3.1.4** A data da noite avaliada é preservada mesmo com resposta no dia seguinte (OQ-WA-14).
- **CA-3.1.5** O evento `checkin_completed` é registrado.
- **CA-3.1.6** O check-in matinal usa as mesmas escalas do T0 para permitir a comparação T0–T1. O catálogo do check-in está pendente (CONF-08, OQ-SCI-06).

### RF-06: Check-in diurno opcional (US3.2)
- **CA-3.2.1** As variáveis do escopo (energia, sonolência, humor, concentração, raciocínio e cansaço interferindo nas atividades) são distribuídas ao longo da semana. Apetite, doces e atividade física não fazem parte do MVP.
- **CA-3.2.2** No máximo 3 a 4 variáveis por interação.
- **CA-3.2.3** A interação é opcional, sem cobrança por ausência.

### RF-07: Check-in noturno e hábitos (US3.3)
- **CA-3.3.1** Perguntas: cafeína nas últimas horas (quantidade e horário), tempo de tela antes de dormir, momento de desaceleração e oferta de estratégia breve.
- **CA-3.3.2** O horário é escolhido pelo participante.
- **CA-3.3.3** A conversa não estimula o uso prolongado do celular.
- **CA-3.3.4** Hábitos e contexto ocupacional (turno, deslocamento) são registrados no scan inicial e quando houver mudança.
- **CA-3.3.5** O "Modo Desaceleração Noturna" é oferecido no check-in noturno como estratégia breve guiada pela MIA.

### RF-08: Biblioteca de estratégias (US4.1)
- **CA-4.1.1** Estratégias do escopo: desconexão digital, ritual de desaceleração, regularidade e luz natural, cafeína e hábitos noturnos.
- **CA-4.1.2** Cada conteúdo registra tema, evidência, versão e responsável científico.
- **CA-4.1.3** O conteúdo diferencia evidência, hipótese e "Ainda Não Sabemos" (princípio Mito, Evidência e Ainda Não Sabemos, OQ-DB-05).
- **CA-4.1.4** O evento `content_viewed` é registrado.

### RF-09: Experimento de 7 dias (US5.1 e US5.2)
- **CA-5.1.1** Estratégias oferecidas: reduzir telas antes de dormir, ritual de desaceleração, observar o horário da última cafeína, horários consistentes e momento de relaxamento.
- **CA-5.1.2** Meta configurável em 3, 5 ou 7 dias.
- **CA-5.1.3** Lembretes opcionais e configuráveis.
- **CA-5.1.4** O plano é exibido antes da confirmação.
- **CA-5.1.5** Os eventos `experiment_started`, `experiment_logged` e `experiment_finished` são registrados.
- **CA-5.2.1** O registro diário tem uma pergunta (Sim, Parcialmente, Não), com opção de comentário sobre dificuldade ou benefício (texto livre fora de LLM e agregados, OQ-DB-10).
- **CA-5.2.2** A ausência não gera penalidade nem sequência perdida. A mensagem de não cumprimento é sem culpa: "Experimentos servem para descobrir o que cabe, ou não cabe, na rotina".
- **CA-5.2.3** A avaliação final pergunta se a estratégia coube na rotina e se o participante prefere manter, adaptar ou experimentar outra.
- **CA-5.2.4** O experimento não é apresentado como ensaio clínico nem atribui causalidade.

### RF-10: Personalização com transparência (US4.2)
- **CA-4.2.1** As 8 regras da tabela do escopo são implementadas: sono curto recorrente leva a educação sobre duração e regularidade. Dificuldade para desconectar leva a ritual breve e redução de estímulos. Cafeína próxima ao sono leva a experimento de ajuste de horário. Sono irregular leva a observação de consistência. Cansaço diurno leva a estratégia breve e avaliação de orientação profissional. Sonolência com risco ocupacional leva a mensagem de segurança prioritária. Queixas persistentes levam a sugestão de avaliação profissional. Registros insuficientes levam a pedido de observações sem conclusões.
- **CA-4.2.2** Toda sugestão permite a pergunta "Por que estou recebendo isso?", com resposta que esclarece o gatilho e nega diagnóstico.
- **CA-4.2.3** A IA não gera conteúdo fora das regras aprovadas.
- **CA-4.2.4** Enquetes, quizzes e microexperimentos são registrados como dados de engajamento, conforme o Termo de Consentimento.

### RF-11: Panorama semanal individual (US6.1)
- **CA-6.1.1** Indicadores separados por dimensão: duração estimada, média de noites válidas, regularidade (variação de horários), qualidade percebida, recuperação matinal, despertares noturnos, sonolência diurna, energia, humor, fadiga, concentração, funcionamento no trabalho, cafeína, tempo de tela, hábitos de desaceleração e experimentos.
- **CA-6.1.2** Cada indicador exibe período, número de registros e limitações dos dados.
- **CA-6.1.3** Não existe pontuação global de saúde.
- **CA-6.1.4** Associações só são exibidas com quantidade mínima de registros (regra científica a definir, OQ-SCI-05) e em linguagem de associação ("apresentaram", nunca "causaram").
- **CA-6.1.5** A métrica oportunidade versus duração do sono é apresentada como observação, sem diagnóstico de eficiência.
- **CA-6.1.6** Todo indicador exibe o número de registros que o compõe.

### RF-12: Reavaliação T1 e devolutiva (US6.2)
- **CA-6.2.1** A Epworth e os instrumentos definidos são reaplicados no encerramento, pela web, com link de uso único enviado pelo bot (`form-links`, formulário `T1`).
- **CA-6.2.2** A comparação T0–T1 considera perdas de acompanhamento e diferenças de participação.
- **CA-6.2.3** A devolutiva individual distingue evolução autorrelatada de impacto causal.
- **CA-6.2.4** O evento `reassessment_completed` é registrado.
- **CA-6.2.5** As exibições por recorte respeitam o limite mínimo de 10 participantes.

### RF-13: Painel corporativo agregado (US7.1)
- **CA-7.1.1** Indicadores por grupo: alcance (convidados e ativos), adesão (percentual de conclusão do scan), engajamento (check-ins e continuidade), educação (palestra e quiz, CONF-20), experimentação (iniciados e concluídos), sono (tendências agregadas de duração e qualidade), recuperação, sonolência, funcionamento e aceitação (satisfação e facilidade).
- **CA-7.1.2** O tamanho mínimo de grupo é fixo em 10 participantes (n ≥ 10), com supressão automática de recortes menores (evento `aggregate_suppressed`) e proteção contra reidentificação por filtros.
- **CA-7.1.3** Nenhum registro individual é exibido, e não há ranking de saúde, produtividade ou sono.
- **CA-7.1.4** A comparação T0–T1 tem tratamento de perdas documentado.
- **CA-7.1.5** O acesso da empresa ao painel depende da assinatura do Termo de Compromisso. Sem assinatura vigente, o painel fica bloqueado: 403 `commitment_required` e evento `panel_access_blocked`.
- **CA-7.1.6** Toda tentativa de recorte que resultaria em grupo menor que 10 é bloqueada e registrada como evento de auditoria (422 `aggregate_scope_blocked`), e não apenas exibida como vazia.

### RF-14: Orientação e protocolo de segurança (US8.1)
- **CA-8.1.1** Sinais de alerta (sonolência ao dirigir ou operar equipamentos, pausas respiratórias observadas, sensação de sufocamento ou engasgo noturno, ronco intenso frequente, queixas persistentes) acionam mensagens de segurança aprovadas previamente e convite à avaliação profissional (OQ-SCI-04, OQ-SCI-09).
- **CA-8.1.2** A menção a autolesão ou ideação suicida aciona protocolo imediato de acolhimento, com indicação do CVV (188), do SAMU (192) e orientação de contato com a equipe de saúde (evento `safety_protocol_triggered`).
- **CA-8.1.3** O sistema nunca se apresenta como serviço de emergência.
- **CA-8.1.4** Os encaminhamentos são registrados com a orientação apresentada, o motivo e o estado, sem presumir atendimento realizado.

### RF-14b: Limites da IA (US8.2)
- **CA-8.2.1** As proibições absolutas são implementadas e testadas: diagnosticar apneia, insônia, depressão ou qualquer condição, atribuir causalidade, prescrever ou modificar tratamentos, encaminhar dados individuais à empresa e garantir monitoramento de emergências.
- **CA-8.2.2** Há fluxos alternativos para mensagens não compreendidas, indisponibilidade de serviços e falhas de envio.
- **CA-8.2.3** Cada interação registra tipo, contexto autorizado, regra acionada e resultado.
- **CA-8.2.4** A IA opera com regras determinísticas e conteúdo aprovado cientificamente.
- **CA-8.2.5** Em interações abertas, o modelo de linguagem recebe apenas o texto necessário, sem dados identificáveis (RS-15).
- **CA-8.2.6** Toda sugestão personalizada oferece a opção "Por que estou recebendo isso?", com explicação do gatilho.
- **CA-8.2.7** É proibido usar qualquer dado ou indicador do programa para fins discriminatórios, punitivos, rankings ou avaliação de desempenho individual (art. 6º, IX, da LGPD, RS-21).
- **CA-8.2.8** As mensagens no WhatsApp adotam minimização de conteúdo, sem nomes de doenças nem escores clínicos.

### RF-15: Painel administrativo e perfis (US7.2)
- **CA-7.2.1** Os quatro perfis definidos no Termo têm permissões distintas: colaborador, empresa contratante (agregados), responsável científico ou admin INTEGRA e DPO ou admin técnico (CONF-09, CONF-35).
- **CA-7.2.2** Há trilha de auditoria de acessos e alterações.
- **CA-7.2.3** A gestão de consentimentos é versionada.
- **CA-7.2.4** O perfil "profissional assistencial autorizado" permanece como decisão pendente e fica desativado até a decisão (CONF-27).

## 3. Requisitos não funcionais

| ID | Categoria | Requisito | Fonte |
|---|---|---|---|
| RNF-01 | Integração | WhatsApp Business oficial (Meta Cloud API), templates, janela de 24 horas e opt-in. Formulários web responsivos, sem instalação de aplicativo. O bot externo consome a API versionada e não acessa o banco | PRD 2.3 §8, ADR-0011 |
| RNF-02 | Dados | Banco estruturado para registros longitudinais, separado da identificação direta, com `pseudo_id` (`participant_id` interno e `participant_ref` opaco para o bot) | PRD 2.3 §8 |
| RNF-03 | Dados | Diferenciação entre resposta ausente, ignorada e explicitamente negativa, além de não aplicável e recusada (`answer_state`) | PRD 2.3 §8 |
| RNF-04 | Dados | Preservação da data da noite avaliada (`data_referencia`) no fuso explícito do participante | PRD 2.3 §8 |
| RNF-05 | UX | Acessibilidade (WCAG 2.2 AA), leitores de tela, linguagem clara, retomada de preenchimento, validação por campo e check-in concluído em 30 a 60 segundos | PRD 2.3 §8 |
| RNF-06 | Operação | Monitoramento de custo por conversa, uso de IA, armazenamento e infraestrutura, sem conteúdo sensível | PRD 2.3 §8 |
| RNF-07 | Analytics | Eventos da seção 10 do PRD (lista completa na seção 3.1) | PRD 2.3 §10 |
| RNF-08 | Disponibilidade | Piloto: 99% mensal no horário de 6h às 23h local. RPO ≤ 24 h e RTO ≤ 4 h (proposta) | Proposta |
| RNF-09 | Desempenho | API com p95 < 300 ms nas rotas de integração, com 50 req/s | Proposta |
| RNF-10 | Manutenibilidade | Monólito modular. Os módulos só se comunicam por interfaces de aplicação | ADR-0001 |
| RNF-11 | Governança contratual | Termo de Compromisso de Vedação de Acesso Individual assinado pela controladora como condição de ativação da campanha. Bloqueio do painel sem assinatura vigente. Auditoria de acessos e de tentativas. Descumprimento tratado como incidente de segurança | PRD 2.3 §8, ADR-0012 |
| RNF-12 | Dados | O CPF é o identificador do aceite do Termo, armazenado cifrado e exibido apenas mascarado em relatórios e comprovantes. Telefone também mascarado. O setor é a única dimensão organizacional de recorte por participante. Instrumentos e termos têm versionamento imutável | PRD 2.3 §8, ADR-0006 |
| RNF-13 | Segurança e LGPD | Autenticação e autorização, TLS 1.3 em trânsito e AES-256 em repouso (OQ-INF-07, CONF-19), RBAC, MFA, menor privilégio e auditoria imutável de acessos. Comunicação de incidentes à ANPD pela controladora, com apoio da operadora, em até 3 dias úteis (Resolução CD/ANPD nº 15/2024). RIPD. Mecanismos de correção, pausa, retomada, exportação e eliminação | PRD 2.3 §6.1 etapa 6, §8 |
| RNF-14 | IA | Regras limitadas a conteúdo aprovado cientificamente, sem geração autônoma de diagnóstico ou tratamento e sem dados identificáveis nos modelos de linguagem | PRD 2.3 §8 |

### 3.1 Eventos de analytics (RNF-07)

A seção 10 do PRD 2.3 lista 32 eventos (9 mantidos do v1, 17 da versão 2.0 e 6 da versão 2.2). O `V2_DELTA_REVIEW.md` (decisão D15) cita 28 eventos. A contagem correta é a da lista abaixo, copiada do PRD.

| Origem | Eventos |
|---|---|
| v1 (9) | `scan_started`, `scan_completed`, `checkin_completed`, `content_viewed`, `experiment_started`, `experiment_logged`, `experiment_finished`, `reminder_disabled`, `reassessment_completed` |
| v2.0 (17) | `consent_started`, `consent_step_viewed`, `consent_completed`, `consent_revoked`, `company_registration_started`, `company_registration_step_completed`, `company_registration_draft_restored`, `company_registration_submitted`, `sector_sum_mismatch`, `t0_started`, `t0_module_completed`, `t0_resumed`, `t0_completed`, `ess_completed`, `keyword_command_received`, `safety_protocol_triggered`, `aggregate_suppressed` |
| v2.2 (6) | `commitment_signed`, `commitment_declined`, `panel_access_blocked`, `aggregate_scope_blocked`, `individual_access_attempted`, `individual_access_sanctioned` |

Os eventos de analytics não carregam CPF, telefone, respostas nem texto livre (RS-08). Os eventos de integração consumidos pelo bot (`participant.whatsapp_optin_ready`, `participant.t0_completed`, `participant.reassessment_due`, `participant.consent_revoked`) são outra categoria e ficam no contrato da Integration API.

## 4. Requisitos de segurança e privacidade (RS)

| ID | Requisito | Verificação |
|---|---|---|
| RS-01 | Consentimento registrado antes de qualquer coleta de dado pessoal ou de saúde, com gate no backend: toda escrita sem consentimento válido responde 403 `consent_required`. O CPF só é recebido junto com os três aceites | teste negativo de API |
| RS-02 | Consentimento append-only, versionado, revogável pela web e pela palavra-chave SAIR, com reconsentimento. Etapas visualizadas registradas. Comprovante emitido e arquivado no servidor com hash do texto, versão, data e hora | unitário e integração |
| RS-03 | CPF e telefone cifrados com AEAD (AES-256-GCM) e chave fora do banco, localizáveis por HMAC com chave versionada, no schema `identity`. O CPF é exibido apenas mascarado (`***.999.999-**`). O nome do titular não é coletado | integração |
| RS-04 | Isolamento de tenant em toda consulta, com FKs compostas e RLS como defesa adicional | testes BOLA e IDOR |
| RS-05 | A empresa contratante só acessa agregados com n ≥ 10 fixo (não configurável), supressão automática e complementar, e bloqueio auditado de recortes menores (422 `aggregate_scope_blocked`) | testes de agregação |
| RS-06 | Bot autenticado como service principal (OAuth2 client credentials), com scopes mínimos (`wa.forms.links` entra e `wa.assessments.write` sai), rotação e revogação | contrato e API |
| RS-07 | `Idempotency-Key` em criações e escritas das superfícies de integração e do participante, 409 em conflito e Problem Details (RFC 9457) | testes de contrato |
| RS-08 | Logs estruturados sem PII nem dado de saúde, com correlation-id aleatório. Tokens de link nunca aparecem em log | teste de redaction |
| RS-09 | Senhas com Argon2id e MFA (TOTP) para todos os perfis do painel, inclusive o perfil empresa (CONF-18) | API |
| RS-10 | Rate limiting por serviço, usuário, IP e token de link, com 429 e `Retry-After` | API |
| RS-11 | Upload de logo: MIME real, PNG, proporção 1:1, mínimo 512×512, tamanho máximo, revalidação e recodificação no servidor e armazenamento privado | testes de segurança |
| RS-12 | Sem enumeração de telefone ou CPF: respostas indistinguíveis na resolução do bot e na confirmação de CPF da retomada | API |
| RS-13 | Auditoria append-only de acessos e alterações (quem, quando, o quê e escopo, sem conteúdo), incluindo tentativas bloqueadas (`audit.access_event`). O participante pode pedir o histórico de acessos aos seus dados (Termo de Compromisso, cláusula 6) | integração |
| RS-14 | Dados em repouso cifrados com AES-256 (volume e backups) e restore testado (OQ-INF-07, CONF-19, OQ-SEC-05) | runbook e teste |
| RS-15 | O modelo de linguagem recebe apenas o texto necessário, sem dado identificável. O texto livre de Q22 e dos experimentos não vai ao LLM. Contrato e transferência internacional seguem abertos (OQ-LGPD-08, CONF-31) | revisão de contrato e teste de payload |
| RS-16 | Profissional assistencial: acesso individual mínimo, justificado, temporário e auditado, condicionado à decisão de CONF-27. Até lá, o perfil fica desativado por feature flag | API |
| RS-17 | Elegibilidade de maiores de 18 anos. O tratamento da faixa "Menos de 18 anos" do Q02 depende da decisão jurídica (CONF-26, OQ-LGPD-20) | unitário |
| RS-18 | Termo de Compromisso como gate: sem compromisso vigente, a campanha não é ativada nem gera convites e toda rota `/api/v1/company/*` responde 403 `commitment_required`, com `panel_access_blocked`. Suspensão e rescisão são eventos append-only (ADR-0012) | API e integração |
| RS-19 | Acesso por link: token aleatório de 256 bits, só o hash guardado no banco, prazo de validade, uso restrito à finalidade (convite, T1, retomada, cadastro), troca por sessão em cookie `__Host-` HttpOnly. Na retomada, confirmação por CPF com limite de tentativas e resposta que não revela se o CPF existe (ADR-0011) | API e testes de segurança |
| RS-20 | Protocolo de autolesão: a menção a autolesão ou ideação suicida aciona acolhimento imediato com CVV 188 e SAMU 192, sem o sistema se apresentar como emergência. O encaminhamento registra orientação, motivo e estado, sem presumir atendimento realizado (OQ-SCI-09) | testes de regra e de API |
| RS-21 | Proibição de uso discriminatório (art. 6º, IX, da LGPD): nenhum dado ou indicador alimenta fins punitivos, rankings ou avaliação de desempenho individual. O painel não oferece ordenação por pessoa, e pedidos de acesso individual são registrados (`individual_access_attempted`) | revisão de produto e API |

## 5. Matriz itens do T0 v9 × dimensões

As cinco dimensões do produto são Sono, Energia, Cognição, Humor e Função, sempre separadas, sem pontuação global (PRD §1). A matriz abaixo é uma **proposta** de mapeamento. A validação cabe ao responsável científico (OQ-SCI-02), e nenhum item soma pontos entre dimensões. "X" marca a dimensão observada pelo item. "—" marca célula vazia.

| Item | Tema (PRD §6.3) | Sono | Energia | Cognição | Humor | Função | Observação |
|---|---|---|---|---|---|---|---|
| Q01 | Gênero | — | — | — | — | — | Contexto. Desabilitado até decisão (CONF-24, OQ-LGPD-20) |
| Q02 | Faixa etária | — | — | — | — | — | Contexto e elegibilidade (CONF-26, RS-17) |
| Q03 | CPF | — | — | — | — | — | Identificação. Fonte única no Termo (CONF-23) |
| Q04 | Telefone (WhatsApp) | — | — | — | — | — | Contato e opt-in (CONF-23, CONF-36) |
| Q05 | Turno de trabalho | — | — | — | — | — | Contexto ocupacional (CONF-29, OQ-SCI-07) |
| Q06 | Horário preferido | — | — | — | — | — | Preferência de envio (RF-02, CONF-30) |
| Q07 | Dormir e acordar em dias úteis | X | — | — | — | — | Regularidade e duração estimada |
| Q08 | Dormir e acordar no fim de semana | X | — | — | — | — | Regularidade |
| Q09 | Tempo para adormecer | X | — | — | — | — | Latência |
| Q10 | Despertares noturnos | X | — | — | — | — | Continuidade |
| Q11 | Horário da última cafeína | X | — | — | — | — | Hábito. Opções sobrepostas (CONF-33) |
| Q12 | Doses de cafeína | X | — | — | — | — | Hábito |
| Q13 | Telas antes de dormir | X | — | — | — | — | Hábito |
| Q14 | Qualidade do sono | X | — | — | — | — | Qualidade percebida |
| Q15 | Sensação ao acordar | X | X | — | — | — | Recuperação |
| Q16 | Manhãs descansadas na semana | X | X | — | — | — | Recuperação |
| Q17 | Humor predominante | — | — | — | X | — | Humor |
| Q18 | Clareza mental e concentração no trabalho | — | — | X | — | X | Cognição e funcionamento no trabalho |
| Q19 | Despertar precoce | X | — | — | — | — | Continuidade |
| Q20 | Luminosidade do quarto | X | — | — | — | — | Ambiente de dormir |
| Q21 | Ruído do quarto | X | — | — | — | — | Ambiente de dormir |
| Q22 | Condições da rotina | — | — | — | — | — | Contexto pessoal (CONF-31) |
| Q23 | Dificuldade de desconectar do trabalho | X | — | — | X | — | Preocupações antes de dormir |
| Q24 | Ronco intenso | X | — | — | — | — | Sinal de alerta (RF-14, OQ-SCI-09) |
| Q25 | Pausas respiratórias ou sufocamento | X | — | — | — | — | Sinal de alerta (RF-14, OQ-SCI-09) |
| ESS-01 a ESS-08 | Escala de Epworth | — | X | — | — | — | Sonolência diurna, 0 a 24 (OQ-SCI-01). ESS-04 e ESS-08 são gatilhos candidatos (OQ-SCI-09) |

Cobertura observada (para decisão científica, sem conclusão aqui): Sono tem cobertura ampla. Energia aparece só de forma indireta (recuperação e sonolência). Cognição, Humor e Função dependem de um item cada (Q17 e Q18), e o acompanhamento detalhado dessas dimensões fica nos check-ins (RF-05 a RF-07). Fadiga e funcionamento percebido não têm item próprio no T0 (OQ-SCI-02).
