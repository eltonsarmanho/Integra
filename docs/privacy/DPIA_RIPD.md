# Minuta Técnica de RIPD (Relatório de Impacto à Proteção de Dados) do INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW (minuta técnica, **não** é o RIPD final) · Data: 2026-12-11 |
| Elaboração | Engenharia da operadora (Privacy e AppSec), como insumo para a controladora e o DPO (LGPD art. 5º, XVII, e art. 38) |
| Aprovação | Empresa contratante (controladora) e o DPO indicado por ela |
| Gate | **Nenhum dado real** antes da aprovação deste RIPD pela controladora e pelo DPO (TDD-000 §5) |

> Esta minuta descreve riscos e salvaguardas técnicas. Não conclui sobre licitude, necessidade jurídica ou suficiência legal: esses pontos estão em §6. Na versão 0.2.0, os papéis seguem o PRD 2.3: a empresa contratante é controladora e a Morpheus é operadora (D2).

## 1. Descrição do tratamento
- **Natureza:** coleta de autorrelato sobre sono, sonolência (Epworth), humor, fadiga, cognição, hábitos, contexto pessoal (inclusive uso de medicações) e sinais de alerta. O Termo de Consentimento, o T0 e o T1 são formulários web abertos por link individual (ADR-0011). Check-ins, conteúdo e experimentos ocorrem no WhatsApp (Meta Cloud API). O tratamento produz devolutivas individuais, indicadores agregados para a empresa empregadora e para o PGR (NR-1), orientação de segurança e encaminhamento.
- **Escopo:** piloto com até 500 participantes e uma empresa (Etapa A). Ciclo inicial de 30 dias, extensível até 12 semanas (CONF-25). Dados em PostgreSQL em VM compartilhada (VM_INVENTORY).
- **Contexto:** relação de emprego com a controladora (assimetria de poder e voluntariedade frágil). Como controladora, a empresa detém em tese o direito de acesso aos dados que trata, e a garantia de que o gestor não verá respostas individuais passa a depender do Termo de Compromisso de Vedação de Acesso Individual, de controles técnicos e de auditoria (ADR-0012). Há dados sensíveis de saúde (art. 11), CPF como identificador do aceite, bot de terceiro e possível uso de LLM pelo bot.
- **Finalidades:** ROPA, OP-01 a OP-19.
- **Dados e fluxos:** DATA_INVENTORY.

## 2. Necessidade e proporcionalidade (posições técnicas)

| Princípio (art. 6º) | Medida |
|---|---|
| Finalidade e adequação | Três aceites por finalidade (termo, voluntariedade e contato por WhatsApp) e bases legais por finalidade (PRD 2.3 §6.1, etapa 4) |
| Necessidade (minimização) | Nome não coletado. CPF só no Termo (fonte única proposta em CONF-23), cifrado e exibido mascarado. Gênero desabilitado até decisão (CONF-24). Medicações e texto livre de Q22 mantidos pelo PRD, com limite de tamanho, fora do LLM e dos agregados (CONF-31). Apetite, doces e atividade física fora do MVP (D7). Menores de 18 anos inelegíveis (proposta de CONF-26) |
| Livre acesso e transparência | Termo versionado em 8 etapas, comprovante emitido pelo servidor, palavras-chave MEUS DADOS, PAUSAR e SAIR, histórico de acessos a pedido do titular (cláusula 6 do compromisso) |
| Qualidade | Correção via pedido de titular e estados de resposta explícitos (RNF-03) |
| Segurança e prevenção | §4. TLS 1.3 em trânsito e AES-256 em repouso (D12, OQ-INF-07) |
| Não discriminação | Empresa nunca vê dados individuais. Sem ranking de saúde, produtividade ou sono. Proibição de uso discriminatório, punitivo ou para avaliação de desempenho (art. 6º, IX, e cláusula 3 do compromisso) |
| Responsabilização | Auditoria append-only, eventos de acesso, Termo de Compromisso com sanção, este RIPD e o ROPA |

## 3. Riscos (probabilidade × impacto)

Escala: a Probabilidade P vai de 1 (rara) a 5 (quase certa) e o Impacto I, de 1 (mínimo) a 5 (severo ao titular). Risco = P × I: **≥ 15 Crítico**, 8 a 14 Alto, 4 a 7 Médio, ≤ 3 Baixo. O risco residual é estimado **depois** de salvaguardas implementadas e testadas. A coluna "Δ 0.2.0" indica o que mudou em relação à versão 0.1.0.

| ID | Risco ao titular | P | I | Inerente | Salvaguardas | P' | I' | Residual | Δ 0.2.0 |
|---|---|---|---|---|---|---|---|---|---|
| R-01 | Empresa (controladora) obtém dado individual de saúde pelo painel, por filtros, por diferenças ou por pedido direto à operadora, o que permite discriminação laboral | 4 | 5 | 20 Crítico | Só agregados pré-computados, **n ≥ 10 fixo**, supressão complementar, snapshots, recorte só por setor, bloqueio auditado (`aggregate_scope_blocked`), Termo de Compromisso como gate (`panel_access_blocked`), recusa e registro de pedidos (`individual_access_attempted`), sanção (`individual_access_sanctioned`), testes A1 a A7 | 2 | 5 | 10 Alto | Salvaguardas ampliadas. Nível mantido |
| R-02 | BOLA ou IDOR: usuário de uma empresa acessa outra | 3 | 5 | 15 Crítico | Filtro de tenant na consulta, FKs compostas, RLS, 404 fora do escopo, testes negativos | 1 | 5 | 5 Médio | — |
| R-03 | Vazamento do banco (dump, backup, volume), agora com CPF no cofre | 3 | 5 | 15 Crítico | Identidade cifrada (AES-256-GCM) com chave fora do banco, HMAC versionado, respostas pseudonimizadas, AES-256 no volume e nos backups (OQ-INF-07), sem porta pública | 2 | 4 | 8 Alto | CPF incluído. Nível mantido |
| R-04 | **Host compartilhado** (Easypanel, n8n e heyform na mesma VM, SSH com senha e root, VM-01 a VM-03): o comprometimento de outro projeto alcança volumes, secrets e chaves | 4 | 5 | 20 Crítico | Hardening de SSH e firewall antes de dados reais, rede isolada, banco sem porta, secrets em tmpfs, usuário de banco sem superuser, monitoramento, plano de host dedicado ou KMS | 3 | 5 | **15 Crítico** (aceitação exige decisão da controladora, OQ-LGPD-15) | — |
| R-05 | Chave e dados no mesmo host (KEK em Docker secret) | 3 | 4 | 12 Alto | Grants, tmpfs, custódia offline e evolução para KMS | 2 | 4 | 8 Alto | — |
| R-06 | Coleta antes do consentimento ou consentimento viciado pelo vínculo empregatício. A empresa distribui os convites e sabe quem os recebeu | 4 | 4 | 16 Crítico | Gate no backend (403 `consent_required`, PROT-V2-04), etapa de voluntariedade, aceite específico de voluntariedade, empresa não sabe quem aceitou (adesão só agregada e arredondada), revogação sem notificação ao gestor | 2 | 4 | 8 Alto | — |
| R-07 | Revogação não efetiva (lembretes continuam, dados seguem em uso) | 3 | 3 | 9 Alto | Gate na mesma transação, SAIR no WhatsApp e revogação na web, eventos de saída, testes NT-08 e NT-09 | 1 | 3 | 3 Baixo | — |
| R-08 | Abuso de acesso por admin ou por perfil assistencial | 2 | 5 | 10 Alto | Admin sem leitura de respostas, perfil assistencial desativado por feature flag (CONF-27), auditoria hash-chain, relatórios ao DPO da controladora | 1 | 5 | 5 Médio | — |
| R-09 | Envio de dados de saúde a provedor de LLM (bot) e transferência internacional | 3 | 4 | 12 Alto | Plataforma sem LLM, só o texto necessário e sem dado identificável (D13), texto livre de Q22 fora do LLM, cláusula contratual R-LLM-3 | 2 | 4 | 8 Alto (depende do contrato com o 2º dev) | — |
| R-10 | Credencial do bot vazada, com leitura ou escrita em massa | 3 | 4 | 12 Alto | Scopes mínimos, bot sem escrita de consentimento nem de Scan (ADR-0011), JWT de 10 min, rotação em 90 dias, rate limit, sem listagem, allowlist de IP (OQ-SEC-03) | 2 | 3 | 6 Médio | — |
| R-11 | Enumeração de telefones (descobrir quem participa) | 3 | 3 | 9 Alto | Respostas indistinguíveis e rate limit | 1 | 3 | 3 Baixo | — |
| R-12 | PII, saúde, CPF ou token de link em logs, erros ou fixtures | 3 | 4 | 12 Alto | Allowlist de campos, rota sem query string, token fora da URL enviada ao servidor, redaction testada no proxy e na aplicação, dados sintéticos | 1 | 4 | 4 Médio | Escopo ampliado. Nível mantido |
| R-13 | Retenção excessiva (inclusive em backups) | 4 | 3 | 12 Alto | Sweeper com política, ciclo de até 12 semanas, rotação de backup em cerca de 90 dias, ledger de eliminação, só séries agregadas para o PGR após o ciclo | 2 | 3 | 6 Médio | — |
| R-14 | Dados de adolescentes (aprendizes). O T0 oferece a faixa "Menos de 18 anos" | 3 | 4 | 12 Alto | A faixa encerra o formulário sem gravar respostas (proposta de CONF-26) | 1 | 4 | 4 Médio | Inerente subiu de 8 para 12 (Alto). Residual mantido |
| R-15 | Dano por orientação de segurança ausente ou errada (sonolência ao dirigir, autolesão) | 3 | 5 | 15 Crítico | Regras aprovadas (OQ-SCI-04, OQ-SCI-09), mensagens aprovadas, protocolo de autolesão com CVV 188 e SAMU 192, o sistema nunca se apresenta como serviço de emergência | 2 | 5 | 10 Alto (fora da privacidade estrita, mas registrado) | Protocolo de autolesão incluído |
| R-16 | Perda de chave e, com ela, da identidade (indisponibilidade) | 2 | 3 | 6 Médio | Escrow com 2 custodiantes e teste semestral | 1 | 3 | 3 Baixo | — |
| R-17 | Papéis de controladora e operadora mal descritos no aviso | 2 | 3 | 6 Médio | Papéis definidos no PRD 2.3 e refletidos no Termo, no ROPA e no fluxo de incidentes. Validação jurídica recomendada | 1 | 3 | 3 Baixo | **Inerente caiu de 12 (Alto) para 6 (Médio). Residual passou de "depende de OQ-LGPD-01" para 3 (Baixo)** |
| R-18 | Correlação da mesma pessoa entre empresas (HMAC) | 2 | 3 | 6 Médio | HMAC só no schema `identity`, unicidade por tenant, grant exclusivo | 1 | 3 | 3 Baixo | Vale também para o CPF |
| R-19 | Link de convite ou de formulário encaminhado, interceptado ou publicado, com terceiro preenchendo ou vendo dados do titular | 3 | 4 | 12 Alto | Token de 256 bits, só o hash no banco, prazo curto, uso restrito à finalidade, link de T1 de uso único (24 h), sessão de até 2 h, confirmação por CPF na retomada, nenhum dado de saúde exibido antes da confirmação, CPF só mascarado, revogação de convites em lote | 2 | 3 | 6 Médio | **Novo** |
| R-20 | Enumeração de CPF na retomada (descobrir se alguém participa) | 3 | 3 | 9 Alto | Resposta que não revela a existência do CPF, limite de tentativas por link e por IP, CPF nunca em log, alerta de volume (RS-12) | 1 | 3 | 3 Baixo | **Novo** |
| R-21 | Medicações e texto livre de Q22 expõem condições de saúde além do necessário | 3 | 4 | 12 Alto | Limite de tamanho, aviso de não informar dados de terceiros, fora do LLM e dos agregados, retenção curta do texto livre (CONF-31) | 2 | 4 | 8 Alto | **Novo** (antes "não coletar") |
| R-22 | Uso discriminatório, punitivo ou em avaliação de desempenho dos indicadores agregados | 3 | 5 | 15 Crítico | Sem ranking nem comparação entre pessoas, n ≥ 10, recorte só por setor, cláusula 3 do compromisso, sanção e rescisão, auditoria reportada ao DPO | 2 | 5 | 10 Alto | **Novo** |
| R-23 | Coleta de dado não declarado no Termo (gênero no T0) | 4 | 3 | 12 Alto | Item desabilitado no catálogo até a decisão (CONF-24) | 1 | 3 | 3 Baixo | **Novo** |
| R-24 | Rascunho com respostas de saúde guardado no navegador (PROT-D-01) | 4 | 4 | 16 Crítico | Rascunho só no servidor, `expires_at` de 3 dias, proibição de `localStorage` e `sessionStorage` para dados pessoais | 1 | 4 | 4 Médio | **Novo** |

## 4. Salvaguardas (síntese)
Técnicas: TDD-003 §5 (Argon2id e TOTP, RBAC com objeto, tenant e RLS, cofre AES-256-GCM com HMAC, consentimento append-only, agregados do ADR-0009 com n ≥ 10 fixo, gate do Termo de Compromisso do ADR-0012, acesso por link do ADR-0011, auditoria hash-chain, regra de LLM), THREAT_MODEL e ACCESS_CONTROL_MATRIX. Organizacionais: Termo de Compromisso assinado pela controladora, INCIDENT_RESPONSE, DATA_SUBJECT_REQUESTS, RETENTION_AND_DELETION, relatório periódico de acessos ao DPO da controladora, revisão trimestral de acessos, treinamento de usuários do painel e contrato com o 2º dev.

## 5. Pré-condições técnicas para dados reais (checklist)
- [ ] VM-01 (SSH) e VM-02 (firewall) corrigidos e OQ-INF-01 concluída
- [ ] AES-256 em repouso no volume do banco e nos backups (OQ-INF-07)
- [ ] Testes negativos NT-01 a NT-24 verdes no CI, incluindo os de link, de retomada por CPF e do gate do compromisso
- [ ] Restore de backup e recuperação de KEK testados
- [ ] Varredura de logs (aplicação e proxy) sem PII, CPF nem tokens de link
- [ ] Termo de Consentimento aprovado e publicado como versão única (CONF-22)
- [ ] Termo de Compromisso aprovado pelo jurídico (OQ-LGPD-18)
- [ ] Contrato com o 2º dev com cláusulas LGPD e R-LLM
- [ ] Revisão de segurança sem achados críticos ou altos abertos

## 6. Itens para decisão do DPO, do jurídico e da controladora

| # | Item | Referência | Situação |
|---|---|---|---|
| D-01 | Papéis de controladora e operadora | OQ-LGPD-01, CONF-16 | Decidido pelo PRD 2.3. Validação jurídica recomendada |
| D-02 | Base legal por operação, em especial art. 11 e art. 12 | OQ-LGPD-02, OQ-LGPD-10, ROPA | Proposta do PRD 2.3. Validação jurídica recomendada |
| D-03 | Aceitação do risco residual R-04 (host compartilhado) ou exigência de host dedicado | OQ-LGPD-15, OQ-INF-05 | Aberto |
| D-04 | Prazos de retenção, destino pós-revogação e retenção do CPF e do telefone | OQ-LGPD-04, OQ-LGPD-07, OQ-LGPD-19 | Aberto |
| D-05 | Agregados: classificação como anonimizados (art. 12) | OQ-LGPD-11 | Aberto. O limiar n ≥ 10 foi decidido (OQ-PRIV-01 encerrada) |
| D-06 | Perfil assistencial e base legal do encaminhamento | CONF-27, OQ-LGPD-12 | Aberto |
| D-07 | Uso de LLM pelo bot e transferência internacional (WhatsApp e LLM) | OQ-LGPD-08 | Parcial |
| D-08 | Faixa "Menos de 18 anos" e gênero no T0 | CONF-26, CONF-24, OQ-LGPD-20 | Aberto |
| D-09 | Critérios de comunicação de incidente e prazo interno de aviso da operadora à controladora | OQ-LGPD-16 | Parcial (3 dias úteis pela controladora, D11) |
| D-10 | Medicações e texto livre de Q22 | CONF-31 | Proposto |
| D-11 | Lista de supressão pós-recusa | OQ-LGPD-13 | Aberto |
| D-12 | Validade da assinatura eletrônica simples do Termo de Compromisso | OQ-LGPD-18 | Aberto |
| D-13 | Quarto aceite do Termo (ciência da vedação de acesso individual) | CONF-22, OQ-PROD-08 | Aberto |
| D-14 | Atendimento de pedidos de titular pela operadora sem revelar o solicitante à controladora | DATA_SUBJECT_REQUESTS §5 | Proposta, a validar |

## 7. Parecer técnico
Com as salvaguardas implementadas, os riscos R-02, R-07, R-11, R-14, R-17, R-20, R-23 e R-24 ficam baixos ou médios. Permanecem **altos ou críticos** R-01 e R-22 (uso indevido de dados pela controladora, cuja proteção é contratual e técnica), R-04 (host compartilhado), R-09 (LLM do bot), R-15 (segurança do participante) e R-21 (medicações e texto livre). Recomendação técnica: não iniciar com dados reais enquanto D-03, D-07 e D-12 estiverem abertos e enquanto o Termo de Compromisso não estiver assinado e vigente.
