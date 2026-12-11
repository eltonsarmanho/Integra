# ADR-0004 — Integration API v1 e autenticação serviço-a-serviço

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07 · Revisado em 2026-12-11 (PRD 2.3, ADR-0011)

## Decisão
- Router dedicado `/api/v1/integrations/whatsapp/*`, orientado a casos de uso (não CRUD). Bot nunca acessa banco.
- Autenticação: **OAuth2 Client Credentials** emitido pelo próprio backend (`POST /api/v1/oauth/token`), `client_secret` ≥ 256 bits armazenado como hash Argon2id, access token JWT curto (10 min, `aud=integra-integration`, assinatura EdDSA, `kid` para rotação). Um client por ambiente; segredos entregues por canal seguro.
- Scopes mínimos: `wa.participants.resolve`, `wa.participants.read`, `wa.preferences.write`, `wa.consents.write` (apenas revogação pela palavra-chave SAIR), `wa.forms.links` (links de uso único para T1 e retomadas), `wa.checkins.write`, `wa.content.read`, `wa.experiments.write`, `wa.safety.write`, `wa.interactions.write` (inclui `content/{ref}/viewed`), `wa.dsr.write` (pedidos de titular). Eventos (`GET …/events`) usam `wa.participants.read` no MVP (OQ-WA-11).
- Opcional (produção): allowlist de IP e/ou mTLS no Traefik.
- `Idempotency-Key` (UUID) obrigatório em POST/PUT; janela 24 h; mesma chave + corpo diferente → 409.
- `X-Correlation-ID` aleatório; erros RFC 9457; 429 + `Retry-After`; paginação por cursor.
- Breaking change → `/v2`; mudanças aditivas em `/v1` com changelog.

## Revisão 2026-12-11 (PRD 2.3)
O Termo de Consentimento e o T0/T1 passaram para formulários web (ADR-0011). Por isso o bot deixou de gravar consentimento e respostas do Scan, e o scope `wa.assessments.write` foi retirado. As palavras-chave MEUS DADOS, PAUSAR e SAIR correspondem a pedido de dados, pausa e revogação. A revogação não notifica o gestor.

## Alternativas
API key estática (mais simples, sem expiração/escopo granular); mTLS apenas (exige PKI e coordenação com hospedagem do bot). Client credentials equilibra segurança e simplicidade.
