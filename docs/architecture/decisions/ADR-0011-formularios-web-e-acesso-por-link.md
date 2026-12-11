# ADR-0011: Formulários web do participante e da empresa com acesso por link

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-11 · Origem: PRD 2.3 §3 (arquitetura de canais) e §7 (gaps dos protótipos)

## Contexto
Na versão 1 do PRD, o consentimento e o Scan aconteciam no WhatsApp. O PRD 2.3 transfere para formulários web o Termo de Consentimento (8 etapas), o Diagnóstico Inicial T0 (5 módulos, 25 itens e Epworth), a reavaliação T1 e o Cadastro da Empresa (5 etapas). O WhatsApp fica restrito a interações curtas (check-ins, Edu, Care e experimentos). Os formulários devem abrir por link individual, sem instalação de aplicativo, e permitir retomada. Os protótipos atuais não têm servidor e guardam rascunhos no navegador (PROT-D-01), o que não pode ser mantido.

## Decisão
1. Duas superfícies HTTP novas, separadas das existentes:
   - `/api/v1/participant/*`: Termo de Consentimento, T0 e T1 do colaborador.
   - `/api/v1/onboarding/company/*`: cadastro da empresa pelo responsável do piloto.
2. **Acesso por link.** Cada link carrega um token aleatório de 256 bits. O banco guarda apenas o hash (SHA-256) do token, com finalidade, campanha, prazo de validade e estado. Ao abrir o link, o frontend troca o token por uma sessão em cookie HttpOnly, Secure e SameSite=Strict, com escopo restrito àquela finalidade (no máximo 2 horas, renovada por atividade). O token vai no fragmento da URL (`#t=...`), que o navegador não envia ao servidor nem ao cabeçalho Referer, e o frontend o troca pela sessão e o apaga do histórico com `history.replaceState`. O token nunca é gravado em log nem em `localStorage`.
3. **Convite do colaborador.** O convite é individual e pertence a uma campanha e a um setor. A forma de distribuição (lote de convites por setor entregue à empresa ou link por setor) é decisão de produto pendente (OQ-PROD-02). A arquitetura suporta as duas opções sem mudar o restante do desenho.
4. **Identificação do titular.** Na etapa 8 do Termo, o colaborador informa o CPF, que vai para o cofre de identidade (ADR-0006), cifrado e localizável por HMAC. Para retomar um rascunho em outro acesso, o participante reabre o link e confirma o CPF. A confirmação tem limite de tentativas e resposta que não revela se o CPF existe (RS-12).
5. **Rascunhos no servidor.** Cada formulário tem uma sessão de preenchimento com módulo atual, respostas parciais e prazo (T0: 3 dias, conforme o PRD. Cadastro da empresa: prazo a unificar, OQ-PROD-07). Nenhum dado pessoal fica no navegador.
6. **WhatsApp depois do T0.** Quando o participante conclui o T0 com telefone e aceite de contato, o backend publica o evento `participant.whatsapp_optin_ready` na outbox. O bot envia então o template de opt-in. Para a reavaliação T1 e para retomadas, o bot pede ao backend um link de uso único (`POST …/form-links`) e o envia ao participante.
7. A Integration API deixa de gravar consentimento e respostas do Scan. O bot continua a consultar o estado do consentimento e a registrar revogação (SAIR), pausa (PAUSAR) e pedido de dados (MEUS DADOS).

## Alternativas
- **Login com senha para o participante:** atrito alto para um programa voluntário de 30 dias, além de mais uma credencial a proteger.
- **Código por WhatsApp (OTP) antes do Termo:** exigiria coletar o telefone antes do consentimento, o que contraria a US1.1.
- **Manter o fluxo no WhatsApp:** contraria o PRD 2.3, que reserva o WhatsApp a interações curtas.

## Consequências
- O frontend React ganha duas áreas públicas (participante e empresa), além do painel administrativo.
- O bot fica mais simples, mas depende do evento de opt-in para iniciar a conversa.
- Links encaminhados a terceiros são o principal risco. A mitigação combina prazo curto, uso restrito à finalidade, confirmação por CPF na retomada e trilha de auditoria.
