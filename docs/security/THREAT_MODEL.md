# Modelo de Ameaças do INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW · Data: 2026-12-11 |
| Método | STRIDE por fronteira de confiança, mapeamento OWASP API Security Top 10 (2023) e capítulos do OWASP ASVS 5.0 (citados por nome, sem números de requisito) |
| Escopo | Arquitetura de TDD-000 e TDD-003, superfícies por link do ADR-0011, gate do Termo de Compromisso do ADR-0012 e VM de VM_INVENTORY |
| Mudanças da 0.2.0 | Formulários web por link (participante e cadastro da empresa), CPF no cofre, empresa controladora com Termo de Compromisso, n ≥ 10 fixo, perfil assistencial desativado, TLS 1.3 e AES-256 em repouso |

## 1. Ativos

| ID | Ativo | Sensibilidade |
|---|---|---|
| AS-01 | Respostas de saúde (T0, T1, Epworth, medicações e texto livre de Q22), check-ins, experimentos | Crítica |
| AS-02 | Identidade do participante (CPF e telefone cifrados, HMAC) e mapeamento `participant_ref` | Crítica |
| AS-03 | Eventos de segurança e encaminhamentos | Crítica |
| AS-04 | Chaves: KEK, `K_lookup`, `K_totp`, `K_audit`, chave JWT, senhas de DB | Crítica |
| AS-05 | Credencial do client do bot | Alta |
| AS-06 | Sessões e credenciais de usuários do painel | Alta |
| AS-07 | Eventos de consentimento e trilha de auditoria (integridade) | Alta |
| AS-08 | Indicadores agregados (confidencialidade de indivíduos) | Alta |
| AS-09 | Backups | Crítica |
| AS-10 | Dados da empresa e contatos | Média |
| AS-11 | Disponibilidade do serviço (jornada diária) | Média |
| AS-12 | Tokens de convite, de cadastro e de formulário, e sessões do participante | Alta |
| AS-13 | Termo de Compromisso (versões, assinaturas, estados) e eventos de acesso (integridade) | Alta |
| AS-14 | Rascunhos no servidor (T0, T1 e cadastro da empresa) | Alta |

## 2. Atores de ameaça

| Ator | Motivação | Capacidade |
|---|---|---|
| Atacante externo oportunista | Credenciais, ransomware, mineração | Varredura, credential stuffing, exploits públicos |
| Gestor ou usuário da empresa controladora, curioso ou mal-intencionado | Saber quem tem problema de sono ou de humor e quem participa, ou usar indicadores para avaliar desempenho | Acesso legítimo ao painel agregado, conhecimento do quadro de pessoal, distribuição dos convites e pressão sobre a operadora por canais informais |
| Colega ou familiar com acesso ao link | Ver ou preencher dados de outra pessoa | Recebe link encaminhado, vê a tela ou o histórico do navegador |
| Usuário de outra empresa (tenant) | Dados de concorrente | Sessão válida em outro tenant |
| Insider INTEGRA (Admin/Ops) | Curiosidade, venda de dados | Acesso privilegiado |
| Profissional assistencial | Acesso além do caso | Perfil desativado no MVP (CONF-27). Volta a ser ator se for ativado |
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

Na versão 0.2.0, o nó "Navegador" de TB2 representa também o navegador do participante (`/api/v1/participant/*`) e o do responsável pelo cadastro da empresa (`/api/v1/onboarding/company/*`). As duas superfícies entram pelo mesmo Traefik, com TLS 1.3, e por isso não criam fronteira nova no diagrama. Suas ameaças estão em TB2-L. O TLS 1.3 vale para TB1, TB2 e TB5, e o AES-256 em repouso vale para o volume de TB3 e os backups de TB5 (OQ-INF-07).

## 4. STRIDE por fronteira

### TB1: Bot ↔ API
| STRIDE | Ameaça | Controles | API Top 10 | Residual |
|---|---|---|---|---|
| S | Credencial do bot vazada/reutilizada | Client credentials, segredo Argon2id, JWT 10 min, rotação 90 d, allowlist IP opcional | API2 | Médio |
| T | Replay/duplicação de respostas | Idempotency-Key + hash do corpo, TLS | API6 | Baixo |
| R | Bot nega ter registrado revogação (SAIR) ou pausa | `evidence_ref` do provedor, auditoria com client_id. Desde a 0.2.0 o bot não grava consentimento nem respostas do T0 e T1 | — | Baixo |
| I | Enumeração de telefones via `resolve` e BOLA por `participant_ref` | Respostas indistinguíveis, rate limit, `participant_ref` opaco e verificado contra matrícula ativa | API1, API3 | Baixo |
| I | Respostas excessivas (dados além do necessário) | DTOs mínimos por rota. Nenhuma rota devolve CPF | API3 | Baixo |
| S/I | Bot pede `form-links` para participante alheio e repassa a URL | Scope `wa.forms.links`, `participant_ref` com matrícula ativa, link de uso único com 24 h, auditoria por client_id | API1 | Baixo |
| D | Inundação de requisições | Rate limit por client e rota, tamanho de payload, paginação | API4 | Médio (1 vCPU) |
| E | Bot chama rotas admin | Audience e scopes, roteadores separados | API5 | Baixo |
| — | Fluxo de negócio abusado (geração de links em massa, exportações repetidas) | Quotas por participante e por dia | API6 | Baixo |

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
| I | Reidentificação por agregados | ADR-0009 com n ≥ 10 fixo, snapshots, sem filtros livres, recorte com n < 10 bloqueado (422 `aggregate_scope_blocked`) e auditado | API3, API6 | Médio |
| E | Empresa usa o painel sem Termo de Compromisso vigente ou depois de suspensão | Gate em toda rota de `/company/*` (403 `commitment_required`, evento `panel_access_blocked`), verificado a cada requisição e não só no login | API5 | Baixo |
| E | Empresa obtém dado individual por pedido informal à operadora | Recusa obrigatória, registro `individual_access_attempted`, relatório ao DPO, sanção `individual_access_sanctioned` (PB-07) | — | Médio (controle organizacional) |
| I | XSS rouba dados da página | React sem `dangerouslySetInnerHTML`, CSP estrita, fontes self-hosted | API8 | Baixo |
| D | Exaustão por Argon2id | Limite de concorrência de verificação, rate limit por IP | API4 | Médio |
| E | Função administrativa sem checagem | Policy Engine por ação e testes de função | API5 | Baixo |
| — | SSRF no lookup de CNPJ | URL fixa do provedor, sem URL do usuário, timeout, allowlist de saída | API7, API10 | Baixo |

### TB2-L: Navegador ↔ API (superfícies por link, ADR-0011)
Vale para `/api/v1/participant/*` e `/api/v1/onboarding/company/*`. Os controles marcados como proposta ainda precisam constar do ADR-0011 ou do OpenAPI.

| STRIDE | Ameaça | Controles | API Top 10 | Residual |
|---|---|---|---|---|
| S | **Link encaminhado ou publicado** (grupo de mensagens, mural): terceiro abre o Termo ou o T0 em nome de outra pessoa | Convite individual, token de 256 bits com só o hash no banco, prazo curto, uso restrito à finalidade, sessão de até 2 h. Depois do aceite, a retomada exige o CPF. Nenhum dado de saúde é exibido antes da confirmação. Revogação de convites em lote pelo admin | API2, API6 | Médio (o primeiro acesso a um convite não usado continua possível a quem tiver o link) |
| S | Link de T1 ou de retomada reutilizado | Uso único, 24 h, invalidado na troca por sessão | API2 | Baixo |
| I | **Enumeração de CPF na retomada** (descobrir quem participa) | Resposta idêntica para CPF inexistente e incorreto, limite de tentativas por link e por IP, atraso progressivo, CPF nunca em log, alerta de volume (RS-12) | API2, API6 | Baixo |
| I | **Token em log**, em `Referer` ou no histórico do navegador | Proposta: token no fragmento da URL (`#`), que não chega ao servidor, enviado no corpo de `POST /participant/sessions`. `Referrer-Policy: no-referrer`. Logs do Traefik e da aplicação sem query string. Teste automatizado de varredura de logs | API8 | Baixo |
| T | Empresa arbitrária montada por parâmetros da URL (PROT-V2-05) | Dados da empresa e da campanha vêm do servidor, pelo token | API3 | Baixo |
| T | CSRF nas escritas do participante | Cookie `__Host-` com SameSite=Strict, token CSRF, verificação de `Origin`, `Idempotency-Key` | — | Baixo |
| T | Mass assignment (setor, campanha, versão do catálogo) | Setor vem do convite, `extra=forbid`, 409 `catalog_version_mismatch` | API3 | Baixo |
| T | Upload malicioso no cadastro (logo SVG ou poliglota) | Assinatura PNG, proporção 1:1, mínimo 512×512, tamanho, recodificação, storage privado, `nosniff` | API8 | Baixo |
| I | Rascunho de saúde no navegador (PROT-D-01) | Rascunho só no servidor, `expires_at` de 3 dias, nada em `localStorage` ou `sessionStorage` | — | Baixo |
| I | Comprovante expõe o CPF | CPF mascarado (`***.999.999-**`) e gerado pelo servidor | API3 | Baixo |
| R | Titular nega o aceite | Eventos append-only com versão e hash, etapas visualizadas, comprovante com hash | — | Baixo |
| D | Abuso da troca de token e da confirmação de CPF | Rate limit por IP e por link, 429 | API4 | Médio (1 vCPU) |
| E | Sessão do participante acessa outra finalidade ou outro participante | Sessão vinculada à finalidade e ao participante, 404 fora do escopo | API1, API5 | Baixo |
| — | Faixa "Menos de 18 anos" grava respostas | Encerramento do formulário sem gravação (proposta de CONF-26) | — | Baixo |

### TB3: API ↔ DB
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| S | Uso de credencial do owner em runtime | Papéis separados, owner só em migrations | Baixo |
| T | SQL injection | ORM/consultas parametrizadas, sem SQL dinâmico | Baixo |
| T | Adulteração de auditoria/consentimento | INSERT-only, trigger, hash-chain com âncora externa | Baixo |
| I | `integra_app` lê cofre (CPF, telefone) | Grants: só `integra_identity`. AES-256-GCM por campo | Baixo |
| I | Cópia do volume do banco | AES-256 em repouso no volume (OQ-INF-07) | Médio até a implantação |
| T | Adulteração de assinatura do Termo de Compromisso ou de evento de acesso | INSERT-only, trigger, hash-chain | Baixo |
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
| E | Admin lê respostas sensíveis | Matriz: negado por padrão, microdados só com autorização | Baixo |
| E | Assistencial além do caso | Perfil desativado por feature flag (CONF-27). Se ativado: grants por caso, expiração, quebra de vidro alertada | Baixo |
| E | Admin ativa campanha sem compromisso vigente | Ativação verifica o compromisso na mesma transação, com step-up e auditoria | Baixo |
| I | Operador lê dados via `psql` em produção | Acesso ao DB só por runbook, sessão registrada, chave do cofre fora do DB | Médio |
| R | Ação sem trilha | Auditoria obrigatória por caso de uso | Baixo |

### TB7: Bot ↔ LLM (fora da plataforma, responsabilidade compartilhada)
| STRIDE | Ameaça | Controles | Residual |
|---|---|---|---|
| I | Envio de saúde ou identificadores ao provedor e transferência internacional | R-LLM-1 a R-LLM-5 (TDD-003 §5.14), só o texto necessário e sem dado identificável (D13), contrato, API não entrega dados desnecessários | Alto até contrato (OQ-LGPD-08) |
| — | Bot se apresenta como serviço de emergência ou diagnostica | Mensagens aprovadas, protocolo de autolesão com CVV 188 e SAMU 192, proibições da US8.2 testadas no contrato com o 2º dev | Médio |
| T | Prompt injection leva o bot a chamar endpoints indevidos | Scopes mínimos, backend é dono das regras, sem endpoints de listagem | Médio |
| I | API consumida de forma insegura pelo bot (confia em respostas sem validar) | Contrato OpenAPI e contract tests | Médio (API10) |

## 5. Mapeamento OWASP API Security Top 10 (2023)

| Item | Onde se aplica | Controles principais |
|---|---|---|
| API1 Broken Object Level Authorization | Todas as rotas com ID, sessões do participante | TenantScope na consulta, RLS, 404, NT-01 a NT-03 |
| API2 Broken Authentication | Login, token OAuth, troca de token de link, retomada por CPF | Argon2id, TOTP, bloqueio, JWT curto, token de 256 bits com hash, limite de tentativas |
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
1. Host compartilhado (TB4), Alto: depende de host dedicado ou KMS (OQ-LGPD-15, OQ-INF-05).
2. Reidentificação por agregados em empresas pequenas, Médio, mitigada pelo n ≥ 10 fixo.
3. LLM do bot (TB7), Alto até contrato.
4. Pressão da empresa controladora por acesso individual, Médio: depende de controle organizacional e do Termo de Compromisso (PB-07).
5. Link de convite encaminhado antes do primeiro uso (TB2-L), Médio.
6. TOTP suscetível a phishing em tempo real, Médio (WebAuthn em versão futura).
7. Disponibilidade em 1 vCPU, Médio.
8. AES-256 em repouso ainda não implantado na VM (OQ-INF-07), Médio até a implantação.
