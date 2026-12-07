# Auditoria do SQL (MySQL 8) e do DER

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Fontes | `Doc/Rascunho/codigo-gerado (mysql8).sql` (849 linhas, SHA-256 `060b5189…`), `Doc/Rascunho/DER.pdf` (1 p.) |
| Método | Leitura integral do DDL, triggers, procedures e seeds; extração textual + renderização do DER e comparação tabela a tabela |

## 1. Inventário

**25 tabelas** (o prompt estimava ~24; confirmado 25 no SQL e 25 entidades no DER):

| # | Tabela | Linhas SQL | Domínio proposto |
|---|---|---|---|
| 1 | `empresa` | 14–41 | Organizations |
| 2 | `logo_empresa` | 43–61 | Organizations |
| 3 | `setor_empresa` | 63–75 | Organizations |
| 4 | `contato_empresa` | 77–94 | Organizations |
| 5 | `aceite_lgpd` | 96–110 | Organizations / Privacy |
| 6 | `config_piloto` | 112–126 | Campaigns |
| 7 | `config_piloto_canal` | 128–134 | Campaigns |
| 8 | `ciclo_piloto` | 139–156 | Campaigns |
| 9 | `colaborador` | 161–178 | Participants |
| 10 | `colaborador_horario_pref` | 180–186 | Participants |
| 11 | `identificacao_pii` | 188–200 | Participants (identidade) |
| 12 | `consentimento` | 202–218 | Privacy & Consent |
| 13 | `colaborador_ciclo` | 220–243 | Campaigns (matrícula) |
| 14 | `pergunta` | 248–277 | Assessments (catálogo) |
| 15 | `opcao_resposta` | 279–292 | Assessments (catálogo) |
| 16 | `avaliacao` | 297–325 | Assessments |
| 17 | `resposta` | 327–351 | Assessments |
| 18 | `resposta_opcao` | 353–363 | Assessments |
| 19 | `item_checkin` | 368–389 | Check-ins (catálogo) |
| 20 | `opcao_checkin` | 391–402 | Check-ins (catálogo) |
| 21 | `checkin` | 404–431 | Check-ins |
| 22 | `resposta_checkin` | 433–457 | Check-ins |
| 23 | `alerta_seguranca` | 462–487 | Safety & Referrals |
| 24 | `microconteudo` | 489–499 | Content |
| 25 | `indicador_agregado` | 504–523 | Insights |

Objetos procedurais: 7 triggers (`tg_pergunta_bi/bu`, `tg_setor_empresa_bi/bu`, `tg_empresa_bu`, `tg_resposta_ai/au/ad` — total 8 contando os três de resposta), 2 procedures (`sp_recalcula_epworth`, `sp_seed_pergunta` — esta é removida após a carga, l. 835). Nenhum `EVENT`. Seed: 38 perguntas do instrumento `T0` em 5 etapas (Q01–Q28, Q05_DIAG, Q25_OUTROS, ESS-01..08).

## 2. Comparação DER × SQL

| Aspecto | Resultado |
|---|---|
| Entidades | 25 × 25 — correspondência completa |
| Colunas | Idênticas, **exceto** `pergunta.secao` (SQL l. 253) ausente no DER → DER desatualizado |
| Títulos das entidades no DER | ilegíveis (glifos corrompidos na exportação; ex.: "cilo_pt", "respota_chkin"); identificação feita pelas colunas |
| Relacionamentos | DER exportado do MySQL Workbench reflete as FKs do SQL; FKs compostas de tenant (`(id_x, id_empresa)`) não são distinguíveis visualmente |
| Recomendação | Regenerar o DER a partir do schema PostgreSQL revisado (fonte: migrations), com títulos legíveis e notação das FKs compostas |

## 3. Pontos positivos (manter)

- UUID como PK; convenção `id_<tabela>`; `DATETIME(3)` em UTC (l. 5, 9).
- Padrão de **FK composta de tenant** em `colaborador_ciclo`, `avaliacao`, `checkin` (ex.: l. 232–237) com `UNIQUE (id, id_empresa)` nas tabelas-pai.
- Separação inicial de identificadores em `identificacao_pii` (cifrados).
- `CHECK` de "valor único" em `resposta`/`resposta_checkin`; tabela associativa `resposta_opcao` com FK composta garantindo que a opção pertence à pergunta (l. 359–362).
- Catálogo com vigência e `codigo_vigente` gerado + unique para impedir duas versões vigentes (l. 266–270).
- `data_referencia` em `checkin` (preserva a noite avaliada — requisito do PRD).
- Regra de supressão mínima em `indicador_agregado` (embora insuficiente, ver SQL-A08).

## 4. Achados

Severidade: **Crítico** (bloqueia uso com dados reais / risco LGPD grave), **Alto**, **Médio**, **Baixo**.

| ID | Sev. | Achado | Evidência | Impacto | Recomendação |
|---|---|---|---|---|---|
| SQL-C01 | Crítico | CPF (Q03) e telefone (Q04) são **perguntas do instrumento T0**; respostas iriam para `resposta.valor_texto` **em claro**, junto de dados de saúde | l. 703–709, 334 | Anula a separação identidade × respostas; vazamento de identificadores com dados de saúde | Retirar identificadores do catálogo. Coleta de identidade em fluxo próprio (Participants/Identity) com cifragem e HMAC |
| SQL-C02 | Crítico | `colaborador.cpf_hash CHAR(64)` sugere SHA-256 simples de CPF — reversível por dicionário (~10⁹ CPFs válidos) | l. 164, 176 | Pseudonimização ineficaz; CPF recuperável por quem acessar o banco | HMAC-SHA-256 com chave secreta fora do banco (KMS/secret), com versão de chave; avaliar se CPF é necessário (OQ-LGPD-03) |
| SQL-C03 | Crítico | Consentimento (Q07, Q08) modelado como **resposta de questionário**, na mesma etapa que CPF e diagnóstico (Q05/Q05_DIAG) | l. 711–730 | Coleta de dado de saúde antes/junto do consentimento; prova de consentimento frágil e misturada às respostas | Consentimento como agregado próprio, registrado **antes** de qualquer pergunta de saúde (gate no backend) |
| SQL-C04 | Crítico | Itens da Epworth gravados como `NUMERO` sem opções 0–3 nem faixa; texto resumido, não o texto validado/licenciado; `sp_recalcula_epworth` soma respostas parciais | l. 826–833, 612–622 | Escore incorreto (soma parcial ou valor fora de 0–3); risco de licença e validade científica | Itens com opções fechadas 0–3; escore só calculado com 8 itens válidos; texto e licença aprovados pelo responsável científico (OQ-SCI-01); cálculo em caso de uso testado, não trigger |
| SQL-A01 | Alto | `cpf_hash` e `telefone_e164` com **unicidade global** (entre empresas) | l. 171–172 | Correlação entre tenants; mensagem de erro revela que o CPF/telefone já existe em outra empresa (enumeração); impede pessoa em duas empresas | Unicidade por tenant (`id_empresa`, hmac) e decisão explícita sobre participação multi-empresa (OQ-PROD-04) |
| SQL-A02 | Alto | `colaborador.telefone_e164` **em claro**, duplicando `identificacao_pii.telefone_cifrado` | l. 165, 192 | Identificador direto na tabela operacional | Remover; usar `telefone_hmac` para resolução e cifrado no cofre de identidade |
| SQL-A03 | Alto | `alerta_seguranca` sem `id_empresa` e com FKs simples para colaborador e ciclo | l. 462–487 | Alerta pode ligar colaborador de uma empresa a ciclo de outra | FK composta `(id_colaborador, id_empresa)` e `(id_ciclo, id_empresa)`; acesso restrito (Safety) |
| SQL-A04 | Alto | `indicador_agregado`: FKs independentes para empresa e ciclo | l. 517–520 | Indicador pode apontar empresa ≠ dona do ciclo | FK composta `(id_ciclo_piloto, id_empresa)` |
| SQL-A05 | Alto | `colaborador_ciclo.id_setor_empresa` com FK simples | l. 238–240 | Matrícula com setor de outro tenant | FK composta com `id_empresa` (setor precisa de `UNIQUE (id_setor, id_empresa)`) |
| SQL-A06 | Alto | `consentimento`: unique `(colaborador, termo, versão)` + `revogado_em` atualizável | l. 211–217 | Não suporta reconsentimento após revogação nem histórico imutável; evidência sobrescrita | Registro **append-only** de manifestações (concessão/revogação = eventos), estado atual derivado |
| SQL-A07 | Alto | `ON DELETE CASCADE` generalizado (consentimento, respostas, alertas, aceites) | l. 56, 215, 316, 342, 477… | Exclusão de empresa/colaborador destrói evidências de consentimento e trilhas; colide com retenção legal | Sem cascade em dados de evidência; exclusão/anonimização por caso de uso com política aprovada (RETENTION_AND_DELETION) |
| SQL-A08 | Alto | k-anonimato reduzido a `CHECK (n_respondentes >= 5)` | l. 521–522 | Não protege contra ataques por diferença, interseção de filtros/períodos, supressão complementar | Limiar configurável e validado; supressão primária + complementar; política de consulta no serviço de agregação (TDD-003 §agregados) |
| SQL-A09 | Alto | Faltam entidades exigidas pelo PRD: experimento (E5), preferências completas (janela de sono, desaceleração, pausa, lembretes, opt-outs — US1.2), interação IA (US8.2), estado de encaminhamento (US8.1), eventos de analytics, auditoria, usuários/papéis administrativos, credenciais de serviço, idempotência, outbox | PRD §4–6 | Requisitos essenciais sem suporte de dados | Novas tabelas no design PostgreSQL (TDD-001) |
| SQL-A10 | Alto | `microconteudo` sem nível de evidência, responsável científico, status de aprovação | l. 489–499; PRD US4.1 | Não atende critério 2 da US4.1 | Adicionar `nivel_evidencia` (EVIDENCIA/HIPOTESE/AINDA_NAO_SABEMOS), `id_responsavel_cientifico`, `status`, `aprovado_em` |
| SQL-A11 | Alto | Coleta de campos sensíveis não necessários ao MVP: diagnóstico (Q05_DIAG, 14 opções), uso de medicações (Q25), gênero (Q01) | l. 695, 711–717, 807 | Violação potencial de minimização (LGPD art. 6º III); contraria posicionamento "não diagnóstico" | Decisão científica/jurídica (OQ-SCI-03); por padrão excluir do MVP |
| SQL-A12 | Alto | Faixa etária inclui "Menos de 18 anos" | l. 701 | Tratamento de dados de adolescente (LGPD art. 14) sem salvaguardas | Elegibilidade ≥ 18 anos ou fluxo específico aprovado pelo jurídico (OQ-LGPD-05) |
| SQL-M01 | Médio | `resposta` não distingue "não perguntado", "pulado", "não aplicável", "prefiro não responder" e "negativo"; CHECK permite linha sem valor | l. 346–350 | Viola RNF de dados do PRD | Coluna `estado_resposta` (ANSWERED, SKIPPED, NOT_APPLICABLE, DECLINED) + CHECK de coerência com valor |
| SQL-M02 | Médio | `resposta` não valida que a pergunta pertence ao instrumento/versão da avaliação; T1 não tem instrumento definido | l. 302, 343 | Respostas de T1 gravadas contra catálogo T0 | `avaliacao.id_versao_instrumento`; FK composta resposta → item da versão |
| SQL-M03 | Médio | `condicional_de` referencia código textual, sem FK; `obrigatoria=1` forçado para todas (inclusive condicionais) | l. 261, 669 | Regras condicionais inconsistentes | Regras de exibição em tabela própria; obrigatoriedade explícita |
| SQL-M04 | Médio | Seed usa `CURRENT_DATE` para vigência | l. 669 | Seeds não determinísticos/idempotentes | Datas fixas e chave natural (instrumento, versão, código) |
| SQL-M05 | Médio | `item_checkin` sem versionamento/vigência | l. 368–389 | Alteração de texto muda semântica de respostas históricas | Versionar catálogo de check-in como o de perguntas |
| SQL-M06 | Médio | `resposta_checkin` não tem `valor_booleano`, embora `tipo` permita BOOLEANO | l. 372, 437–441 | Tipo sem coluna correspondente | Tipagem uniforme com `resposta` |
| SQL-M07 | Médio | CHECK de HORA2 aceita `valor_hora2` sem `valor_hora` | l. 350 | Par de horas incompleto | `(valor_hora IS NULL) = (valor_hora2 IS NULL)` quando tipo HORA2 |
| SQL-M08 | Médio | Triggers de soma de setores sem bloqueio — condição de corrida | l. 565–609 | Soma pode exceder total sob concorrência | Validar no caso de uso com `SELECT … FOR UPDATE` na empresa |
| SQL-M09 | Médio | Duração padrão 90 dias (empresa/ciclo) vs ciclo de 30 dias do PRD | l. 27, 145; PRD §3 | Divergência de produto | CONF-03 |
| SQL-M10 | Médio | Sem fuso horário de participante/campanha; `TIME` local sem referência | l. 332–333 | Lembretes e `data_referencia` errados para trabalhadores noturnos/outros fusos | `timezone` IANA na campanha e preferência do participante |
| SQL-M11 | Médio | `modulos_concluidos BETWEEN 0 AND 5`, mas `etapa` até 10 e PRD fala em 15+6 dimensões | l. 273, 322 | Limite arbitrário | Progresso por módulo em tabela própria (retomada exata, US2.1) |
| SQL-M12 | Médio | `aceite_lgpd` guarda IP e user-agent sem prazo; inclui `TERMO_PARTICIPACAO`/`CONTATO_WHATSAPP` em nível de empresa | l. 99–104 | Confusão entre aceite contratual da empresa e consentimento do colaborador; retenção indefinida | Renomear para aceite contratual; IP/UA só com justificativa e prazo (OQ-LGPD-06) |
| SQL-M13 | Médio | `checkin` sem vínculo com matrícula (`colaborador_ciclo`) | l. 404–431 | Check-in de participante não matriculado/desligado | FK para matrícula ou validação no caso de uso |
| SQL-M14 | Médio | Preferência de horário duplicada: resposta Q09 + `colaborador_horario_pref` | l. 180–186, 732–735 | Duas fontes de verdade | Preferências só em Participants |
| SQL-B01 | Baixo | `DEFAULT (UUID())` gera UUID v1 (tempo + MAC) | l. 15… | Vazamento de MAC/tempo; previsibilidade | `uuid` nativo PG com UUIDv7/v4 gerado na aplicação |
| SQL-B02 | Baixo | Collation `utf8mb4_0900_ai_ci` (insensível a acento) em uniques de nome | l. 41… | Comportamento de unicidade muda no PG | Definir collation/normalização explícita (ICU `und-u-ks-level2` ou `lower()` + unaccent) |
| SQL-B03 | Baixo | Regex de e-mail/site em CHECK | l. 40, 91 | Regras de formato no banco são frágeis | Validar na aplicação; CHECK apenas de sanidade |
| SQL-B04 | Baixo | `logo_empresa` exige PNG quadrado ≥512 px no banco | l. 57–59 | Regra de produto rígida no schema | Validação de upload no serviço; banco guarda metadados |
| SQL-B05 | Baixo | Bloco de verificação (§11) com `SELECT` no script DDL | l. 840–849 | Mistura DDL e verificação | Script de verificação pós-migration separado |

## 5. Mapeamento de MySQL → PostgreSQL

Detalhado em `docs/database/MYSQL_TO_POSTGRESQL_MAPPING.md`.

## 6. Conclusão

O modelo é um bom ponto de partida estrutural (UUIDs, FKs compostas de tenant, catálogo versionado), mas **não deve ser migrado mecanicamente**. Os quatro achados críticos (identificadores e consentimento dentro do questionário, hash simples de CPF e Epworth sem validação/licença) bloqueiam qualquer uso com dados reais até o redesenho descrito em TDD-001 e TDD-003.
