# Questões em Aberto

Versão 0.1.0 · IN_REVIEW · 2026-12-07. **Bloqueia** = impede aprovação do TDD/fase indicada. Não bloqueadoras seguem com a hipótese registrada.

| ID | Questão | Hipótese de trabalho | Responsável | Impacto | Bloqueia |
|---|---|---|---|---|---|
| OQ-LGPD-01 | Quem é controlador (INTEGRA, empresa contratante, ambos/conjunto) e quem é operador (desenvolvedora, provedor WhatsApp, provedor de IA, hospedagem)? | INTEGRA controlador; empresa co-controladora apenas dos dados de convite; fornecedores operadores | Jurídico/DPO | Avisos, contratos, ROPA | TDD-003 APPROVED |
| OQ-LGPD-02 | Base legal para dados de saúde (art. 11): consentimento específico ou outra hipótese? | Consentimento específico e destacado (art. 11, I), sem inferir de vínculo empregatício | Jurídico/DPO | Fluxo de consentimento e revogação | TDD-003 |
| OQ-LGPD-03 | CPF é necessário? Para quê? | Não coletar no MVP | Jurídico + Produto | Modelo Identity | TDD-001/003 |
| OQ-LGPD-04 | Prazos de retenção por categoria (respostas, identidade, consentimento, auditoria, logs, backups) | Ver proposta em `docs/privacy/RETENTION_AND_DELETION.md` | Jurídico/DPO | Jobs de expurgo/anonimização | Implementação de retenção |
| OQ-LGPD-05 | Participação de menores de 18 anos (aprendizes)? | Inelegíveis no MVP | Jurídico | Elegibilidade | TDD-003 |
| OQ-LGPD-06 | Guardar IP/user-agent em aceites? Por quanto tempo? | Não guardar por padrão | Jurídico | Esquema de aceites | Não |
| OQ-LGPD-07 | Revogação: eliminar, anonimizar ou bloquear dados já coletados? | Interromper novas coletas imediatamente; eliminação/anonimização conforme decisão | Jurídico/DPO | Caso de uso withdraw | TDD-002/003 |
| OQ-LGPD-08 | Uso de LLM: quais dados podem ir ao provedor de IA? Contrato/DPA? Transferência internacional? | Nenhum dado de saúde ou identificador ao LLM; bot usa apenas mensagens aprovadas | Jurídico + TI + 2º dev | Contrato WhatsApp/IA | TDD-002 |
| OQ-LGPD-09 | Exportação/portabilidade: formato e canal seguro | JSON por canal autenticado web, link temporário | Jurídico | DSR | Não |
| OQ-SCI-01 | Versão brasileira validada da Epworth: texto, instruções, licença (Mapi Research Trust/autor), faixas de interpretação | Bloquear itens ESS até aprovação | Responsável científico + Jurídico | Catálogo Assessments | Seed de catálogo |
| OQ-SCI-02 | Catálogo final do Scan (15+6 dimensões) e T1 | Usar SQL como rascunho | Responsável científico | Catálogo | Seed |
| OQ-SCI-03 | Manter diagnóstico prévio, medicações, gênero? | Excluir | Científico + Jurídico | Minimização | Seed |
| OQ-SCI-04 | Regras de segurança/encaminhamento (gatilhos, gravidade, mensagens aprovadas) | Q27/Q28 + sonolência ao dirigir como gatilhos candidatos | Científico + assistencial | Safety | TDD Safety |
| OQ-SCI-05 | Quantidade mínima de registros para exibir associações (US6.1) | ≥ 7 noites válidas | Científico | Insights | Não |
| OQ-SCI-06 | Catálogo de check-ins (itens, cadência, rotação) | Escopo §6.2 | Científico | Check-ins | Seed |
| OQ-PRIV-01 | Limiar mínimo de agregação e política de supressão complementar | k configurável, default 10; filtros de setor só se cada célula ≥ k | Governança/Privacidade | Insights | Painel empresa |
| OQ-PROD-01 | Participante usa canal web além do WhatsApp? Autenticação do participante na web (link mágico/OTP via WhatsApp)? | Web do participante fora do MVP inicial; diagnóstico via WhatsApp | Produto | Frontend | Não |
| OQ-PROD-02 | Quem cadastra participantes (upload de lista pela empresa, convite por link, autoinscrição)? | Empresa fornece lista mínima (telefone) por canal seguro; convite pelo bot | Produto + Jurídico | Identity | TDD-003 |
| OQ-PROD-03 | Duração do ciclo e calendário do piloto | 30 dias | Gestão INTEGRA | Campaigns | Não |
| OQ-PROD-04 | Mesma pessoa em duas empresas/ciclos? | Identidade por tenant (sem correlação global) | Produto + Jurídico | Unicidade | TDD-001 |
| OQ-PROD-05 | Provedor de identidade para usuários administrativos (OIDC gerenciado vs auth própria) | Auth própria mínima (Argon2id + TOTP) no MVP, com porta para OIDC | TI | Identity | TDD-003 |
| OQ-WA-01 | Plataforma WhatsApp (Cloud API Meta, BSP) e onde roda o bot | Bot hospedado pelo 2º dev, consome API via HTTPS | 2º dev + TI | Contrato | TDD-002 |
| OQ-WA-02 | Notificações backend→bot: polling ou webhook assinado no MVP? | Polling controlado no MVP; webhook/outbox na fase seguinte | Arquitetura + 2º dev | Contrato | TDD-002 |
| OQ-WA-03 | Mapeamento de comandos ("sair", "pausar") e templates aprovados | Bot interpreta e chama endpoints; backend é dono do efeito | Produto + 2º dev | Contrato | Não |
| OQ-INF-01 | Rotação da senha root que circulou em texto e desativação de login por senha | Executar após confirmação do responsável | Responsável da VM | Segurança | Deploy |
| OQ-INF-02 | Política de acesso à VM (usuários, sudo, chaves por pessoa) | Usuário `integra-ops` com chave | Responsável da VM | Operação | Deploy |
| OQ-INF-03 | Versão do PostgreSQL | 18 (imagem já presente na VM) | TI | Migrations | Não |
| OQ-INF-04 | Orquestrar via Easypanel ou stack Compose/Swarm própria versionada no Git? | Stack versionada no repositório, publicada pelo Traefik existente | TI | Deploy | Deploy |
| OQ-INF-05 | Capacidade (1 vCPU/3,8 GiB compartilhados) e host dedicado para produção | Suficiente para piloto ≤ 500 participantes; reavaliar | Gestão + TI | Custo | Produção |
| OQ-INF-06 | Domínio/subdomínios e TLS (api., app.) | Subdomínios do domínio INTEGRA via Traefik/Let's Encrypt | Gestão | Deploy | Deploy |
| OQ-GOV-01 | Nomes de revisores/aprovadores (Tech Lead, DPO, responsável científico) | TBD | Gestão INTEGRA | Status APPROVED | Todos os TDDs |
| OQ-LGPD-10 | Lista e granularidade das finalidades de consentimento (§5.5) | 6 finalidades; `research.secondary` e `assist.contact` opcionais | DPO/Jurídico | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-LGPD-11 | Agregados publicados com k/supressão são dados anonimizados? | Tratar como "protegidos" (não anonimizados) até avaliação | DPO | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-LGPD-12 | Base legal e vínculo do profissional assistencial (INTEGRA × empresa/SESMT) | Profissional vinculado à INTEGRA, nunca à empresa; contato só com `assist.contact` | Jurídico + Científico | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-LGPD-13 | Manter lista de supressão (HMAC do telefone) após recusa/eliminação? | Sim, mínima, para não reabordar | Jurídico | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-LGPD-14 | Canal do encarregado, prazos internos de DSR, verificação de identidade | Posse do número; prazos de DATA_SUBJECT_REQUESTS | DPO | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-LGPD-15 | Aceitar host compartilhado para dados reais no piloto; contratos com provedor de VM/backup; localização/transferência internacional | Aceitável só com hardening VM-01/02 concluído e RIPD | DPO + Gestão | LGPD/Segurança (origem TDD-003 §18) | Dados reais |
| OQ-LGPD-16 | Critérios e responsável pela comunicação de incidente à ANPD/titulares | Avaliação jurídica caso a caso | Jurídico/DPO | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-LGPD-17 | Coletar apelido/nome de tratamento do participante? | Opcional, informado pelo titular, no cofre | Produto + DPO | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-SEC-01 | MFA obrigatório para usuários Empresa? | Sim | Gestão | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-SEC-02 | Custodiantes da KEK/chave de restore e procedimento de recuperação | 2 custodiantes, envelopes `age` offline | Gestão + TI | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-SEC-03 | Restrição de rede do bot (allowlist IP/mTLS) | Allowlist se o 2º dev tiver IP fixo | TI + 2º dev | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-SEC-04 | Papéis de resposta a incidente (comandante, contato DPO, comunicação) | Ver INCIDENT_RESPONSE | Gestão | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-SEC-05 | Destino de backup (provedor, região), cifragem de disco da VM | Object storage externo cifrado; disco da VM a confirmar | TI | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-SEC-06 | Onde ancorar o hash-cabeça diário da auditoria | Mesmo destino externo do backup, credencial distinta | TI | LGPD/Segurança (origem TDD-003 §18) | Não |
| OQ-WA-10 | Participante retirado pode voltar? Mesmo `participant_ref` ou novo? | Novo convite e novo ref; resolve = `NOT_RESOLVED` até lá | Produto + Jurídico | Integração WhatsApp (origem TDD-002) | Não |
| OQ-WA-11 | Scope dedicado `wa.events.read` (ADR-0004 não lista) | Usar `wa.participants.read` no MVP | Arquitetura | Integração WhatsApp (origem TDD-002) | Não |
| OQ-WA-12 | Base legal do registro de interações antes do consentimento | Registro operacional sem dado de saúde, permitido | Jurídico/DPO | Integração WhatsApp (origem TDD-002) | Não |
| OQ-WA-13 | Sinal de segurança relatado antes do consentimento | 403; bot exibe mensagem estática aprovada de orientação geral sem registrar | Científico + Jurídico | Integração WhatsApp (origem TDD-002) | safety |
| OQ-WA-14 | Janela de aceitação do check-in matinal (até quando vale a `data_referencia` da noite) | Até 23:59 local do dia seguinte à noite avaliada | Científico + Produto | Integração WhatsApp (origem TDD-002) | Seed check-in |
| OQ-WA-15 | Retenção da outbox para polling e das chaves de idempotência | 7 dias / 24 h | Arquitetura + DPO | Integração WhatsApp (origem TDD-002) | Não |
| OQ-WA-16 | Limites de taxa definitivos e sandbox hospedado (quem mantém, URL) | 20 rps/burst 40; sandbox no mesmo Traefik | TI + 2º dev | Integração WhatsApp (origem TDD-002) | Handoff M2 |
| OQ-WA-17 | Canal de DSR para ex-participante sem `participant_ref` (caminho do contrato já alinhado em 2026-12-07) | E-mail do encarregado | DPO | Integração WhatsApp (origem TDD-002) | Não |
| OQ-DB-01 | Aprovar papéis adicionais `integra_identity`, `integra_safety`, `integra_backup` além dos 3 do ADR-0003 | Sim; ADR-0003 atualizado | Tech Lead | Banco de dados (origem TDD-001) | 0001 |
| OQ-DB-02 | Telefone com matrícula ativa em > 1 tenant: como resolver? | Função retorna "não resolvido" (indistinguível de inexistente) e audita; depende OQ-PROD-04 | Produto + Jurídico | Banco de dados (origem TDD-001) | 0005 |
| OQ-DB-03 | UUIDv7 em IDs internos diverge de "UUID aleatório" (TDD-000 §4.6) | v7 interno, v4 exposto/identidade | Tech Lead | Banco de dados (origem TDD-001) | Não |
| OQ-DB-04 | Casos de uso que exigem escopo `platform` (leitura cross-tenant) | só `org.company`, `campaign.campaign`, outbox, auditoria | Tech Lead + DPO | Banco de dados (origem TDD-001) | TDD-003 |
| OQ-DB-05 | "Mito" é nível de evidência ou formato de conteúdo? (CA-4.1.3 × SQL-A10) | `evidence_level` ∈ {EVIDENCE, HYPOTHESIS, NOT_YET_KNOWN}; "Mito × Evidência" = `content_item.kind = MYTH_FACT` | Científico | Banco de dados (origem TDD-001) | Seed de conteúdo |
| OQ-DB-06 | Soma dos setores: igual ao total (protótipo) ou ≤ total (SQL)? | ≤ no rascunho, = no envio final | Produto | Banco de dados (origem TDD-001) | Não |
| OQ-DB-07 | Retenção técnica: idempotência e outbox consumida | 24 h / 30 dias | Tech Lead + DPO | Banco de dados (origem TDD-001) | Não |
| OQ-DB-08 | Setor do participante para agregados quando muda no ciclo | setor congelado na matrícula | Produto + Privacidade | Banco de dados (origem TDD-001) | Insights |
| OQ-DB-09 | Guardar `n` exato no agregado (sem grant para empresa) para auditoria do cálculo? | Sim, sem grant para `integra_readonly_agg` | Privacidade | Banco de dados (origem TDD-001) | Não |
| OQ-DB-10 | Manter campos de texto livre (Q25_OUTROS, comentários de experimento)? | Manter com limite de 500 caracteres, fora de agregados/LLM | Científico + Jurídico | Banco de dados (origem TDD-001) | Seed |
| OQ-DB-11 | Destino externo do backup e custódia das chaves (age, KEK, HMAC) | bucket externo cifrado; chaves com 2 custodiantes | TI + Gestão | Banco de dados (origem TDD-001) | Produção |
