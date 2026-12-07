# Conflitos entre Fontes

Versão 0.1.0 · IN_REVIEW · 2026-12-07. Precedência: PRD > Escopo > DER/SQL > protótipos HTML. Nenhum conflito científico, jurídico ou de produto foi resolvido silenciosamente: a coluna "Recomendação" é proposta, não decisão.

| ID | Tema | Fonte A | Fonte B | Risco | Recomendação | Decisor | Status |
|---|---|---|---|---|---|---|---|
| CONF-01 | Canal do diagnóstico inicial | PRD/Escopo: Scan via WhatsApp em blocos (Dias 1–3) | Protótipo `2_diagnostico_inicial.html` e SQL: formulário web único em 5 etapas; comentário CP11 do Escopo sugere "versão web" | Duas UX diferentes para o mesmo instrumento | Backend único de Assessments com o mesmo catálogo versionado servido para **ambos** os canais (WhatsApp e web protegida); canal web opcional | Produto | OPEN |
| CONF-02 | Momento do consentimento | PRD US1.1: sem consentimento nenhum dado pessoal é coletado | SQL/protótipo: consentimento (Q07/Q08) na mesma etapa que CPF, telefone e diagnóstico (Q03–Q05) | Coleta de dado sensível antes da manifestação | Gate obrigatório: consentimento registrado antes de qualquer pergunta; identificação mínima só para entrega do convite | Jurídico/DPO | OPEN |
| CONF-03 | Duração do ciclo | PRD §3: 30 dias | SQL: `duracao_dias DEFAULT 90` (empresa e ciclo) | Agenda e T1 calculados errados | Duração configurável por ciclo, default 30 | Produto | OPEN |
| CONF-04 | Necessidade de CPF | PRD/Escopo: não citam CPF; modelo pede "identificador interno" separado | SQL e protótipo coletam CPF | Coleta excessiva (minimização) | Não coletar CPF no MVP; elegibilidade via convite/telefone + código; se necessário, HMAC | Jurídico + Produto | OPEN |
| CONF-05 | Diagnóstico/medicação/gênero | PRD não-objetivos: não diagnosticar; dados mínimos | SQL Q05_DIAG (14 diagnósticos), Q25 "Faço uso de Medicações", Q01 gênero | Dado sensível sem finalidade definida | Excluir do MVP salvo justificativa científica documentada | Científico + Jurídico | OPEN |
| CONF-06 | Epworth: texto e itens | Escopo §5: usar a versão brasileira validada integralmente, com licença | SQL: textos resumidos ("Resumo dos contextos, não reprodução" no Escopo), tipo `NUMERO` sem opções | Validade e licença | Bloquear uso até versão/licença aprovadas (OQ-SCI-01) | Científico + Jurídico | OPEN |
| CONF-07 | Número de dimensões do Scan | PRD US2.1: 15 + 6 dimensões | SQL: 38 perguntas em 5 etapas, não cobre fome/apetite, atividade física, produtividade, regularidade, deslocamento/horário de entrada, álcool/alimentação noturna | Requisito de aceite não atendido | Matriz dimensão × pergunta para aprovação científica (requirements-catalog §Scan) | Científico | OPEN |
| CONF-08 | Escalas do check-in matinal | PRD US3.1: qualidade Boa/Razoável/Ruim; recuperação Descansado/Um pouco/Muito cansado | SQL não tem seed de `item_checkin` | Sem catálogo de check-in | Criar catálogo versionado conforme PRD/Escopo §6.2 | Científico | OPEN |
| CONF-09 | Perfis/papéis | PRD US7.2: 5 perfis | Prompt: + Serviço WhatsApp e Operação/infra | Matriz incompleta | Adotar 7 papéis (5 humanos do PRD + 2 técnicos) | Arquitetura (proposto) | PROPOSED |
| CONF-10 | Horário de preferência | SQL: enum MANHA/TARDE/NOITE/INDIFERENTE | PRD US1.2: janela de sono, horário de desaceleração, horários por lembrete, trabalhadores noturnos | Granularidade insuficiente | Preferências com horários locais + timezone | Produto | OPEN |
| CONF-11 | Faixa etária < 18 | SQL Q02 permite | PRD silente; LGPD art. 14 | Dados de adolescentes | Elegibilidade ≥ 18 salvo decisão jurídica | Jurídico | OPEN |
| CONF-12 | Limiar de agregação | SQL: n ≥ 5 fixo | PRD US7.1: mínimo configurável + proteção por filtros | Reidentificação | Limiar configurável (default proposto 10) + supressão complementar | Governança/Privacidade | OPEN |
| CONF-14 | Codificação das perguntas | SQL: Q01=Gênero, Q03=CPF, Q05=diagnóstico, ESS-01..08 | HTML: Q01=CPF, Q02=telefone, Q03=diagnóstico, `ess1..ess8`; valor gravado = rótulo exibido | Respostas sem chave estável; seed e protótipo incompatíveis | Código estável por item (`<instrumento>.<versão>.<código>`) e opções com `code` estável, independentes do rótulo | Científico + Arquitetura | OPEN |
| CONF-15 | Alerta de segurança | Diagnóstico HTML promete recomendar avaliação profissional | Nenhuma regra de alerta implementada (Q25/Q26/Epworth) | Promessa sem comportamento | Regras de Safety aprovadas (OQ-SCI-04) antes de qualquer texto prometer orientação | Científico | OPEN |
| CONF-13 | Aceites em nível de empresa | SQL `aceite_lgpd` contém `TERMO_PARTICIPACAO`, `CONTATO_WHATSAPP` | PRD: consentimento é do colaborador | Interpretação de que a empresa consente pelo colaborador | Separar aceite contratual (empresa) de consentimento (titular) | Jurídico | OPEN |

Achados específicos dos protótipos estão em `docs/audit/PROTOTYPES_REVIEW.md` e são referenciados aqui quando geram conflito.

## Conflitos identificados na revisão LGPD/segurança (TDD-003)

| ID | Tema | Fonte A | Fonte B | Recomendação | Decisor | Status |
|---|---|---|---|---|---|---|
| CONF-16 | Controlador | Protótipo 1 (PROT-C-05): empresa controladora, desenvolvedora operadora | OQ-LGPD-01: INTEGRA controlador | Definir papéis antes de redigir avisos | Jurídico/DPO | OPEN |
| CONF-17 | IP/user-agent em aceites | SQL `aceite_lgpd`, protótipo 1 | OQ-LGPD-06/Prompt: não guardar por padrão | Não guardar salvo justificativa e prazo | Jurídico | OPEN |
| CONF-18 | Escopo de MFA | RS-09: perfis internos | TDD-003/OQ-SEC-01: todos os perfis do painel, inclusive Empresa | Adotar MFA para todos (proposta) | Gestão | PROPOSED |
| CONF-19 | Cifrar respostas em repouso | PROTOTYPES_REVIEW §4.1 sugere | ADR-0006 cifra só identificadores; disco da VM não confirmado | Pseudonimização + cifragem de volume/backup; reavaliar após OQ-SEC-05 | TI + DPO | OPEN |
| CONF-20 | Indicadores de palestra/quiz (Edu) | PRD US7.1 lista | SQL/catálogo não modelam | Incluir no backlog de Content (F7) ou adiar | Produto | OPEN |
| CONF-21 | Host compartilhado | TDD-000: aceitável no piloto | RIPD (R-04): risco residual Crítico | Dados reais só após hardening VM-01/02 e aceite do controlador (OQ-LGPD-15) | DPO + Gestão | OPEN |
