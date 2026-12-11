# Registro das Operações de Tratamento (ROPA) do INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW (minuta técnica) · Data: 2026-12-11 |
| Controladora | **Empresa contratante**, na qualidade de empregadora e responsável pelas decisões sobre o tratamento no âmbito do PGR (NR-1). Decisão do PRD 2.3 (§6.1, etapa 2, D2), que encerra OQ-LGPD-01 e CONF-16. Validação jurídica recomendada |
| Operadora | MORPHEUS IA SERVICOS E PRODUTOS DE TECNOLOGIA LTDA, CNPJ 69.441.290/0001-05, que trata os dados conforme as instruções da controladora. O CNPJ é parâmetro versionado com o texto do Termo (PROT-V2-09) |
| Encarregado (DPO) | O indicado pela controladora no cadastro da empresa (art. 41). Canal de privacidade da operadora: contato@morpheus.com.br |
| Garantia contratual | Termo de Compromisso de Vedação de Acesso Individual, assinado pela controladora no cadastro (PRD 2.3 §6.4, ADR-0012) |
| Referências | DATA_INVENTORY, DPIA_RIPD, RETENTION_AND_DELETION, DATA_SUBJECT_REQUESTS, TDD-003 |

> As bases legais seguem as finalidades do PRD 2.3 (§6.1, etapa 4). O enquadramento por operação é **proposta da engenharia** e precisa de validação jurídica (OQ-LGPD-02, OQ-LGPD-10, OQ-LGPD-11). Este registro não atesta conformidade. Cabe à controladora manter o seu próprio registro (art. 37). Esta minuta serve de insumo para ele.

## 1. Operações

| ID | Operação | Finalidade | Titulares | Categorias de dados | Base legal (proposta) | Fonte | Compartilhamento e suboperadores | Transferência internacional | Retenção (proposta) | Salvaguardas principais |
|---|---|---|---|---|---|---|---|---|---|---|
| OP-01 | Cadastro da empresa contratante | Contratar e configurar o piloto | Representantes (REP) | E. ID/P de contatos e do DPO | Execução de contrato (art. 7º, V) | Formulário web por link de cadastro (`/onboarding/company/*`) | Provedor da VM, provedor de consulta de CNPJ (só CNPJ) | A verificar (provedor da VM) | Contrato + 5 anos (empresa), + 2 anos (contatos) | Token de uso restrito, rascunho no servidor, upload revalidado |
| OP-02 | Termo de Compromisso de Vedação de Acesso Individual | Condicionar a ativação da campanha e o acesso ao painel, e provar a obrigação contratual | REP (signatário) | T/P (assinatura, estado, histórico) | Execução de contrato e exercício regular de direitos (art. 7º, V e VI). Validade da assinatura eletrônica simples em OQ-LGPD-18 | Etapa 5 do cadastro, ações do admin | — | Não | Enquanto houver dados sob guarda + 5 anos | Eventos append-only, versão imutável com hash, gate técnico (403 `commitment_required`) |
| OP-03 | Convites por setor | Convidar colaboradores e vincular o setor (CONF-28, OQ-PROD-06) | Colaboradores (COL) | T/P (token em hash, setor) | Execução de contrato com a controladora | Admin INTEGRA gera, empresa distribui pelos canais internos | Empresa recebe o lote de convites, sem saber quem aceitou | Não | Não aceitos: 30 dias após o fim da janela de adesão | Token de 256 bits, só o hash no banco, prazo, uso restrito à finalidade |
| OP-04 | Termo de Consentimento web (8 etapas) | Registrar os três aceites por finalidade, identificados pelo CPF | COL | ID (CPF cifrado), T/P (eventos, etapas, comprovante) | Obrigação legal e exercício regular de direitos para a prova do consentimento (art. 7º, II e VI, proposta). Prazo do CPF em OQ-LGPD-19 | Formulário web (`/participant/consent`) | — | Não | Eventos: fim do tratamento + 5 anos | Append-only, versão e hash do aviso, comprovante emitido pelo servidor, CPF mascarado, sem IP nem user-agent |
| OP-05 | T0 e T1 web, com Epworth | Autopercepção, devolutiva e personalização | COL | S. P (faixa etária, turno, preferências). Inclui medicações e texto livre de Q22 (CONF-31). Gênero desabilitado (CONF-24) | Consentimento específico e destacado (art. 11, I) | Formulário web (`/participant/assessments`) | — | Não | Ciclo + 12 meses, depois anonimização ou eliminação conforme o RIPD | Gate de consentimento, rascunho no servidor com 3 dias, pseudonimização, RLS |
| OP-06 | Contato pelo WhatsApp | Enviar o template de opt-in depois do T0 e conduzir as interações curtas | COL | ID (telefone), P | Consentimento (aceite `whatsapp_contact`) | Módulo 0 do T0 (telefone), bot | Meta Cloud API (infraestrutura de mensageria), hospedagem do bot | Provável (Meta), a avaliar | Ciclo + prazo do RIPD (OQ-LGPD-19) | Evento `participant.whatsapp_optin_ready`, janela de 24 h, templates aprovados, mensagens sem nomes de doença nem escores |
| OP-07 | Check-ins diários | Acompanhamento | COL | S/P | Consentimento específico (art. 11, I) | Bot | Meta, hospedagem do bot | idem | Ciclo + 12 meses | Gate, `data_referencia`, `answer_state` |
| OP-08 | Conteúdo (Edu e Care) e personalização | Enviar estratégias aprovadas com explicação ("Por que estou recebendo isso?") | COL | P (regra acionada) | Consentimento | Regras determinísticas | Bot | idem | 12 meses (log de interação) | Sem LLM na plataforma |
| OP-09 | Experimentos de 7 dias | Experimento comportamental | COL | S/P | Consentimento | Bot | idem | idem | Ciclo + 12 meses | idem |
| OP-10 | Segurança e encaminhamento | Orientar sinais de alerta e acionar o protocolo de autolesão (CVV 188, SAMU 192) | COL | S | Consentimento (art. 11, I) ou outra hipótese do art. 11, II, a definir (OQ-LGPD-12) | Regras sobre respostas e mensagens | Nenhum. O perfil assistencial está desativado (CONF-27) | Não | 5 anos [PROPOSTA] | Mensagens aprovadas, o sistema nunca se apresenta como serviço de emergência, encaminhamento sem presumir atendimento |
| OP-11 | Insights individuais e devolutiva T1 | Devolutiva ao titular | COL | S (derivado) | Consentimento | Job | Bot (entrega) | idem | 90 dias (recalculável) | Escopo por `participant_ref` |
| OP-12 | Indicadores agregados para o painel e o PGR (NR-1) | Inventário de riscos psicossociais da controladora | COL (indireto) | Agregado protegido | Dados anonimizados (art. 12) e obrigação legal (art. 11, II, a). A classificação como anônimo depende de OQ-LGPD-11 | Job | Empresa contratante (somente agregados, com compromisso vigente) | Não | Contrato + 5 anos. Séries agregadas mantidas após a eliminação dos dados individuais | n ≥ 10 fixo, supressão complementar, snapshots, recorte só por setor, bloqueio auditado (`aggregate_scope_blocked`), sem ranking |
| OP-13 | Direitos do titular | Atender o art. 18, as palavras-chave MEUS DADOS, PAUSAR e SAIR e o histórico de acessos (cláusula 6 do compromisso) | COL | T/P | Obrigação legal | Bot, web, canal de privacidade da operadora, DPO da controladora | — | Não | 5 anos após a conclusão | Verificação por posse do número ou por sessão do link com CPF |
| OP-14 | Usuários do painel | Autenticação e autorização | ADM, REP | ID/P, credenciais | Execução de contrato e legítimo interesse (art. 7º, V e IX) | Admin | Provedor de e-mail transacional | A verificar | Vigência + 2 anos | Argon2id, TOTP |
| OP-15 | Auditoria, eventos de acesso e logs de segurança | Responsabilização, segurança e prevenção a fraudes | ADM, REP, COL (pseudônimo) | T | Obrigação legal e exercício regular de direitos (art. 11, II, a e d) | Sistema | Relatórios ao DPO da controladora (cláusula 6) | Não | Auditoria 5 anos, segurança 90 dias, aplicação 30 dias | Append-only, hash-chain, sem conteúdo de saúde |
| OP-16 | Backups | Continuidade | Todos | Todos (cifrados) | Acessória às operações acima | Sistema | Destino externo (OQ-SEC-05) | A verificar | Cerca de 90 dias | `age`, AES-256 em repouso (OQ-INF-07), chave separada, ledger de eliminação |
| OP-17 | Uso científico secundário | Pesquisa | COL | S (pseudonimizado ou anonimizado) | Não previsto no Termo v1.0. Exigiria nova finalidade ou art. 11, II, c (a validar) | Base operacional | Responsável científico | Não | — | **Fora do MVP** até haver finalidade e aceite próprios |
| OP-18 | LLM no bot (se houver) | Interpretar mensagens abertas | COL | Só o texto necessário, **sem dado identificável** (PRD 2.3 US8.2, D13) | A validar (OQ-LGPD-08) | Bot | Provedor de IA (suboperador) | Provável | — | R-LLM-1 a R-LLM-5 (TDD-003 §5.14). Texto livre de Q22 nunca vai ao LLM |
| OP-19 | Eventos de analytics | Métricas de produto (28 eventos do PRD 2.3) | COL (pseudônimo), REP | P | Legítimo interesse ou consentimento (a validar) | Outbox | — | Não | 12 meses, depois agregação | Sem conteúdo de resposta nem CPF |

## 2. Agentes, suboperadores e terceiros (a confirmar)

| Parte | Papel | Dados | Contrato | Status |
|---|---|---|---|---|
| Empresa contratante | **Controladora** (PRD 2.3). Destinatária apenas de agregados | Cadastro, lote de convites, agregados | Contrato, acordo de tratamento e Termo de Compromisso | Papel decidido pelo produto. Validação jurídica recomendada |
| Morpheus (plataforma INTEGRA) | **Operadora** | Todos, conforme instruções da controladora | Contrato com a controladora | PRD 2.3 |
| Provedor da VM (host compartilhado) | Suboperador (infraestrutura) | Todos (cifrados em parte) | Verificar termos e localização | OQ-LGPD-15 |
| Meta (WhatsApp Business Cloud API) | Infraestrutura de mensageria, conforme o PRD. Enquadramento a avaliar pelo jurídico | Telefone, mensagens | Termos da Meta | OQ-WA-01 (parcial), OQ-WA-18 |
| Desenvolvedor e hospedagem do bot | Suboperador | Telefone, `participant_ref`, respostas em trânsito | Contrato com cláusulas LGPD e R-LLM | OQ-WA-01, OQ-LGPD-08 |
| Provedor de LLM do bot | Suboperador | Nenhum dado identificável | Acordo de tratamento e transferência internacional | OQ-LGPD-08 |
| Destino de backup | Suboperador | Backups cifrados | Acordo de tratamento | OQ-SEC-05 |
| Consulta de CNPJ | Terceiro | CNPJ | Termos | PROT-C-07 |
| Projetos co-hospedados (n8n, heyform, Easypanel) | Nenhum. **Sem acesso** | Nenhum | Isolamento técnico | VM-03 |

## 3. Vedações de uso
- A controladora não acessa, solicita, consulta, copia, armazena nem utiliza dados individuais de participantes (cláusulas 1 e 2 do Termo de Compromisso).
- É proibido usar dados ou indicadores para fins discriminatórios, punitivos, rankings ou avaliação de desempenho individual (art. 6º, IX, e cláusula 3).
- Pedidos de acesso individual da controladora, por qualquer canal, são recusados pela operadora e registrados como `individual_access_attempted` (cláusula 4).
