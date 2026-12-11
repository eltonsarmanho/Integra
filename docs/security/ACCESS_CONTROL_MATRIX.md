# Matriz de Controle de Acesso do INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW · Data: 2026-12-11 |
| Base | PRD 2.3 US7.2 e §6.1, etapa 5 (4 perfis), §6.4 (Termo de Compromisso), CONF-09, CONF-27, CONF-35, ADR-0009, ADR-0011, ADR-0012, TDD-003 §5.4 |
| Regra geral | **Default deny.** Tudo que não está como P ou C# é N. Recurso fora do escopo → 404 |

## 1. Perfis do PRD e papéis técnicos

O PRD 2.3 define quatro perfis no Termo. A tabela abaixo os mapeia para os papéis técnicos já usados na arquitetura. SVC_WA e OPS são papéis técnicos sem correspondente no Termo. ASSIST existe no desenho, mas fica **desativado por feature flag** (`assist_access_enabled = false`) até a decisão de CONF-27.

| Perfil do PRD 2.3 | Papel técnico | Regra do Termo (etapa 5) |
|---|---|---|
| Colaborador | COL | Vê apenas os próprios registros |
| Empresa contratante (agregados) | EMPRESA | Vê apenas agregados com n ≥ 10, e só com Termo de Compromisso vigente |
| Responsável científico/admin INTEGRA | CIENT e ADMIN, com permissões internas distintas para aprovação científica e operação (CONF-35, proposta) | Sem identificação direta vinculada a dados de saúde |
| DPO/admin técnico | ADMIN com a função DPO/auditor (C12) | Vê trilhas de auditoria, não conteúdo de saúde |
| (sem perfil no Termo) | SVC_WA, OPS | Papéis técnicos |
| Profissional assistencial (pendente) | ASSIST, desativado | — |

O DPO indicado pela controladora recebe os relatórios de auditoria da operadora (cláusula 6). Se ele terá conta própria no painel é decisão de Produto e Jurídico ainda não registrada. Proposta: não ter conta no MVP e receber relatórios exportados pela função DPO da operadora.

| Código | Papel | Autenticação | Escopo |
|---|---|---|---|
| COL | Colaborador (titular) | Na web: sessão `__Host-integra_part` obtida pela troca do token do convite ou do link, com confirmação do CPF na retomada (ADR-0011). No WhatsApp: posse do número, **sempre mediada** pelo SVC_WA | Somente os próprios dados |
| EMPRESA | Empresa contratante | No cadastro: sessão obtida pelo link de cadastro emitido pelo admin. No painel: senha + TOTP (OQ-SEC-01) | Exatamente 1 tenant |
| ADMIN | Administrador INTEGRA e admin técnico | Senha + TOTP | Tenants atribuídos |
| CIENT | Responsável científico | Senha + TOTP | Catálogo global. Microdados só mediante autorização (C10) |
| ASSIST | Profissional assistencial autorizado | **Desativado** (CONF-27) | — |
| SVC_WA | Serviço WhatsApp (bot) | OAuth2 client credentials + scopes `wa.*` | Participante resolvido na requisição |
| OPS | Operação e infraestrutura | SSH por chave e acesso a secrets e backup por runbook | Infra, **sem** acesso de aplicação a dados pessoais |

## 2. Legenda
**P** = permitir · **N** = negar · **C#** = condicional (ver §4) · Ações: L (listar), R (ler), C (criar), U (alterar), D (excluir ou desativar), X (ação específica).

## 3. Matriz

| Recurso | COL | EMPRESA | ADMIN | CIENT | SVC_WA | OPS | ASSIST |
|---|---|---|---|---|---|---|---|
| Link de cadastro da empresa | N | Usar o próprio (C15) | C, revogar (C1) | N | N | N | N |
| Cadastro da empresa (rascunho, setores, contatos, DPO, logo) | N | C/U próprio no cadastro (C15). R/U próprio depois (C2) | P L/R/U (C1), aprovar: X (C1), D = desativar | R (nome e setores) | N | N | N |
| Termo de Compromisso (versões) | N | R versão vigente | C/U rascunho, publicar: C8 | R | N | N | N |
| Assinatura do Termo de Compromisso | N | Assinar ou recusar: X (C15). R próprio | R. Suspender ou rescindir: X (C3) | N | N | N | N |
| Campanha (configuração, datas, duração até 84 dias) | N | R própria, sem configuração (C2) | L/R/C/U (C1). Ativar: X (C3, C14) | R | R mínimo (estado e agenda do participante) | N | N |
| Convites por setor (lote) | N | R lote do próprio tenant para distribuição, sem estado individual (C2) | C, revogar (C1, C14) | N | N | N | N |
| Link de formulário (T1, retomada) | Usar o próprio (C4) | N | N | N | C (C7, scope `wa.forms.links`) | N | N |
| Identidade (CPF, telefone) | C no Termo e no T0, R mascarado próprio (C4) | N | R decifrado: N (exceção C5) | N | Resolver por telefone: X (C7). R decifrado: N | N | N |
| Termo de Consentimento (versões) | R | R | C/U rascunho, publicar: C8 | C/U texto científico | R | N | N |
| Consentimento (eventos, etapas, comprovante) | C/R próprio na web (C4). Revogar pela web ou por SAIR | N | R metadados sem saúde (C1) | R versões | R estado, C revogação (C7) | N | N |
| Sessão de preenchimento e respostas do T0 e T1 | C/U/R próprio na web (C4, C9) | N | **N** (exceção C5) | R microdados: C10 | **N** (rotas removidas na versão 0.2.0) | N | N |
| Check-ins e experimentos | C/R próprio via bot (C4, C9) | N | **N** | R microdados: C10 | C (C7, C9) | N | N |
| Insights individuais | R próprio (C4) | N | N | R (C10) | R (C7) | N | N |
| Alertas de segurança e encaminhamentos | R orientação recebida | N | R contagens agregadas | R regras e agregados. Caso: C10 | C evento e R mensagem aprovada (C7) | N | N (flag) |
| Conteúdo (Edu e Care) | R (via bot) | N | C/U rascunho, publicar: C8 | C/U/aprovar | R aprovados | N | N |
| Catálogo (instrumentos, check-ins, regras) | N | N | R, C/U rascunho | C/U/aprovar (C8) | R versão vigente | N | N |
| Agregados (indicadores) | N | R snapshots publicados do próprio tenant (C2, C11, C14) | R, publicar: X (C3) | R | N | N | N |
| Eventos de acesso e trilha de auditoria | Histórico dos próprios acessos via pedido (C16) | N | R (função DPO/auditor, C12) | N | N | R integridade (cadeia), sem conteúdo | N |
| Usuários do painel | N | N | L/R/C/U/D (C3) | N | N | N | N |
| Clientes de serviço (bot) | N | N | L/R/C/revogar/rotacionar (C3) | N | R próprio token | N | N |
| Backups | N | N | R status | N | N | X executar e restaurar (C13) | N |
| Pedidos de titular | C/R próprio (C4) | N | R/U fila sem saúde (função DPO, C12) | N | C (C7, scope `wa.dsr.write`) | N | N |
| Segredos e chaves | N | N | N | N | N | X rotação e custódia (C13) | N |
| Telemetria e logs técnicos | N | N | R métricas operacionais | N | N | R (sem payload pessoal) | N |

## 4. Condições

| ID | Condição |
|---|---|
| C1 | Somente tenants presentes no escopo do usuário, com filtro na consulta e RLS |
| C2 | `tenant_id` fixo da conta. IDs de outro tenant → 404 |
| C3 | Step-up MFA (até 5 min) e auditoria. O limiar n ≥ 10 é **fixo** e não pode ser alterado por nenhum papel (ADR-0009, ADR-0012) |
| C4 | Somente o próprio titular. Na web: sessão do link, restrita à finalidade (no máximo 2 h, renovada por atividade), com CPF confirmado na retomada. No WhatsApp: `participant_ref` resolvido do número que envia a mensagem |
| C5 | **Exceção** (por exemplo, correção pedida pelo titular): grant temporário (até 1 h), justificativa, step-up, alerta ao DPO e auditoria campo a campo |
| C6 | Reservada ao perfil assistencial. **Inativa** enquanto a feature flag estiver desligada (CONF-27). O desenho anterior (grant por caso, quebra de vidro) fica documentado no TDD-003 para eventual ativação |
| C7 | Scope OAuth correspondente (`wa.*`), `participant_ref` com matrícula ativa e consentimento válido para a finalidade (exceto `resolve`, estado do consentimento, revogação e pedidos de titular) |
| C8 | Aprovação por duas pessoas: autor ≠ aprovador. CIENT aprova conteúdo científico. O texto publicado é imutável (hash) |
| C9 | Gate `require_consent` (403 `consent_required`), participante não pausado nem saído |
| C10 | Necessidade documentada, autorização (DPO e Gestão) e ambiente controlado. Preferir extração pseudonimizada ou agregada, com acesso temporário e auditado |
| C11 | Apenas snapshots imutáveis com supressão (n ≥ 10, complementar, dominância), sem filtros livres, um eixo de recorte (setor). Recorte com n < 10 → 422 `aggregate_scope_blocked`, com evento de auditoria |
| C12 | Usuário ADMIN com função DPO/auditor designada, sem conteúdo de saúde |
| C13 | Runbook, chave de restore sob custódia dupla e operação registrada |
| C14 | **Termo de Compromisso vigente** para a campanha. Sem ele, a campanha não é ativada nem gera convites, e toda rota de `/api/v1/company/*` responde 403 `commitment_required`, com evento `panel_access_blocked` (ADR-0012) |
| C15 | Sessão de cadastro obtida pelo link emitido pelo admin, com escopo restrito àquela empresa e àquele cadastro |
| C16 | Pedido do titular (DATA_SUBJECT_REQUESTS §2). A resposta mostra perfil, data, finalidade e resultado, sem nomes de pessoas nem conteúdo |

## 5. Regras transversais
1. ADMIN **não** lê respostas de saúde, check-ins, experimentos nem identidade decifrada por padrão.
2. EMPRESA nunca acessa participantes, estado individual de convites, adesão por pessoa, respostas, alertas, pedidos de titular nem contagens por parâmetro livre, ainda que seja a controladora. A vedação é contratual (Termo de Compromisso) e técnica.
3. Qualquer pedido de acesso individual feito pela empresa, por qualquer canal, inclusive informal, é recusado pela operadora e registrado como `individual_access_attempted`. A suspensão ou rescisão por descumprimento gera `individual_access_sanctioned` e segue o INCIDENT_RESPONSE (PB-07).
4. Nenhum papel pode usar dados ou indicadores para fins discriminatórios, punitivos, rankings ou avaliação de desempenho individual (art. 6º, IX). O painel não oferece ranking nem comparação entre pessoas.
5. SVC_WA nunca lista participantes, nunca recebe `participant_id` interno nem CPF e, desde a versão 0.2.0, não grava consentimento nem respostas do T0 e T1.
6. OPS não usa credenciais de aplicação para consultar dados. O acesso direto ao banco ocorre só por incidente ou runbook e é registrado.
7. Toda negação por política gera evento de auditoria (detecção de BOLA). Negações do painel da empresa usam os eventos `panel_access_blocked` e `aggregate_scope_blocked`.
8. Revisão trimestral de usuários e grants, com remoção em até 24 h após desligamento.
9. Mudanças nesta matriz exigem PR com atualização dos testes de autorização (TDD-003 §9).
