# ADR-0006 — Cofre de identidade

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07 · Revisado em 2026-12-11 (PRD 2.1 a 2.3)

## Decisão
- Schema PostgreSQL `identity` separado, acessível apenas pelo módulo Participants/Identity (grants próprios).
- Identificadores diretos cifrados. Pelo PRD 2.1, o **CPF é o identificador do aceite** do Termo de Consentimento e o nome do titular não é coletado. O cofre guarda CPF e telefone celular (WhatsApp). Ambos são exibidos apenas mascarados (`***.999.999-**` e `**99-**99`) em comprovantes e relatórios. A cifragem usa **AES-256-GCM** via envelope encryption: DEK por registro cifrada por KEK fora do banco (MVP: chave em Docker secret/arquivo 0400 fora do volume do banco; evolução: KMS/Vault). AAD = `participant_id` + nome do campo.
- Busca/deduplicação por **HMAC-SHA-256** com chave secreta versionada (`hmac_key_version`), unicidade **por tenant**.
- Demais módulos usam apenas `participant_id` (UUID aleatório) e o bot apenas `participant_ref` opaco (não é o UUID interno).
- Chaves: rotação anual ou por incidente; re-cifragem lazy para dados cifrados; chaves HMAC usam busca dupla (versão atual e anterior) durante a transição (TDD-003).

- O CPF serve para deduplicar o participante dentro da campanha e para confirmar a retomada de formulários (ADR-0011). Não é enviado ao bot nem aparece em logs.

## Consequências
Vazamento do banco sem as chaves não expõe identidade; hash simples de CPF (SQL-C02) eliminado.
