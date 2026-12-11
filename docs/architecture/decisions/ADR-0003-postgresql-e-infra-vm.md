# ADR-0003 — PostgreSQL próprio em container na VM existente

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07

## Contexto
VM (ver `docs/audit/VM_INVENTORY.md`) já possui Docker 29 (Swarm), Easypanel, Traefik 3.7 em 80/443 e um PostgreSQL 18 do n8n. Não há PostgreSQL no host.

## Decisão
- **Não** instalar PostgreSQL, Nginx ou Caddy no host; **não** reutilizar o PostgreSQL do n8n.
- Stack `integra` (versionada no repositório): `integra-db` (postgres:18, volume dedicado, sem porta publicada, rede interna), `integra-api`, `integra-web` (estático). Publicação via **Traefik existente** com TLS Let's Encrypt.
- Usuários de banco: `integra_owner` (migrations), `integra_app` (DML, sem superuser/BYPASSRLS), `integra_readonly_agg` (somente views de agregados). Propostos em TDD-001 (OQ-DB-01): `integra_identity` (cofre), `integra_safety` (casos de segurança) e `integra_backup` (BYPASSRLS apenas para `pg_dump`, credencial restrita ao job de backup).
- Backup: `pg_dump` diário criptografado (age/GPG) para destino fora da VM; teste de restore mensal automatizado.
- Dev local: Docker Compose com a mesma imagem.

## Alternativas
PostgreSQL no host (conflito de gestão com outros projetos, sem isolamento); banco gerenciado (melhor operação, custo e contrato a avaliar — opção para produção, OQ-INF-05); compartilhar o PG do n8n (inaceitável: mistura dados sensíveis, credenciais e backups).

## Consequências
Zero instalações novas no host para o banco; isolamento por instância. Memória limitada: `shared_buffers` ~256 MB e limites por container.
