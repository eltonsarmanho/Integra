# Conflitos entre Fontes

Versão 0.2.0 · IN_REVIEW · 2026-12-11 (revisão V2, ver `docs/audit/V2_DELTA_REVIEW.md`). Precedência: PRD > Escopo > DER/SQL > protótipos HTML. Nenhum conflito científico, jurídico ou de produto foi resolvido silenciosamente: a coluna "Recomendação" é proposta, não decisão.

| ID | Tema | Fonte A | Fonte B | Risco | Recomendação | Decisor | Status |
|---|---|---|---|---|---|---|---|
| CONF-01 | Canal do diagnóstico inicial | PRD/Escopo: Scan via WhatsApp em blocos (Dias 1–3) | Protótipo `2_diagnostico_inicial.html` e SQL: formulário web único em 5 etapas; comentário CP11 do Escopo sugere "versão web" | Duas UX diferentes para o mesmo instrumento | Backend único de Assessments com o mesmo catálogo versionado servido para **ambos** os canais (WhatsApp e web protegida); canal web opcional | Produto | RESOLVED (PRD 2.3 §3: T0 na web) |
| CONF-02 | Momento do consentimento | PRD US1.1: sem consentimento nenhum dado pessoal é coletado | SQL/protótipo: consentimento (Q07/Q08) na mesma etapa que CPF, telefone e diagnóstico (Q03–Q05) | Coleta de dado sensível antes da manifestação | Gate obrigatório: consentimento registrado antes de qualquer pergunta; identificação mínima só para entrega do convite | Jurídico/DPO | RESOLVED (PRD 2.3: Termo separado antes de qualquer coleta) |
| CONF-03 | Duração do ciclo | PRD §3: 30 dias | SQL: `duracao_dias DEFAULT 90` (empresa e ciclo) | Agenda e T1 calculados errados | Duração configurável por ciclo, default 30 | Produto | SUPERSEDED por CONF-25 |
| CONF-04 | Necessidade de CPF | PRD/Escopo: não citam CPF; modelo pede "identificador interno" separado | SQL e protótipo coletam CPF | Coleta excessiva (minimização) | Não coletar CPF no MVP; elegibilidade via convite/telefone + código; se necessário, HMAC | Jurídico + Produto | RESOLVED (PRD 2.1: CPF identifica o aceite, cifrado e mascarado) |
| CONF-05 | Diagnóstico/medicação/gênero | PRD não-objetivos: não diagnosticar; dados mínimos | SQL Q05_DIAG (14 diagnósticos), Q25 "Faço uso de Medicações", Q01 gênero | Dado sensível sem finalidade definida | Excluir do MVP salvo justificativa científica documentada | Científico + Jurídico | OPEN |
| CONF-06 | Epworth: texto e itens | Escopo §5: usar a versão brasileira validada integralmente, com licença | SQL: textos resumidos ("Resumo dos contextos, não reprodução" no Escopo), tipo `NUMERO` sem opções | Validade e licença | Bloquear uso até versão/licença aprovadas (OQ-SCI-01) | Científico + Jurídico | OPEN |
| CONF-07 | Número de dimensões do Scan | PRD US2.1: 15 + 6 dimensões | SQL: 38 perguntas em 5 etapas, não cobre fome/apetite, atividade física, produtividade, regularidade, deslocamento/horário de entrada, álcool/alimentação noturna | Requisito de aceite não atendido | Matriz dimensão × pergunta para aprovação científica (requirements-catalog §Scan) | Científico | RESOLVED (PRD 2.3: escopo reduzido aos itens do T0 v9) |
| CONF-08 | Escalas do check-in matinal | PRD US3.1: qualidade Boa/Razoável/Ruim; recuperação Descansado/Um pouco/Muito cansado | SQL não tem seed de `item_checkin` | Sem catálogo de check-in | Criar catálogo versionado conforme PRD/Escopo §6.2 | Científico | OPEN |
| CONF-09 | Perfis/papéis | PRD US7.2: 5 perfis | Prompt: + Serviço WhatsApp e Operação/infra | Matriz incompleta | Adotar 7 papéis (5 humanos do PRD + 2 técnicos) | Arquitetura (proposto) | PROPOSED (atualizado: 4 perfis do PRD 2.3 mais SVC_WA e OPS, ASSIST pendente em CONF-27) |
| CONF-10 | Horário de preferência | SQL: enum MANHA/TARDE/NOITE/INDIFERENTE | PRD US1.2: janela de sono, horário de desaceleração, horários por lembrete, trabalhadores noturnos | Granularidade insuficiente | Preferências com horários locais + timezone | Produto | OPEN |
| CONF-11 | Faixa etária < 18 | SQL Q02 permite | PRD silente; LGPD art. 14 | Dados de adolescentes | Elegibilidade ≥ 18 salvo decisão jurídica | Jurídico | SUPERSEDED por CONF-26 |
| CONF-12 | Limiar de agregação | SQL: n ≥ 5 fixo | PRD US7.1: mínimo configurável + proteção por filtros | Reidentificação | Limiar configurável (default proposto 10) + supressão complementar | Governança/Privacidade | RESOLVED (PRD 2.3 US7.1: n ≥ 10 fixo) |
| CONF-14 | Codificação das perguntas | SQL: Q01=Gênero, Q03=CPF, Q05=diagnóstico, ESS-01..08 | HTML: Q01=CPF, Q02=telefone, Q03=diagnóstico, `ess1..ess8`; valor gravado = rótulo exibido | Respostas sem chave estável; seed e protótipo incompatíveis | Código estável por item (`<instrumento>.<versão>.<código>`) e opções com `code` estável, independentes do rótulo | Científico + Arquitetura | OPEN |
| CONF-15 | Alerta de segurança | Diagnóstico HTML promete recomendar avaliação profissional | Nenhuma regra de alerta implementada (Q25/Q26/Epworth) | Promessa sem comportamento | Regras de Safety aprovadas (OQ-SCI-04) antes de qualquer texto prometer orientação | Científico | OPEN |
| CONF-13 | Aceites em nível de empresa | SQL `aceite_lgpd` contém `TERMO_PARTICIPACAO`, `CONTATO_WHATSAPP` | PRD: consentimento é do colaborador | Interpretação de que a empresa consente pelo colaborador | Separar aceite contratual (empresa) de consentimento (titular) | Jurídico | RESOLVED (PRD 2.2: aceites da empresa e Termo de Compromisso separados do consentimento) |

Achados específicos dos protótipos estão em `docs/audit/PROTOTYPES_REVIEW.md` e são referenciados aqui quando geram conflito.

## Conflitos identificados na revisão LGPD/segurança (TDD-003)

| ID | Tema | Fonte A | Fonte B | Recomendação | Decisor | Status |
|---|---|---|---|---|---|---|
| CONF-16 | Controlador | Protótipo 1 (PROT-C-05): empresa controladora, desenvolvedora operadora | OQ-LGPD-01: INTEGRA controlador | Definir papéis antes de redigir avisos | Jurídico/DPO | RESOLVED (PRD 2.2: empresa controladora, Morpheus operadora) |
| CONF-17 | IP/user-agent em aceites | SQL `aceite_lgpd`, protótipo 1 | OQ-LGPD-06/Prompt: não guardar por padrão | Não guardar salvo justificativa e prazo | Jurídico | OPEN |
| CONF-18 | Escopo de MFA | RS-09: perfis internos | TDD-003/OQ-SEC-01: todos os perfis do painel, inclusive Empresa | Adotar MFA para todos (proposta) | Gestão | RESOLVED (PRD 2.3: RBAC e MFA) |
| CONF-19 | Cifrar respostas em repouso | PROTOTYPES_REVIEW §4.1 sugere | ADR-0006 cifra só identificadores; disco da VM não confirmado | Pseudonimização + cifragem de volume/backup; reavaliar após OQ-SEC-05 | TI + DPO | OPEN (PRD 2.3 exige AES-256 em repouso, ver OQ-INF-07) |
| CONF-20 | Indicadores de palestra/quiz (Edu) | PRD US7.1 lista | SQL/catálogo não modelam | Incluir no backlog de Content (F7) ou adiar | Produto | OPEN |
| CONF-21 | Host compartilhado | TDD-000: aceitável no piloto | RIPD (R-04): risco residual Crítico | Dados reais só após hardening VM-01/02 e aceite do controlador (OQ-LGPD-15) | DPO + Gestão | OPEN |

## Conflitos da revisão V2 (2026-12-11)

| ID | Tema | Fonte A | Fonte B | Recomendação | Decisor | Status |
|---|---|---|---|---|---|---|
| CONF-22 | Versão e aceites do Termo | PRD 2.3 §6.1: Termo v1.0 e três aceites. §7 cita v1.3 | Protótipo: v1.4 e quatro aceites (o quarto é ciência da vedação de acesso individual e do n ≥ 10) | Publicar o texto aprovado como versão única no catálogo de avisos. Manter os três aceites obrigatórios do PRD e tratar o quarto como confirmação de ciência, se o jurídico aprovar | Produto + Jurídico | OPEN |
| CONF-23 | Fonte única de CPF, telefone e contexto | Termo, etapa 3: declara CPF, telefone, faixa etária, setor e turno | Termo coleta só CPF. T0 (Q03, Q04) pede CPF e telefone de novo | CPF só no Termo. Telefone, faixa etária, turno e horário preferido no módulo 0 do T0, que exibe o CPF mascarado sem pedi-lo de novo. Setor vem do convite (CONF-28) | Produto | PROPOSED |
| CONF-24 | Gênero | T0 Q01 coleta gênero | Termo não declara gênero entre os dados coletados (PRD §11 pendente) | Incluir no Termo ou retirar do T0. Até a decisão, o item fica desabilitado no catálogo | Produto + Jurídico | OPEN |
| CONF-25 | Duração do piloto | Cadastro: 30, 60, 90 dias ou Outro, padrão 90 | Termo: 30 dias extensíveis até 12 semanas | Duração por campanha limitada a 84 dias (12 semanas) até a decisão. Padrão proposto: 30 dias | Produto | OPEN |
| CONF-26 | Faixa "Menos de 18 anos" | T0 Q02 oferece a faixa | Sem consentimento de responsável (LGPD art. 14) | Tornar inelegível: a escolha encerra o formulário com mensagem de agradecimento e não grava respostas | Jurídico | OPEN |
| CONF-27 | Perfil assistencial | PRD v1: 5 perfis, com profissional assistencial | Termo e PRD 2.3: 4 perfis, assistencial pendente | Manter o desenho do acesso assistencial desativado por feature flag. Encaminhamentos apenas orientam o participante | Produto + Jurídico | OPEN |
| CONF-28 | Vínculo participante–setor | PRD 2.3: setor é a única dimensão de recorte | Nenhum instrumento coleta o setor do participante | Convites individuais gerados por setor (o setor vem do convite) ou pergunta de setor no módulo 0 do T0 | Produto | OPEN |
| CONF-29 | Turnos (Q05) | PRD exige suporte a trabalhadores noturnos | Q05 só tem Manhã, Tarde e Noite, e se sobrepõe a Q22 "Trabalho em turno noturno" | Incluir madrugada, 12x36 e turno variável, e revisar a sobreposição | Científico | OPEN |
| CONF-30 | Exclusividade em Q06 | PRD US1.2: "Indiferente" é exclusivo | Protótipo permite combinar | Seguir o PRD: validação no backend | Produto (PRD) | RESOLVED |
| CONF-31 | Medicações e texto livre em Q22 | PRD 2.3 mantém "Faço uso de medicações" e "Outros (informar)" | Minimização (proposta anterior em CONF-05) | Manter conforme o PRD. Registrar no RIPD. O texto livre de "Outros" tem limite de tamanho, não vai ao LLM e não entra em agregados | Científico + DPO | PROPOSED |
| CONF-32 | Escopo extra no SQL V2 | SQL V2: `video_mia`, `silencio`, `feedback_qualitativo`, `feedback_snapshot` ("especificação v1.1") | PRD 2.3 não prevê essas entidades | Fora do MVP até confirmação | Produto | OPEN |
| CONF-33 | Opções de Q11 | Q11: "Após 18h" e "Após 20h" | Opções sobrepostas | Trocar por "Entre 18h e 20h" e "Após 20h" | Científico | OPEN |
| CONF-34 | Prazo dos rascunhos | T0: 3 dias | Cadastro da empresa: sem prazo | Cadastro: 30 dias (proposta) | Produto | OPEN |
| CONF-35 | Perfil "responsável científico/admin INTEGRA" | PRD 2.3: um único perfil | Separação de funções (autor ≠ aprovador de conteúdo) | Mostrar os 4 perfis do PRD, com permissões internas distintas para aprovação científica e operação | Produto | PROPOSED |
| CONF-36 | Momento do opt-in de WhatsApp | Termo: aceite de contato por WhatsApp | Telefone só é coletado no T0 | O template de opt-in é enviado depois do T0, quando há telefone e aceite | Produto | PROPOSED |
