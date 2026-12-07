# Matriz de Controle de Acesso do INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Base | PRD US7.2 (5 perfis) + 2 papéis técnicos (CONF-09), Prompt ETAPA 8, TDD-003 §5.4 |
| Regra geral | **Default deny.** Tudo que não está como PERMITIR/COND é NEGAR. Recurso fora do escopo → 404 |

## 1. Papéis

| Código | Papel | Autenticação | Escopo |
|---|---|---|---|
| COL | Colaborador (titular) | Posse do número WhatsApp, **sempre mediado** pelo SVC_WA | Somente os próprios dados (`participant_ref`) |
| ADMIN | Administrador INTEGRA | Senha + TOTP | Tenants atribuídos |
| CIENT | Responsável científico | Senha + TOTP | Catálogo global, com microdados só mediante grant |
| ASSIST | Profissional assistencial autorizado | Senha + TOTP + registro profissional | Casos atribuídos / grants temporários |
| EMPRESA | Empresa contratante (gestor) | Senha + TOTP (OQ-SEC-01) | Exatamente 1 tenant |
| SVC_WA | Serviço WhatsApp (bot) | OAuth2 client credentials + scopes | Participante resolvido na requisição |
| OPS | Operação/infra | SSH por chave + acesso a secrets/backup por runbook | Infra, **sem** acesso de aplicação a dados pessoais |

Função de **Encarregado/DPO**: atribuída como permissão adicional (`privacy.dsr.manage`, `privacy.blocked.read`, leitura de auditoria) a um usuário ADMIN designado. Não é um papel separado no MVP [PROPOSTA].

## 2. Legenda
**P** = permitir · **N** = negar · **C#** = condicional (ver §4) · Ações: L (listar), R (ler), C (criar), U (alterar), D (excluir/desativar), X (ação específica).

## 3. Matriz

| Recurso | COL (via bot) | ADMIN | CIENT | ASSIST | EMPRESA | SVC_WA | OPS |
|---|---|---|---|---|---|---|---|
| Empresa (cadastro, setores, contatos, logo) | N | P L/R/C/U (C1), D = desativar | R (nome/setores) | N | R/U próprio (C2) | N | N |
| Campanha/ciclo (config., k, datas) | N | P L/R/C/U (C1), alterar k: C3 | R | N | R próprio, sem config. de k (C2) | R mínimo (estado/agenda do participante) | N |
| Identidade do participante (telefone, apelido) | R/U próprio (C4) | Importar convites: C (C1, escrita sem leitura). R decifrado: N (exceção C5) | N | R telefone: C6 | N | Resolver por telefone: X (C7). R decifrado: N | N |
| Consentimento (eventos) | C/R próprio (C4) | R metadados agregados/por participante sem saúde (C1) | R versões de aviso | R estado do participante do caso (C6) | N | C/R (C7) | N |
| Avisos/termos (versões) | R | C/U rascunho, publicar: C8 | C/U texto científico | R | R | R | N |
| Respostas (Scan, Epworth) | C/R próprio (C4, C9) | **N** (exceção: C5) | R microdados: C10 | R itens do gatilho (C6) | N | C/U própria sessão (C7, C9) | N |
| Check-ins e experimentos | C/R próprio (C4, C9) | **N** | R microdados: C10 | R itens do gatilho (C6) | N | C (C7, C9) | N |
| Insights individuais | R próprio (C4) | N | R (C10) | N | N | R (C7) | N |
| Alertas de segurança / encaminhamentos | R orientação recebida | R contagens agregadas | R regras + agregados, caso: C10 | R/U caso (C6) | N | C evento + R mensagem aprovada (C7) | N |
| Conteúdo (estratégias) | R (via bot) | C/U rascunho, publicar: C8 | C/U/aprovar | R | N | R aprovados | N |
| Catálogo (instrumentos, check-ins, regras de personalização/safety) | N | R, C/U rascunho | C/U/aprovar (C8) | R regras de safety | N | R versão vigente | N |
| Agregados (indicadores) | N | R, publicar/republicar: X (C3) | R | N | R snapshots publicados do próprio tenant (C2, C11) | N | N |
| Trilha de auditoria | N | R (função DPO/auditor, C12) | N | N | N | N | R integridade (verificação de cadeia), sem conteúdo |
| Usuários do painel | N | L/R/C/U/D (C3) | N | N | N | N | N |
| Clientes de serviço (bot) | N | L/R/C/revogar/rotacionar (C3) | N | N | N | R próprio token | N |
| Backups | N | R status | N | N | N | N | X executar/restaurar (C13) |
| Pedidos de titular (DSR) | C/R próprio (C4) | R/U fila sem saúde (função DPO, C12) | N | N | N | C (C7, scope `wa.dsr.write`) | N |
| Segredos/chaves | N | N | N | N | N | N | X rotação/custódia (C13) |
| Telemetria/logs técnicos | N | R métricas operacionais | N | N | N | N | R (sem payload pessoal) |

## 4. Condições

| ID | Condição |
|---|---|
| C1 | Somente tenants presentes no escopo do usuário, com filtro na consulta + RLS |
| C2 | `tenant_id` fixo da conta, e IDs de outro tenant → 404 |
| C3 | Step-up MFA (≤ 5 min) + auditoria. k ≥ 5 obrigatório (default 10) |
| C4 | Somente o próprio titular, identificado pelo `participant_ref` resolvido do número que envia a mensagem |
| C5 | **Exceção excepcional** (ex.: correção solicitada pelo titular via DSR): grant temporário (≤ 1 h), justificativa, step-up, alerta ao DPO, campo a campo auditado |
| C6 | Grant ativo para caso de safety do mesmo tenant (default 24 h, máx. 72 h) **ou** quebra de vidro (1 h, justificativa, step-up, alerta imediato, revisão ≤ 72 h). Telefone só com `assist.contact` concedido, sem listagem/busca livre |
| C7 | Scope OAuth correspondente (`wa.*`), `participant_ref` com matrícula ativa e consentimento válido para a finalidade (exceto `resolve`, consentimento e DSR) |
| C8 | Fluxo de aprovação de duas pessoas: autor ≠ aprovador. CIENT aprova conteúdo científico |
| C9 | Gate `require_consent(health.data)`, participante não pausado/saído |
| C10 | Necessidade documentada + autorização (DPO + Gestão) + ambiente controlado. Preferir extração pseudonimizada/agregada, com acesso temporário e auditado |
| C11 | Apenas snapshots imutáveis com supressão (k, complementar, dominância), sem filtros livres, um eixo de recorte |
| C12 | Usuário ADMIN com função DPO/auditor designada, sem conteúdo de saúde |
| C13 | Runbook, chave de restore sob custódia dupla, operação registrada |

## 5. Regras transversais
1. ADMIN **não** lê respostas de saúde, check-ins, experimentos nem identidade decifrada por padrão.
2. EMPRESA nunca acessa: participantes, convites individuais, adesão por pessoa, respostas, alertas, DSR, contagens por parâmetro livre.
3. SVC_WA nunca lista participantes nem recebe `participant_id` interno.
4. OPS não usa credenciais de aplicação para consultar dados. O acesso direto ao DB ocorre só por incidente/runbook e é registrado.
5. Toda negação por política gera evento de auditoria (detecção de BOLA).
6. Revisão trimestral de usuários e grants, com remoção em ≤ 24 h após desligamento.
7. Mudanças nesta matriz exigem PR com atualização dos testes de autorização (TDD-003 §9).
