# Inventário da VM de Destino

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Acesso | autorizado pelo responsável em 2026-12-07; inspeção **somente leitura** |
| Autenticação | chave SSH dedicada (ed25519) instalada; alias local `integra-vm`. Credencial original fora do repositório (arquivo 600 no perfil do operador). `AcessoVMIntegra.txt` eliminado do workspace com `shred`. |

## 1. Recursos

| Item | Observado |
|---|---|
| SO | Ubuntu 24.04.5 LTS, kernel 6.8.0-147, x86_64, KVM |
| CPU / RAM / swap | **1 vCPU**, 3,8 GiB RAM (≈2,8 GiB disponível), **sem swap** |
| Disco | 50 GB (ext4), 16% usado (40 GB livres) |
| Fuso / NTP | UTC, sincronizado |
| Atualizações pendentes | 42 pacotes; `unattended-upgrades` ativo |

## 2. Serviços existentes (reaproveitar, não duplicar)

| Recurso | Situação | Decisão proposta |
|---|---|---|
| Docker 29.9.2 + Compose v5.6.1 + containerd 2.4.2 | instalado, **Swarm ativo** (portas 2377/7946/4789) | **Reaproveitar.** Não reinstalar. |
| Easypanel (painel PaaS) | container ativo, publica porta 3000 | Reaproveitar como orquestrador **ou** usar stack Compose/Swarm própria — decisão OQ-INF-04 |
| Traefik 3.7.13 (Easypanel) | dono das portas 80/443 | **Reaproveitar como proxy TLS** (Let's Encrypt). Não instalar Nginx/Caddy (conflitaria em 80/443). |
| PostgreSQL 18 (`n8n-morpheus_n8n-db`) | banco do n8n, projeto distinto | **Não reutilizar** para dados do INTEGRA: dados de saúde exigem isolamento de instância, credenciais, backup e retenção. Criar serviço PostgreSQL próprio em container (mesma imagem `postgres:18` já baixada → sem download extra). |
| n8n 2.21 + runners; volume MongoDB (heyform) | outros projetos | Fora do escopo; nenhuma integração com dados do INTEGRA sem avaliação LGPD. |
| monarx-agent | agente de segurança do provedor | manter |
| Python 3.12.3, git 2.43 | instalados | builds rodam em containers; não instalar toolchains no host |
| Ausentes | `psql` cliente, Node, make, fail2ban, certbot | não necessários no host (tudo em container) |

## 3. Achados de segurança (host)

| ID | Sev. | Achado | Recomendação |
|---|---|---|---|
| VM-01 | Crítico | `PermitRootLogin yes` + `PasswordAuthentication yes` na porta 22 pública | Após confirmar acesso por chave: `PasswordAuthentication no`, `PermitRootLogin prohibit-password`; criar usuário operacional com sudo; trocar a senha root que circulou em texto. |
| VM-02 | Alto | UFW inativo; portas Swarm 2377/7946/4789 e 3000 (painel) expostas | Firewall do provedor/UFW: liberar só 22 (restrito por IP se possível), 80, 443. Atenção: Docker contorna UFW em portas publicadas — usar regras `DOCKER-USER`. Validar com o dono do Easypanel/n8n antes. |
| VM-03 | Alto | Host compartilhado com outros projetos (n8n, heyform, Easypanel) | Isolar INTEGRA: rede overlay própria, banco sem porta publicada, segredos via Docker secrets, usuário de banco sem superuser. Registrar no RIPD o compartilhamento de infraestrutura. |
| VM-04 | Médio | 1 vCPU / 3,8 GiB sem swap, já com n8n+Postgres+Easypanel | Capacidade suficiente para piloto pequeno; criar swap de 2 GB e limites de memória por container; reavaliar antes de produção (OQ-INF-05). |
| VM-05 | Médio | 42 atualizações pendentes | Janela de manutenção com o responsável (afeta outros serviços). |

## 4. O que **não** foi feito

Nenhum pacote instalado, nenhum serviço alterado, nenhuma porta/firewall modificada, nenhum container criado. A única mudança na VM foi a adição da chave pública em `/root/.ssh/authorized_keys`.

## 5. Plano de provisionamento (aguarda aprovação — ver TDD-001 e ADR-0003)

1. Hardening SSH (VM-01) e firewall (VM-02), coordenado com os demais serviços.
2. Swap 2 GB + limites de recursos.
3. Stack `integra` (PostgreSQL 18 próprio, API, frontend estático) atrás do Traefik existente, rede isolada, volume persistente, backup criptografado diário com teste de restore.
4. Nenhum dado real até RIPD/bases legais aprovados.
