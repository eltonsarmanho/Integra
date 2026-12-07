# Resposta a Incidentes de Segurança — INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Escopo | Incidentes de segurança da informação e com dados pessoais na plataforma, no bot (interface) e na VM |
| Pendências | Nomes e contatos dos papéis (OQ-SEC-04, OQ-GOV-01); critérios de comunicação (OQ-LGPD-16) |

> A comunicação à ANPD e aos titulares (LGPD art. 48) ocorre **conforme avaliação jurídica** do controlador/DPO. A engenharia fornece fatos, não decide sobre comunicação.

## 1. Papéis

| Papel | Responsabilidade | Titular (TBD) |
|---|---|---|
| Comandante do incidente (IC) | Coordena, decide contenção técnica, mantém linha do tempo | Tech Lead |
| Engenharia/Operação | Investigação, contenção, erradicação, recuperação | Dev plataforma |
| Encarregado (DPO) | Avalia risco aos titulares; recomenda comunicação | DPO |
| Jurídico/Controlador | Decide comunicação à ANPD/titulares/empresa | Gestão INTEGRA + Jurídico |
| Comunicação | Mensagens aprovadas a titulares/empresa | Gestão INTEGRA |
| Dev WhatsApp | Contenção no bot (rotação, pausa) | 2º dev |
| Responsável pela VM/host | Ações no host compartilhado | Responsável VM |

## 2. Severidade

| Sev. | Critério | Exemplos | Acionamento |
|---|---|---|---|
| SEV-1 | Exposição confirmada ou provável de dado sensível/identidade; comprometimento de chave ou host | Dump exposto, KEK vazada, BOLA explorado | Imediato, 24×7; DPO em ≤ 1 h |
| SEV-2 | Vulnerabilidade explorável sem evidência de exploração; credencial de serviço vazada | BOLA achado em teste; segredo do bot em repositório | ≤ 4 h; DPO em ≤ 24 h |
| SEV-3 | Falha de controle sem exposição | Backup falhou; log com campo indevido sem PII | Próximo dia útil |

## 3. Fases

| Fase | Ações | Saída |
|---|---|---|
| 1. Detecção/triagem | Fonte (alerta, relato, terceiro); confirmar; classificar severidade; abrir registro `INC-AAAA-NNN`; nomear IC | Registro com linha do tempo |
| 2. Contenção | Ações do playbook; preferir medidas reversíveis; não apagar evidências | Ameaça contida |
| 3. Preservação de evidências | Snapshot do volume/VM quando possível; cópia de logs, auditoria e hash-cabeça; hashes SHA-256 das cópias; cadeia de custódia (quem, quando, onde); armazenamento cifrado com acesso restrito; **não** copiar dados pessoais além do necessário | Pacote de evidências |
| 4. Avaliação de impacto | Quais titulares/categorias, volume, se dados estavam cifrados (e se chaves foram expostas), tenants afetados, probabilidade de dano | Relatório técnico ao DPO |
| 5. Comunicação | DPO/jurídico decidem sobre ANPD, titulares e empresa contratante, prazos e conteúdo (OQ-LGPD-16); engenharia fornece: descrição, dados afetados, medidas técnicas, riscos, medidas de mitigação (insumos do art. 48, §1º) | Decisão registrada |
| 6. Erradicação/recuperação | Corrigir causa; rotacionar segredos; restaurar de backup íntegro (reaplicar ledger de eliminação); monitoramento reforçado | Serviço restabelecido |
| 7. Pós-incidente | Revisão sem culpados em ≤ 5 dias úteis; ações corretivas com dono/prazo; atualizar THREAT_MODEL, RIPD e testes | Relatório final |

## 4. Playbooks

### PB-01 — Credencial do bot vazada
1. Revogar o client no painel (step-up) → emissão de tokens cessa; tokens emitidos expiram em ≤ 10 min (opcional: rotacionar chave JWT para invalidar imediatamente todos os tokens).
2. Criar novo client/segredo e entregar ao 2º dev por canal seguro; bot em modo de manutenção enquanto isso.
3. Auditar chamadas do client comprometido desde a última rotação: volume por rota, `resolve` em massa, leituras atípicas.
4. Se houve leitura de dados: tratar como SEV-1 (avaliação do DPO).
5. Causa raiz (repositório, log, máquina do dev) e secret scanning.

### PB-02 — Exposição do banco (dump, porta aberta, volume copiado)
1. Fechar a exposição (firewall, remover publicação, revogar acesso ao destino).
2. Rotacionar senhas de DB.
3. Determinar se KEK/`K_lookup` estavam no mesmo artefato: **se não**, identidade permanece cifrada (registrar); **se sim**, SEV-1 com identidade exposta → rotacionar KEK e `K_lookup` (TDD-003 §5.6.4).
4. Preservar evidências; avaliar categorias (respostas pseudonimizadas continuam dados pessoais).
5. DPO/jurídico: comunicação.

### PB-03 — BOLA/IDOR encontrado
1. Se em produção: feature flag/desligar rota afetada ou bloquear no Traefik.
2. Consultar auditoria (eventos `allow` cruzando tenant, picos de 404/403) para saber se houve exploração.
3. Corrigir com teste negativo primeiro (RED → GREEN); adicionar à suíte NT.
4. Sem exploração: SEV-2 e registro. Com exploração: SEV-1.

### PB-04 — Backup perdido ou acessado indevidamente
1. Identificar quais backups (datas) e o destino; revogar credenciais do destino.
2. Confirmar cifragem `age` e se a chave privada de restore está sob custódia (não exposta).
3. Se a chave de restore também foi exposta: SEV-1; rotacionar a chave de backup e avaliar exposição (cofre continua protegido pela KEK, que não está no backup).
4. Registrar e comunicar conforme avaliação jurídica.

### PB-05 — VM comprometida (inclui via projeto co-hospedado)
1. Isolar: firewall de entrada/saída do provedor; parar a stack `integra` se houver suspeita de acesso a volumes/secrets.
2. Snapshot da VM para perícia antes de qualquer limpeza.
3. Considerar **todos** os segredos comprometidos: KEK, `K_lookup`, `K_totp`, `K_audit`, chave JWT, senhas de DB, client do bot.
4. Reconstruir em host limpo (preferencialmente dedicado) a partir de imagens versionadas e backup íntegro; rotacionar todos os segredos; recifrar cofre com nova KEK e recalcular HMAC.
5. Verificar cadeia de auditoria contra âncora externa.
6. Coordenar com responsável pela VM e donos dos outros projetos.
7. SEV-1: DPO/jurídico.

### PB-06 — Acesso assistencial/administrativo indevido
1. Revogar grants e sessões do usuário; suspender conta.
2. Extrair da auditoria tudo o que foi lido.
3. DPO avalia; medidas disciplinares/contratuais fora do escopo técnico.

## 5. Registro mínimo do incidente
ID, datas (detecção, início estimado, contenção, encerramento), severidade, IC, sistemas, categorias e volume estimado de titulares, se cifrado, ações, evidências (hashes), decisão de comunicação (quem decidiu, quando), lições aprendidas. Sem dados pessoais no registro além do estritamente necessário.

## 6. Preparação
- Contatos dos papéis atualizados (OQ-SEC-04).
- Exercício de mesa semestral (PB-01 e PB-05).
- Runbooks de rotação de segredos testados em homologação.
- Alertas de TDD-003 §10 ativos antes de dados reais.
