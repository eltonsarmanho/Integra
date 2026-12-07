# Modelo de Ameaças do INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Método | STRIDE por fronteira de confiança, mapeamento OWASP API Security Top 10 (2023) e capítulos do OWASP ASVS 5.0 (citados por nome, sem números de requisito) |
| Escopo | Arquitetura de TDD-000/TDD-003 e VM de VM_INVENTORY |

## 1. Ativos

| ID | Ativo | Sensibilidade |
|---|---|---|
| AS-01 | Respostas de saúde, Epworth, check-ins, experimentos | Crítica |
| AS-02 | Identidade do participante (telefone, apelido) e mapeamento `participant_ref` | Crítica |
| AS-03 | Eventos de safety, encaminhamentos, grants assistenciais | Crítica |
| AS-04 | Chaves: KEK, `K_lookup`, `K_totp`, `K_audit`, chave JWT, senhas de DB | Crítica |
| AS-05 | Credencial do client do bot | Alta |
| AS-06 | Sessões e credenciais de usuários do painel | Alta |
| AS-07 | Eventos de consentimento e trilha de auditoria (integridade) | Alta |
| AS-08 | Indicadores agregados (confidencialidade de indivíduos) | Alta |
| AS-09 | Backups | Crítica |
| AS-10 | Dados da empresa e contatos | Média |
| AS-11 | Disponibilidade do serviço (jornada diária) | Média |

## 2. Atores de ameaça

| Ator | Motivação | Capacidade |
|---|---|---|
| Atacante externo oportunista | Credenciais, ransomware, mineração | Varredura, credential stuffing, exploits públicos |
| Gestor/usuário de empresa curioso ou mal-intencionado | Saber quem tem problema de sono/humor e quem participa | Acesso legítimo ao painel agregado e conhecimento do quadro de pessoal |
| Usuário de outra empresa (tenant) | Dados de concorrente | Sessão válida em outro tenant |
| Insider INTEGRA (Admin/Ops) | Curiosidade, venda de dados | Acesso privilegiado |
| Profissional assistencial | Acesso além do caso | Papel legítimo |
| Bot comprometido / 2º dev | Exfiltração via API | Credencial válida com scopes |
| Projeto co-hospedado comprometido (n8n, heyform, Easypanel) | Movimento lateral | Acesso ao Docker/host |
| Provedor de LLM/WhatsApp | Uso secundário de dados | Recebe o que o bot enviar |

## 3. Fronteiras de confiança

```mermaid
flowchart LR
  subgraph Internet
    U[Navegador admin/empresa]
    BOT[Bot WhatsApp]
    LLM[Provedor LLM]
  end
  subgraph VM[VM compartilhada]
    T[Traefik/Easypanel]
    API[integra-api]
    DB[(integra-db)]
    OTH[n8n / heyform / Easypanel]
  end
  BK[(Backup externo)]
  U -- TB2 --> T
  BOT -- TB1 --> T
  T --> API
  API -- TB3 --> DB
  OTH -. TB4 host .- DB
  API -- TB5 --> BK
  BOT -. TB7 .- LLM
```
TB1 bot↔API · TB2 navegador↔API · TB3 API↔DB · TB4 host compartilhado · TB5 backups · TB6 administração (painel e SSH) · TB7 bot↔LLM.

## 4. STRIDE por fronteira

### TB1: Bot ↔ API
| STRIDE | Ameaça | Controles | API Top 10 | Residual |
|---|---|---|---|---|
| S | Credencial do bot vazada/reutilizada | Client credentials, segredo Argon2id, JWT 10 min, rotação 90 d, allowlist IP opcional | API2 | Médio |
| T | Replay/duplicação de respostas | Idempotency-Key + hash do corpo, TLS | API6 | Baixo |
| R | Bot nega ter registrado consentimento | `evidence_ref` do provedor, auditoria com client_id | — | Baixo |
| I | Enumeração de telefones via `resolve` e BOLA por `participant_ref` | Respostas indistinguíveis, rate limit, `participant_ref` opaco e verificado contra matrícula ativa | API1, API3 | Baixo |
| I | Respostas excessivas (dados além do necessário) | DTOs mínimos por rota | API3 | Baixo |
| D | Inundação de requisições | Rate limit por client/rota, tamanho de payload, paginação | API4 | Médio (1 vCPU) |
| E | Bot chama rotas admin | Audience e scopes, roteadores separados | API5 | Baixo |
| — | Fluxo de negócio abusado (ex.: completar scan em massa, exportações repetidas) | Quotas por participante/dia | API6 | Baixo |

### TB2: Navegador ↔ API (painel)
| STRIDE | Ameaça | Controles | API Top 10 | Residual |
|---|---|---|---|---|
| S | Credential stuffing, phishing | Argon2id, lista de senhas vazadas, TOTP, bloqueio progressivo | API2 | Médio (TOTP é phishable) |
| S | Sequestro de sessão | Cookie `__Host-` HttpOnly Secure SameSite=Strict, rotação, ociosidade 15 min | API2 | Baixo |
| T | CSRF | Token sincronizador + Origin + SameSite | — | Baixo |
| T | Mass assignment (`tenant_id`, `role`) | Schemas `extra=forbid`, allowlist de propriedades | API3 | Baixo |
| T | Upload malicioso (logo SVG/polyglot) | Assinatura PNG, tamanho, re-encode, storage privado, `nosniff` | API8 | Baixo |
| R | Admin nega alteração | Auditoria hash-chain | — | Baixo |
| I | BOLA entre empresas | Filtro de tenant + RLS + 404 | API1 | Baixo |
| I | Reidentificação por agregados | ADR-0009, snapshots, sem filtros livres | API3, API6 | Médio |
| I | XSS rouba dados da página | React sem `dangerouslySetInnerHTML`, CSP estrita, fontes self-hosted | API8 | Baixo |
| D | Exaustão por Argon2id | Limite de concorrência de verificação, rate limit por IP | API4 | Médio |
| E | Função administrativa sem checagem | Policy Engine por ação e testes de função | API5 | Baixo |
| — | SSRF no lookup de CNPJ | URL fixa do provedor, sem URL do usuário, timeout, allowlist de saída | API7, API10 | Baixo |

### TB3: API ↔ DB
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| S | Uso de credencial do owner em runtime | Papéis separados, owner só em migrations | Baixo |
| T | SQL injection | ORM/consultas parametrizadas, sem SQL dinâmico | Baixo |
| T | Adulteração de auditoria/consentimento | INSERT-only, trigger, hash-chain com âncora externa | Baixo |
| I | `integra_app` lê cofre | Grants: só `integra_identity` | Baixo |
| I | Falha de filtro de tenant | RLS sem BYPASSRLS | Baixo |
| D | Conexões esgotadas | Pool limitado, timeouts | Médio |
| E | Escalada via funções `SECURITY DEFINER` | Proibidas salvo revisão | Baixo |

### TB4: Host compartilhado (VM)
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| S | SSH root com senha (VM-01) | Desativar senha/root e adotar chaves por pessoa (OQ-INF-01/02) | Médio até concluir |
| T/I | Projeto co-hospedado comprometido acessa Docker socket → volumes e secrets do INTEGRA | Redes overlay isoladas, sem montagem do socket em containers INTEGRA, revisão de quem tem acesso ao Docker/Easypanel, secrets tmpfs, KMS futuro | **Alto** (root no host = acesso total) |
| I | Portas Swarm/painel expostas (VM-02) | Firewall `DOCKER-USER`, só 22/80/443 | Médio |
| D | Outro projeto consome CPU/RAM (1 vCPU, sem swap) | Limites por container, swap 2 GB, alertas | Médio |
| E | Escape de container | Imagens mínimas, non-root, `no-new-privileges`, read-only FS, atualizações (VM-05) | Médio |

### TB5: Backups
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| I | Backup roubado/perdido | `age` com chave pública, chave privada sob custódia dupla, cofre cifrado por KEK (não incluída) | Baixo |
| T | Backup adulterado | Checksum + assinatura e restore testado | Baixo |
| D | Backup ausente/corrompido | Alerta de idade e restore mensal | Baixo |
| I | Retenção excessiva | Rotação ≈ 90 d e ledger de eliminação | Baixo |

### TB6: Administração (painel e operação)
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| E | Admin lê respostas sensíveis | Matriz: negado por padrão, microdados só com grant | Baixo |
| E | Assistencial além do caso | Grants por caso, expiração, quebra de vidro alertada | Baixo |
| I | Operador lê dados via `psql` em produção | Acesso ao DB só por runbook, sessão registrada, chave do cofre fora do DB | Médio |
| R | Ação sem trilha | Auditoria obrigatória por caso de uso | Baixo |

### TB7: Bot ↔ LLM (fora da plataforma, responsabilidade compartilhada)
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| I | Envio de saúde/identificadores ao provedor e transferência internacional | R-LLM-1..5 (TDD-003 §5.14), contrato, API não entrega dados desnecessários | Alto até contrato (OQ-LGPD-08) |
| T | Prompt injection leva o bot a chamar endpoints indevidos | Scopes mínimos, backend é dono das regras, sem endpoints de listagem | Médio |
| I | API consumida de forma insegura pelo bot (confia em respostas sem validar) | Contrato OpenAPI e contract tests | Médio (API10) |

## 5. Mapeamento OWASP API Security Top 10 (2023)

| Item | Onde se aplica | Controles principais |
|---|---|---|
| API1 Broken Object Level Authorization | Todas as rotas com ID | TenantScope na consulta, RLS, 404, NT-01..03 |
| API2 Broken Authentication | Login, token OAuth | Argon2id, TOTP, bloqueio, JWT curto |
| API3 Broken Object Property Level Authorization | DTOs, mass assignment, agregados | Allowlist de saída por papel, `extra=forbid` |
| API4 Unrestricted Resource Consumption | Argon2id, exportações, uploads | Rate limit, quotas, tamanho máximo |
| API5 Broken Function Level Authorization | `/admin`, `/company`, `/integrations` | Policy por ação, roteadores separados |
| API6 Unrestricted Access to Sensitive Business Flows | Exportação DSR, consultas de agregado, `resolve` | Quotas, snapshots, sem filtros livres |
| API7 Server Side Request Forgery | Lookup CNPJ | URL fixa, allowlist de saída |
| API8 Security Misconfiguration | Traefik, headers, CORS, erros | CSP, HSTS, sem stack trace, Problem Details |
| API9 Improper Inventory Management | Versões `/v1`, sandbox vs produção | OpenAPI como fonte, clients por ambiente, sandbox só com sintéticos |
| API10 Unsafe Consumption of APIs | Provedor CNPJ, bot como consumidor, WhatsApp | Validação de respostas externas, timeouts |

## 6. Capítulos do OWASP ASVS 5.0 relevantes (nível alvo 2)
Encoding and Sanitization, Validation and Business Logic, Web Frontend Security, API and Web Service, File Handling, Authentication, Session Management, Authorization, Self-contained Tokens, OAuth and OIDC, Cryptography, Secure Communication, Configuration, Data Protection, Secure Coding and Architecture, Security Logging and Error Handling. (Rastreio requisito-a-requisito será feito na fase de hardening, sem inventar numeração aqui.)

## 7. Riscos residuais principais
1. Host compartilhado (TB4), Alto: depende de host dedicado/KMS (OQ-LGPD-15, OQ-INF-05).
2. Reidentificação por agregados em empresas pequenas, Médio.
3. LLM do bot (TB7), Alto até contrato.
4. TOTP suscetível a phishing em tempo real, Médio (WebAuthn em V2).
5. Disponibilidade em 1 vCPU, Médio.
