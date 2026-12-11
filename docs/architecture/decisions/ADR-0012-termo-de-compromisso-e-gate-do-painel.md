# ADR-0012: Termo de Compromisso de Vedação de Acesso Individual como gate da campanha e do painel

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-11 · Origem: PRD 2.2 e 2.3 §6.4, US7.1 (critérios 5 e 6) e RNF Governança contratual

## Contexto
O PRD 2.2 definiu a empresa contratante como **controladora** e a Morpheus como **operadora**. Como controladora, a empresa teria em tese direito de acesso aos dados que trata. A garantia de que o gestor não verá respostas individuais deixa de ser estrutural e passa a depender de um compromisso contratual, de controles técnicos e de auditoria.

## Decisão
1. O Termo de Compromisso é um documento **versionado e imutável** depois de publicado (texto e hash), no mesmo padrão do aviso de consentimento (ADR-0010).
2. A assinatura eletrônica ocorre na etapa de conformidade do cadastro da empresa. O registro guarda a versão, a campanha, a data e hora e o signatário (o responsável do piloto, cujo nome e e-mail ficam no módulo Organizations).
3. A assinatura tem estados **vigente, suspenso e rescindido**, guardados como eventos append-only. A recusa (`commitment_declined`) impede a ativação da campanha.
4. **Gate técnico.** Sem compromisso vigente: a campanha não pode ser ativada nem gerar convites, e toda rota de `/api/v1/company/*` responde 403 `commitment_required`, com evento `panel_access_blocked`.
5. **Recorte mínimo.** O limiar de agregação é fixo em n ≥ 10 (PRD US7.1). A regra fica no Termo de Consentimento e nos requisitos, não no compromisso. Este ADR atualiza o ADR-0009: k deixa de ser configurável. Uma tentativa de recorte que resultaria em grupo menor que 10 é **bloqueada e auditada** (`aggregate_scope_blocked`), e não apenas exibida vazia.
6. Pedidos de acesso individual feitos pela empresa por qualquer canal são registrados como `individual_access_attempted`. A suspensão ou rescisão por descumprimento gera `individual_access_sanctioned` e segue o fluxo de incidente (INCIDENT_RESPONSE).

## Alternativas
Manter a Morpheus como controladora, o que tornaria a vedação estrutural. A alternativa foi descartada pelo produto na versão 2.2 do PRD.

## Consequências
- O painel da empresa ganha um estado de bloqueio, e a ativação da campanha passa a depender de duas condições: cadastro aprovado e compromisso vigente.
- O participante pode pedir o histórico de acessos aos seus dados (cláusula 6), o que exige consultar a auditoria por participante sem expor conteúdo.
- A decisão jurídica sobre a validade da assinatura eletrônica simples (sem certificado ICP-Brasil) continua com o jurídico (OQ-LGPD-18).
