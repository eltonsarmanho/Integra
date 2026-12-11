# Resposta a Incidentes de Segurança no INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW · Data: 2026-12-11 |
| Escopo | Incidentes de segurança da informação e com dados pessoais na plataforma, no bot (interface), nos formulários web e na VM. Inclui o descumprimento do Termo de Compromisso de Vedação de Acesso Individual |
| Papéis LGPD | Empresa contratante: controladora. Morpheus: operadora. DPO: o indicado pela controladora. Canal de privacidade da operadora: contato@morpheus.com.br (PRD 2.3 §6.1, D2) |
| Pendências | Nomes e contatos dos papéis (OQ-SEC-04, OQ-GOV-01). Critérios de comunicação e prazo interno de aviso da operadora à controladora (OQ-LGPD-16) |

> **Comunicação.** Pelo PRD 2.3 (D11), a comunicação de incidente à ANPD e aos titulares é feita **pela controladora, com apoio da operadora, em até 3 dias úteis** (Resolução CD/ANPD nº 15/2024 e LGPD art. 48). A contagem do prazo, os critérios de risco ou dano relevante e o conteúdo da comunicação são decisão da controladora com o seu jurídico e o seu DPO. A engenharia da operadora fornece fatos e não decide sobre comunicação.

## 1. Papéis

| Papel | Lado | Responsabilidade | Titular (TBD) |
|---|---|---|---|
| Comandante do incidente (IC) | Operadora | Coordena, decide a contenção técnica e mantém a linha do tempo | Tech Lead |
| Engenharia e Operação | Operadora | Investigação, contenção, erradicação, recuperação | Dev plataforma |
| Ponto focal de privacidade da operadora | Operadora | Avisa a controladora e o DPO dela, consolida os insumos do art. 48, §1º, e acompanha a comunicação | A definir |
| Encarregado (DPO) | Controladora | Avalia o risco aos titulares e recomenda a comunicação | DPO indicado no cadastro |
| Controladora e jurídico | Controladora | Decide e faz a comunicação à ANPD e aos titulares | Empresa contratante |
| Comunicação | Controladora, com apoio da operadora | Mensagens aprovadas aos titulares | A definir |
| Dev WhatsApp | Suboperador | Contenção no bot (rotação, pausa) | 2º dev |
| Responsável pela VM | Suboperador | Ações no host compartilhado | Responsável VM |

**Aviso da operadora à controladora [PROPOSTA, a validar no contrato]:** em até 24 h depois da confirmação de incidente que envolva dados pessoais, para que a controladora consiga cumprir o prazo de 3 dias úteis. Quando a própria controladora for a origem do incidente (PB-07), a operadora registra o fato e reporta ao DPO dela, e a decisão sobre a comunicação continua com a controladora (ver PB-07, passo 6).

## 2. Severidade

| Sev. | Critério | Exemplos | Acionamento |
|---|---|---|---|
| SEV-1 | Exposição confirmada ou provável de dado sensível ou de identidade (CPF, telefone). Comprometimento de chave ou do host. Acesso individual obtido pela empresa | Dump exposto, KEK vazada, BOLA explorado, gestor obteve resposta individual | Imediato, 24×7. DPO da controladora avisado em até 24 h |
| SEV-2 | Vulnerabilidade explorável sem evidência de exploração. Credencial de serviço vazada. Tentativa de acesso individual pela empresa sem sucesso | BOLA encontrado em teste, segredo do bot em repositório, `individual_access_attempted` | Até 4 h. Registro e relatório ao DPO |
| SEV-3 | Falha de controle sem exposição | Backup falhou, log com campo indevido sem PII | Próximo dia útil |

## 3. Fases

| Fase | Ações | Saída |
|---|---|---|
| 1. Detecção e triagem | Fonte (alerta, relato, terceiro, eventos de auditoria). Confirmar, classificar a severidade, abrir o registro `INC-AAAA-NNN` e nomear o IC | Registro com linha do tempo |
| 2. Contenção | Ações do playbook. Preferir medidas reversíveis. Não apagar evidências | Ameaça contida |
| 3. Preservação de evidências | Snapshot do volume ou da VM quando possível. Cópia de logs, auditoria e hash-cabeça. Hashes SHA-256 das cópias. Cadeia de custódia (quem, quando, onde). Armazenamento cifrado com acesso restrito. **Não** copiar dados pessoais além do necessário | Pacote de evidências |
| 4. Avaliação de impacto | Titulares e categorias afetados, volume, se os dados estavam cifrados e se as chaves foram expostas, tenants afetados, probabilidade de dano | Relatório técnico à controladora e ao DPO |
| 5. Comunicação | A operadora avisa a controladora (prazo proposto no §1). A controladora decide e comunica à ANPD e aos titulares em até 3 dias úteis. A engenharia fornece descrição, dados afetados, medidas técnicas, riscos e medidas de mitigação (insumos do art. 48, §1º) | Decisão registrada (quem decidiu e quando) |
| 6. Erradicação e recuperação | Corrigir a causa, rotacionar segredos, restaurar de backup íntegro (reaplicando o ledger de eliminação) e reforçar o monitoramento | Serviço restabelecido |
| 7. Pós-incidente | Revisão sem culpados em até 5 dias úteis. Ações corretivas com dono e prazo. Atualizar THREAT_MODEL, RIPD e testes | Relatório final |

## 4. Playbooks

### PB-01: Credencial do bot vazada
1. Revogar o client no painel (step-up). A emissão de tokens cessa e os tokens emitidos expiram em até 10 min. Opcionalmente, rotacionar a chave JWT para invalidar todos os tokens de imediato.
2. Criar novo client e segredo e entregá-los ao 2º dev por canal seguro. O bot fica em modo de manutenção enquanto isso.
3. Auditar as chamadas do client comprometido desde a última rotação: volume por rota, `resolve` em massa, `form-links` em massa, leituras atípicas.
4. Se houve leitura de dados, tratar como SEV-1.
5. Identificar a causa raiz (repositório, log, máquina do dev) e fazer secret scanning.

### PB-02: Exposição do banco (dump, porta aberta, volume copiado)
1. Fechar a exposição (firewall, remover publicação, revogar acesso ao destino).
2. Rotacionar as senhas de banco.
3. Verificar se KEK e `K_lookup` estavam no mesmo artefato. **Se não**, a identidade (CPF e telefone) permanece cifrada, e isso é registrado. **Se sim**, SEV-1 com identidade exposta: rotacionar KEK e `K_lookup` (TDD-003 §5.6.4).
4. Verificar se o volume estava cifrado com AES-256 em repouso (OQ-INF-07).
5. Preservar evidências e avaliar as categorias. Respostas pseudonimizadas continuam sendo dados pessoais.
6. Avisar a controladora para a decisão sobre comunicação.

### PB-03: BOLA ou IDOR encontrado
1. Em produção, desligar a rota afetada por feature flag ou bloqueá-la no Traefik.
2. Consultar a auditoria (eventos `allow` cruzando tenant, picos de 404 e 403) para saber se houve exploração.
3. Corrigir com teste negativo primeiro (RED → GREEN) e incluí-lo na suíte NT.
4. Sem exploração: SEV-2 e registro. Com exploração: SEV-1.

### PB-04: Backup perdido ou acessado indevidamente
1. Identificar os backups (datas) e o destino. Revogar as credenciais do destino.
2. Confirmar a cifragem `age` e se a chave privada de restore está sob custódia.
3. Se a chave de restore também foi exposta: SEV-1. Rotacionar a chave de backup e avaliar a exposição (o cofre continua protegido pela KEK, que não está no backup).
4. Registrar e avisar a controladora.

### PB-05: VM comprometida (inclusive por projeto co-hospedado)
1. Isolar: firewall de entrada e saída do provedor. Parar a stack `integra` se houver suspeita de acesso a volumes ou secrets.
2. Tirar snapshot da VM para perícia antes de qualquer limpeza.
3. Considerar **todos** os segredos comprometidos: KEK, `K_lookup`, `K_totp`, `K_audit`, chave JWT, senhas de banco, client do bot.
4. Reconstruir em host limpo (de preferência dedicado) a partir de imagens versionadas e backup íntegro. Rotacionar todos os segredos, recifrar o cofre com nova KEK e recalcular os HMAC.
5. Verificar a cadeia de auditoria contra a âncora externa.
6. Coordenar com o responsável pela VM e com os donos dos outros projetos.
7. SEV-1: avisar a controladora.

### PB-06: Acesso administrativo indevido
1. Revogar grants e sessões do usuário e suspender a conta.
2. Extrair da auditoria tudo o que foi lido.
3. Avisar a controladora. Medidas disciplinares ou contratuais estão fora do escopo técnico.

### PB-07: Descumprimento do Termo de Compromisso (acesso individual pela empresa)
Origem: ADR-0012 e PRD 2.3 §6.4 (cláusulas 4, 6 e 7). O descumprimento é tratado como incidente de segurança.
1. **Tentativa recusada** (pedido por e-mail, telefone, reunião ou painel): recusar, registrar `individual_access_attempted` com canal, data, perfil e campanha, sem dados do participante, e classificar como SEV-2.
2. Incluir a tentativa no relatório de auditoria ao DPO da controladora (cláusula 6).
3. **Tentativa reiterada ou acesso obtido** (por exemplo, recorte forçado, exportação indevida, dado individual entregue por engano): classificar como SEV-1 e conter (suspender sessões dos usuários envolvidos).
4. A suspensão do compromisso pelo admin (step-up) gera `individual_access_sanctioned` e bloqueia o painel na hora (403 `commitment_required`, `panel_access_blocked`). A rescisão da campanha segue a cláusula 7.
5. Preservar evidências: eventos de acesso, `aggregate_scope_blocked` relacionados e cadeia de auditoria.
6. Como a controladora é a própria origem, a decisão sobre comunicação à ANPD e aos titulares continua sendo dela. A operadora registra que avisou o DPO e quando. Se houver omissão, o encaminhamento cabe ao jurídico da operadora [a validar, OQ-LGPD-16].

### PB-08: Convites ou links expostos em massa
Exemplo: a empresa publica o lote de convites em canal aberto, ou um link aparece em log ou em ferramenta de terceiros.
1. Revogar os convites ou links afetados (estado `REVOKED`) e encerrar as sessões abertas com eles.
2. Verificar na auditoria quais convites foram usados depois da exposição e se houve aceite ou preenchimento por terceiro (tentativas de retomada com CPF incorreto, horários e IPs atípicos).
3. Emitir novos convites pelo canal correto.
4. Se o token apareceu em log, expurgar o log e corrigir a sanitização (THREAT_MODEL TB2-L).
5. Sem uso indevido: SEV-2. Com dados de titular expostos: SEV-1 e aviso à controladora.

## 5. Situações que não são incidente de segurança
- Mensagem de autolesão ou ideação suicida é tratada pelo protocolo de segurança (US8.1): acolhimento, indicação do CVV (188), do SAMU (192) e do contato com a equipe de saúde. O sistema **nunca** se apresenta como serviço de emergência. O registro segue o módulo Safety, sem texto da mensagem.
- Recorte bloqueado por n < 10 (`aggregate_scope_blocked`) isolado é controle funcionando. Vira incidente apenas quando repetido de forma sistemática (sinal de tentativa de reidentificação) e então segue o PB-07.

## 6. Registro mínimo do incidente
ID, datas (detecção, início estimado, contenção, aviso à controladora, comunicação à ANPD, encerramento), severidade, IC, sistemas, categorias e volume estimado de titulares, se os dados estavam cifrados, ações, evidências (hashes), decisão de comunicação (quem decidiu e quando) e lições aprendidas. Sem dados pessoais no registro além do estritamente necessário.

## 7. Preparação
- Contatos dos papéis atualizados, incluindo o DPO de cada controladora (OQ-SEC-04).
- Exercício de mesa semestral (PB-01, PB-05 e PB-07).
- Runbooks de rotação de segredos testados em homologação.
- Alertas de TDD-003 §10 ativos antes de dados reais, incluindo picos de `aggregate_scope_blocked`, de tentativas de retomada por CPF e de geração de `form-links`.
