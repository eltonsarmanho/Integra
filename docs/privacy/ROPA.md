# Registro das Operações de Tratamento (ROPA) — INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW (minuta técnica) · Data: 2026-12-07 |
| Controlador | **A validar** (OQ-LGPD-01). Hipótese: INTEGRA controladora dos dados dos participantes; empresa contratante controladora apenas dos dados de convite que fornece. **Contradição registrada:** o aceite do protótipo 1 declara a empresa como controladora e "Morpheus" como operadora (PROT-C-05) |
| Encarregado (DPO) | TBD (OQ-GOV-01) — canal: OQ-LGPD-14 |
| Referências | DATA_INVENTORY, DPIA_RIPD, RETENTION_AND_DELETION, TDD-003 |

> Bases legais são **hipóteses sugeridas, a validar** pelo controlador/DPO. Este registro não atesta conformidade.

## 1. Operações

| ID | Operação | Finalidade | Titulares | Categorias de dados | Base legal (sugestão) | Fonte | Compartilhamento / operadores | Transferência internacional | Retenção (proposta) | Salvaguardas principais |
|---|---|---|---|---|---|---|---|---|---|---|
| OP-01 | Cadastro de empresa contratante | Contratar e configurar piloto | Representantes (REP) | E; ID/P de contatos | Execução de contrato (art. 7º, V) | Formulário do painel | Provedor da VM; provedor de lookup CNPJ (só CNPJ) | A verificar (provedor VM) | Contrato + 5 anos (empresa); + 2 anos (contatos) | MFA, RBAC, auditoria |
| OP-02 | Importação de convites | Convidar colaboradores elegíveis | Colaboradores (COL) | ID (telefone), setor | A validar: legítimo interesse/contrato da empresa (art. 7º) | Empresa contratante | Bot/provedor WhatsApp (envio do convite) | Provável (Meta) — a avaliar | Não aceitos: 30 dias após fim da janela de adesão | Canal seguro, cofre AEAD+HMAC |
| OP-03 | Ativação e consentimento | Registrar manifestação por finalidade | COL | T/P (evento) | Obrigação de demonstrar consentimento (a validar) | Bot | Provedor WhatsApp (mensagem) | idem | Fim do tratamento + 5 anos | Append-only, versão do aviso, sem IP/UA |
| OP-04 | Scan T0/T1 e Epworth | Autopercepção, devolutiva, personalização | COL | S | Consentimento específico e destacado (art. 11, I) — OQ-LGPD-02 | Bot | Provedor WhatsApp (conteúdo trafega pela plataforma Meta) | idem | Ciclo + 12 meses → anonimizar/eliminar | Gate de consentimento, pseudonimização, RLS |
| OP-05 | Check-ins diários | Acompanhamento | COL | S/P | idem | Bot | idem | idem | idem | idem |
| OP-06 | Conteúdo e personalização | Enviar estratégias aprovadas com explicação | COL | P (regra acionada) | Consentimento | Regras determinísticas | Bot | idem | 12 meses (log de interação) | Sem LLM na plataforma |
| OP-07 | Experimentos de 7 dias | Experimento comportamental | COL | S/P | Consentimento | Bot | idem | idem | Ciclo + 12 meses | idem |
| OP-08 | Safety e encaminhamento | Orientar sinais de alerta | COL | S | A validar: consentimento ou tutela da saúde (art. 11, II) — OQ-LGPD-12 | Regras sobre respostas | Profissional assistencial (interno/contratado) | Não | 5 anos (proposta) | Grants temporários, quebra de vidro auditada |
| OP-09 | Insights individuais | Devolutiva ao titular | COL | S (derivado) | Consentimento | Job | Bot (entrega) | idem | 90 dias (recalculável) | Escopo por `participant_ref` |
| OP-10 | Indicadores agregados | Painel corporativo | COL (indireto) | Agregado protegido | A validar (OQ-LGPD-11) | Job | Empresa contratante (somente agregados) | Não | Contrato + 5 anos | k ≥ 10 (min 5), supressão complementar, snapshots |
| OP-11 | Direitos do titular | Atender art. 18 | COL | T/P | Obrigação legal | Bot / e-mail DPO | — | Não | 5 anos após conclusão | Verificação por posse do número |
| OP-12 | Usuários do painel | Autenticação e autorização | ADM, REP | ID/P, credenciais | Execução de contrato / legítimo interesse | Admin | Provedor de e-mail transacional | A verificar | Vigência + 2 anos | Argon2id, TOTP |
| OP-13 | Auditoria e logs de segurança | Responsabilização, segurança | ADM, COL (pseudônimo) | T | Legítimo interesse / obrigação (a validar) | Sistema | — | Não | Auditoria 5 anos; seg. 90 dias; app 30 dias | Append-only, hash-chain, sem conteúdo |
| OP-14 | Backups | Continuidade | Todos | Todos (cifrados) | Acessória às operações acima | Sistema | Provedor de armazenamento externo (OQ-SEC-05) | A verificar | ≈ 90 dias | `age`, chave separada, ledger de eliminação |
| OP-15 | Uso científico secundário | Pesquisa | COL | S (pseudonimizado/anonimizado) | Consentimento opcional ou art. 11, II, c (a validar) | Base operacional | Responsável científico | Não | A definir | Só com `research.secondary`; ambiente controlado |
| OP-16 | LLM no bot (se houver) | NLU/geração de mensagens | COL | **Proibido** dados de saúde/identificadores sem avaliação | A validar (OQ-LGPD-08) | Bot | Provedor de IA (operador) | Provável | — | R-LLM-1..5 (TDD-003 §5.14) |

## 2. Operadores e terceiros (a confirmar)

| Parte | Papel provável | Dados | Contrato/DPA | Status |
|---|---|---|---|---|
| Provedor da VM (host compartilhado) | Operador (infra) | Todos (cifrados em parte) | Verificar termos e localização | OQ-LGPD-15 |
| Provedor WhatsApp (Meta / BSP) | Operador ou terceiro independente — a avaliar | Telefone, mensagens | Termos do provedor | OQ-WA-01 |
| Desenvolvedor/hospedagem do bot | Operador | Telefone, `participant_ref`, respostas em trânsito | Contrato com cláusulas LGPD e R-LLM | OQ-WA-01, OQ-LGPD-08 |
| Provedor de LLM do bot | Suboperador | Nenhum dado pessoal sem aprovação | DPA + transferência internacional | OQ-LGPD-08 |
| Destino de backup | Operador | Backups cifrados | DPA | OQ-SEC-05 |
| Lookup de CNPJ | Terceiro | CNPJ | Termos | PROT-C-07 |
| Empresa contratante | Co-controladora (convite) / destinatária de agregados | Lista de telefones; agregados | Contrato + acordo de tratamento | OQ-LGPD-01 |
| Projetos co-hospedados (n8n, heyform, Easypanel) | Nenhum — **sem acesso** | Nenhum | Isolamento técnico | VM-03 |
