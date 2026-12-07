# Minuta Técnica de RIPD (Relatório de Impacto à Proteção de Dados) do INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW (minuta técnica, **não** é o RIPD final) · Data: 2026-12-07 |
| Elaboração | Engenharia (Privacy/AppSec), como insumo para o controlador e o DPO (LGPD art. 5º, XVII, e art. 38) |
| Aprovação | Controlador + DPO (OQ-LGPD-01, OQ-GOV-01) |
| Gate | **Nenhum dado real** antes da aprovação deste RIPD pelo controlador/DPO (TDD-000 §5) |

> Esta minuta descreve riscos e salvaguardas técnicas. Não conclui sobre licitude, necessidade jurídica ou suficiência legal: esses pontos estão em §6.

## 1. Descrição do tratamento
- **Natureza:** coleta conversacional (WhatsApp) de autorrelato sobre sono, sonolência (Epworth), humor, fadiga, cognição, hábitos e sinais de alerta, com devolutivas individuais, indicadores agregados à empresa empregadora, orientação de segurança e encaminhamento.
- **Escopo:** piloto ≤ 500 participantes, 1 empresa (Etapa A), ciclo de 30 dias, com dados em PostgreSQL em VM compartilhada (VM_INVENTORY).
- **Contexto:** relação de emprego (assimetria de poder e voluntariedade frágil), dados sensíveis de saúde (art. 11), bot de terceiro e possível uso de LLM pelo bot.
- **Finalidades:** ver ROPA OP-01..OP-16.
- **Dados e fluxos:** DATA_INVENTORY.

## 2. Necessidade e proporcionalidade (posições técnicas)

| Princípio (art. 6º) | Medida |
|---|---|
| Finalidade/adequação | Finalidades granulares por consentimento (TDD-003 §5.5) |
| Necessidade (minimização) | Sem CPF, diagnóstico, medicação, gênero, texto livre. Menores de 18 anos são inelegíveis (TDD-003 §5.8), a validar |
| Livre acesso / transparência | Aviso versionado servido pela API e comandos de DSR no WhatsApp |
| Qualidade | Correção via DSR e estados de resposta explícitos (RNF-03) |
| Segurança / prevenção | §4 |
| Não discriminação | Empresa nunca vê dados individuais, e não há ranking/produtividade |
| Responsabilização | Auditoria append-only, este RIPD, ROPA |

## 3. Riscos (probabilidade × impacto)

Escala: a Probabilidade P vai de 1 (rara) a 5 (quase certa) e o Impacto I, de 1 (mínimo) a 5 (severo ao titular). Risco = P × I: **≥ 15 Crítico**, 8–14 Alto, 4–7 Médio, ≤ 3 Baixo. O risco residual é estimado **após** salvaguardas implementadas e testadas.

| ID | Risco ao titular | P | I | Inerente | Salvaguardas | P' | I' | Residual |
|---|---|---|---|---|---|---|---|---|
| R-01 | Empresa obtém dado individual de saúde (painel, filtros, diferenças) → discriminação laboral | 4 | 5 | 20 Crítico | Só agregados pré-computados, k ≥ 10 (mín. 5), supressão complementar, snapshots, sem cruzamentos, testes A1–A7 | 2 | 5 | 10 Alto |
| R-02 | BOLA/IDOR: usuário de uma empresa acessa outra | 3 | 5 | 15 Crítico | Filtro de tenant na consulta, FKs compostas, RLS, 404 fora do escopo, testes negativos | 1 | 5 | 5 Médio |
| R-03 | Vazamento do banco (dump, backup, volume) | 3 | 5 | 15 Crítico | Identidade cifrada (AEAD) com chave fora do banco, respostas pseudonimizadas, backups `age`, sem porta pública | 2 | 4 | 8 Alto |
| R-04 | **Host compartilhado** (Easypanel, n8n, heyform na mesma VM, SSH com senha e root, VM-01/02/03): comprometimento de outro projeto ou do painel alcança volumes, secrets e chaves | 4 | 5 | 20 Crítico | Hardening SSH/firewall antes de dados reais, rede isolada, banco sem porta, secrets tmpfs, usuário de banco sem superuser, monitoramento, plano de host dedicado/KMS | 3 | 5 | **15 Crítico** (aceitação exige decisão do controlador, OQ-LGPD-15) |
| R-05 | Chave e dados no mesmo host (KEK em Docker secret) | 3 | 4 | 12 Alto | Grants, tmpfs, custódia offline e evolução para KMS | 2 | 4 | 8 Alto |
| R-06 | Coleta antes do consentimento / consentimento viciado por vínculo empregatício | 4 | 4 | 16 Crítico | Gate no backend, aviso de voluntariedade, empresa não sabe quem participa (adesão só agregada e arredondada) | 2 | 4 | 8 Alto |
| R-07 | Revogação não efetiva (lembretes continuam, dados seguem em uso) | 3 | 3 | 9 Alto | Gate na mesma transação, eventos de saída, testes NT-08/09 | 1 | 3 | 3 Baixo |
| R-08 | Abuso de acesso por Admin ou profissional assistencial | 2 | 5 | 10 Alto | Admin sem leitura de respostas, grants temporários, quebra de vidro com alerta e revisão, auditoria hash-chain | 1 | 5 | 5 Médio |
| R-09 | Envio de dados de saúde a provedor de LLM (bot) / transferência internacional | 3 | 4 | 12 Alto | Plataforma sem LLM, minimização na API, cláusula contratual R-LLM-3 | 2 | 4 | 8 Alto (depende de contrato com 2º dev) |
| R-10 | Credencial do bot vazada → leitura/escrita em massa | 3 | 4 | 12 Alto | Scopes mínimos, JWT 10 min, rotação 90 d, rate limit, sem listagem, allowlist IP (OQ-SEC-03) | 2 | 3 | 6 Médio |
| R-11 | Enumeração de telefones (descobrir quem participa) | 3 | 3 | 9 Alto | Respostas indistinguíveis e rate limit | 1 | 3 | 3 Baixo |
| R-12 | PII/saúde em logs, erros ou fixtures | 3 | 4 | 12 Alto | Allowlist de campos, redaction testada, dados sintéticos | 1 | 4 | 4 Médio |
| R-13 | Retenção excessiva (inclusive em backups) | 4 | 3 | 12 Alto | Sweeper com política, rotação de backup ≈ 90 d, ledger de eliminação | 2 | 3 | 6 Médio |
| R-14 | Dados de adolescentes (aprendizes) | 2 | 4 | 8 Alto | Inelegibilidade < 18 por autodeclaração | 1 | 4 | 4 Médio |
| R-15 | Dano por orientação de segurança ausente/errada (sonolência ao dirigir) | 3 | 5 | 15 Crítico | Regras aprovadas (OQ-SCI-04), mensagens aprovadas, "não é emergência" | 2 | 5 | 10 Alto (fora do escopo de privacidade estrita, mas deve ser registrado) |
| R-16 | Perda de chave → perda de identidade (indisponibilidade) | 2 | 3 | 6 Médio | Escrow com 2 custodiantes e teste semestral | 1 | 3 | 3 Baixo |
| R-17 | Contradição de papéis (empresa controladora × INTEGRA) leva a aviso incorreto | 4 | 3 | 12 Alto | Decisão jurídica antes do aviso | — | — | Depende de OQ-LGPD-01 |
| R-18 | Correlação da mesma pessoa entre empresas (HMAC global) | 2 | 3 | 6 Médio | HMAC só no schema `identity`, grant exclusivo | 1 | 3 | 3 Baixo |

## 4. Salvaguardas (síntese)
Técnicas: TDD-003 §5 (Argon2id+TOTP, RBAC+objeto+tenant+RLS, cofre AEAD/HMAC, consentimento append-only, agregados ADR-0009, acesso assistencial, auditoria hash-chain, regra LLM), THREAT_MODEL, ACCESS_CONTROL_MATRIX. Organizacionais: INCIDENT_RESPONSE, DATA_SUBJECT_REQUESTS, RETENTION_AND_DELETION, revisão trimestral de acessos, treinamento de usuários do painel, contrato com 2º dev.

## 5. Pré-condições técnicas para dados reais (checklist)
- [ ] VM-01 (SSH) e VM-02 (firewall) corrigidos e OQ-INF-01 concluída
- [ ] Testes negativos NT-01..NT-24 verdes no CI
- [ ] Restore de backup e recuperação de KEK testados
- [ ] Varredura de logs sem PII
- [ ] Aviso de privacidade aprovado e versionado
- [ ] Contrato com 2º dev com cláusulas LGPD/R-LLM
- [ ] Revisão de segurança sem achados críticos/altos abertos

## 6. Itens para decisão do DPO/Jurídico/Controlador

| # | Item | Referência |
|---|---|---|
| D-01 | Papéis de controlador/operador e resolução da contradição do aceite do protótipo 1 | OQ-LGPD-01, PROT-C-05 |
| D-02 | Base legal por operação, em especial art. 11 | OQ-LGPD-02, ROPA |
| D-03 | Aceitação do risco residual R-04 (host compartilhado) ou exigência de host dedicado | OQ-LGPD-15, OQ-INF-05 |
| D-04 | Prazos de retenção e destino pós-revogação | OQ-LGPD-04/07 |
| D-05 | Agregados: classificação (anonimizado?), k definitivo | OQ-LGPD-11, OQ-PRIV-01 |
| D-06 | Acesso assistencial: base legal, vínculo do profissional | OQ-LGPD-12 |
| D-07 | Uso de LLM pelo bot e transferência internacional (WhatsApp/LLM) | OQ-LGPD-08 |
| D-08 | Menores de 18 | OQ-LGPD-05 |
| D-09 | Critérios de comunicação de incidente (ANPD/titulares) | OQ-LGPD-16 |
| D-10 | Minimização: CPF, diagnóstico, medicação, gênero | OQ-LGPD-03, OQ-SCI-03 |
| D-11 | Lista de supressão pós-recusa | OQ-LGPD-13 |

## 7. Parecer técnico
Com as salvaguardas implementadas, os riscos R-02, R-07, R-11 e R-14 ficam baixos/médios. Permanecem **altos ou críticos** R-01 (reidentificação por agregados em empresas pequenas), R-04 (host compartilhado), R-09 (LLM do bot) e R-15 (segurança do participante), que dependem de decisões do controlador. Recomendação técnica: não iniciar com dados reais enquanto D-01, D-02, D-03 e D-07 estiverem abertos.
