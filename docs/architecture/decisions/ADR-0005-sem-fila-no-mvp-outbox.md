# ADR-0005 — Sem Redis/fila no MVP; outbox transacional

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07

## Decisão
Não introduzir Redis/Celery no MVP. Eventos de domínio (`participant.activated`, `consent.updated`, `assessment.available`, `checkin.due`, `participant.paused`, `participant.withdrawn`, e analytics do PRD) gravados em tabela `outbox_event` na mesma transação. Consumo no MVP: endpoint de polling por cursor para o bot (`GET …/events?after=`) e jobs agendados in-process (APScheduler ou cron container) para expiração de check-ins e agregação. Webhook assinado (HMAC + timestamp) entra quando a frequência/latência exigir (OQ-WA-02). Rate limiting em memória por processo (único) no MVP; Redis só se houver múltiplas réplicas.

## Consequências
Menos peças na VM pequena; entrega at-least-once garantida pela outbox; consumidores devem ser idempotentes (`event_id`).
