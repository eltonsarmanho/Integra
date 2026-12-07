# ADR-0006 — Cofre de identidade

Status: PROPOSED · 2026-12-07

## Decisão
- Schema PostgreSQL `identity` separado, acessível apenas pelo módulo Participants/Identity (grants próprios).
- Identificadores diretos (telefone, nome de exibição, e-mail; CPF somente se OQ-LGPD-03 exigir) cifrados com **AES-256-GCM** via envelope encryption: DEK por registro cifrada por KEK fora do banco (MVP: chave em Docker secret/arquivo 0400 fora do volume do banco; evolução: KMS/Vault). AAD = `participant_id` + nome do campo.
- Busca/deduplicação por **HMAC-SHA-256** com chave secreta versionada (`hmac_key_version`), unicidade **por tenant**.
- Demais módulos usam apenas `participant_id` (UUID aleatório) e o bot apenas `participant_ref` opaco (não é o UUID interno).
- Chaves: rotação anual ou por incidente; re-cifragem lazy para dados cifrados; chaves HMAC usam busca dupla (versão atual e anterior) durante a transição (TDD-003).

## Consequências
Vazamento do banco sem as chaves não expõe identidade; hash simples de CPF (SQL-C02) eliminado.
