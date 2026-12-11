# ADR-0001 — Monólito modular com Clean/Hexagonal Architecture

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07

## Contexto
MVP para piloto em 1 empresa; equipe de 2 desenvolvedores em frentes distintas (plataforma e bot WhatsApp); VM compartilhada de 1 vCPU/3,8 GiB; dados de saúde com exigência forte de isolamento e auditoria; necessidade de transações consistentes (consentimento → coleta).

## Matriz de decisão (1–5, maior = melhor; pesos em %)

| Critério (peso) | Monólito em camadas | **Monólito modular (Ports & Adapters)** | Microserviços | Event-driven (principal) |
|---|---|---|---|---|
| Adequação ao tamanho/maturidade (15) | 4 | **5** | 1 | 2 |
| Implantação e observabilidade (15) | 5 | **5** | 1 | 2 |
| Transações e consistência (15) | 5 | **5** | 2 | 2 |
| Time reduzido / 2 frentes (10) | 4 | **5** | 2 | 2 |
| Integração WhatsApp desacoplada (10) | 3 | **5** (API dedicada) | 5 | 5 |
| Segurança, LGPD, superfície de ataque (15) | 3 | **5** (limites explícitos, 1 perímetro) | 2 (N perímetros) | 3 |
| Custo operacional na VM (10) | 5 | **5** | 1 | 2 |
| Evolução para serviços (10) | 2 | **4** | 5 | 4 |
| **Total ponderado** | 3,95 | **4,90** | 2,20 | 2,65 |

## Decisão
Monólito modular API-first, um processo de API + frontend estático. Módulos: Identity & Access, Organizations, Campaigns, Participants, Privacy & Consent, Assessments, Check-ins, Content, Experiments, Safety & Referrals, Insights, Integration API, Audit. Cada módulo tem `domain`, `application` (casos de uso + ports), `adapters` (persistência/HTTP) e expõe **apenas** sua fachada de aplicação. Proibido importar repositórios/tabelas de outro módulo (verificado por lint de imports, ex. import-linter). FKs entre schemas são permitidas apenas para integridade referencial (TDD-001); o código nunca lê tabela de outro módulo. Eventos de domínio via outbox (ADR-0005) como complemento.

## Consequências
+ Uma transação cobre regras entre módulos; deploy único; superfície pequena.
+ Extração futura: módulo com fronteira e contrato próprios (Integration API é o candidato natural).
− Disciplina de fronteiras exige verificação automatizada no CI.
− Escala vertical apenas no MVP (aceitável no piloto; OQ-INF-05).
