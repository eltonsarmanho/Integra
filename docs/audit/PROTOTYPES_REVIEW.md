# Revisão dos protótipos HTML: INTEGRA Sono (MVP)

**Escopo:** leitura estática completa de dois arquivos (sem execução em navegador).

| Arquivo | Linhas | Conteúdo |
|---|---|---|
| `Doc/Rascunho/1_cadastro_empresa.html` | 2240 | Cadastro da empresa cliente (5 etapas) |
| `Doc/Rascunho/2_diagnostico_inicial.html` | 2184 | Diagnóstico inicial individual T0 (5 etapas, inclui Epworth) |

**Observação estrutural comum.** As linhas 1–1031 dos dois arquivos são idênticas (verificado por `diff`): é um "shell" genérico de artefato, com CSS de tokens/componentes (8–329) e um script de utilitários (330–1031), que define `window.skipShell`, `skipChart` (bar/line/donut), `skipUI` (table/kpis/badge/tabs/toast), `skipStore` (wrapper de localStorage) e `skipMock` (dados aleatórios com semente). Dos dois protótipos, só o cadastro usa algo desse shell: `skipUI.toast` (1_:1334-1335). `skipStore`, `skipChart`, `skipUI.table` e `skipMock` não são usados. O shell inclui `table()` com `td.innerHTML = String(content)` quando `render` devolve string (linha 744), mas essa função não é chamada. **Nada desse shell deve ir para o frontend React.**

Recursos externos e locais (iguais nos dois arquivos):

- **Externo:** `https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap` (linha 7), carregado sem `integrity`/`crossorigin`. A CSS da Google, por sua vez, puxa as fontes de `fonts.gstatic.com`.
- **Locais relativos:** `img/mia.png`, `img/logo_integra.png`, `img/logo_morpheus.png` (1_:1263, 1288, 1290; 2_:1259, 1563, 1565). O diretório `Doc/Rascunho/img/` não existe no repositório.
- **Rede:** nenhum `fetch`, `XMLHttpRequest`, `sendBeacon`, analytics, cookie ou `sessionStorage` em nenhum dos arquivos. O único `http` restante é o namespace SVG (linha 453). **Nada é enviado para servidor algum.**

---

## 1. Protótipo 1: Cadastro de Empresa (`1_cadastro_empresa.html`)

### 1.1 Visão geral

- **Shell da página:** cabeçalho fixo com logo, o título "CADASTRO DA EMPRESA" e o rótulo/barra de progresso "Etapa X de 5" (1260-1275). Abaixo vêm o stepper (`<ol id="stepper">`, 1277-1279), o `main` com `#stepRoot` e `#successRoot` (1281-1284) e o rodapé com o texto "Seus dados são tratados conforme a LGPD" (1292).
- **Renderização:** é uma SPA sem `<form>`. Cada etapa é uma string HTML montada em JS e injetada com `innerHTML` em `#stepRoot` (`renderStepContent`, 1710-1733). Ao trocar de etapa, o DOM é recriado e os eventos são religados (`bindStep`, 1735-1749).
- **Etapas, em ordem** (`STEP_NAMES`, 1301):
  1. **Identificação** (`renderStep1`, 1500-1546): CNPJ com o botão "Buscar dados", dados cadastrais e upload da logo.
  2. **Estrutura** (`renderStep2`, 1565-1589): total de colaboradores e lista dinâmica de setores com conferência da soma.
  3. **Contato** ("Contato e governança", 1591-1611): responsável pelo piloto e encarregado (DPO).
  4. **Contexto** ("Contexto do piloto do sono", 1624-1657): programa de bem-estar, restrição de WhatsApp, canais, início e duração.
  5. **Conformidade** ("Conformidade e consentimento", 1689-1708): três aceites e um resumo (`summaryRows`, 1659-1687).
- **Navegação:**
  - "Voltar" aparece a partir da etapa 2. "Limpar rascunho" aparece em todas, sem confirmação. "Continuar" vira "Enviar cadastro" na última etapa (1721-1728).
  - No stepper, só as etapas concluídas são clicáveis; as outras ficam `disabled` (1465-1481).
  - O progresso é calculado como `concluídas/5` (1452).
- **Fluxo de envio:**
  - `goNext` → `validateStep(step)` → `markCompleted` → próxima etapa (2148-2156).
  - Na etapa 5: `submitAll` → `validateAll()` (revalida as etapas 1–5, 2158-2167) → `state.step = 6` → `saveDraft()` → `showSuccess()` (2169-2203).
  - Não há chamada de rede. A mensagem "Cadastro recebido com sucesso" (2175, 2185) é apenas local.
  - O botão "Fazer novo cadastro" limpa o storage e o estado (2205-2213).

### 1.2 Inventário completo de campos

Legenda de classificação: **ID** = identificador direto, **P** = pessoal, **S** = sensível-saúde, **E** = empresarial, **T** = técnico.

| etapa | id/name | rótulo | tipo | obrigatório | validação | regra condicional | classif. | linhas |
|---|---|---|---|---|---|---|---|---|
| 1 | `cnpj` | CNPJ | text, `inputmode=numeric`, `maxlength=18`, máscara `00.000.000/0000-00` | Sim | 14 dígitos; rejeita todos os dígitos iguais (`/^(\d)\1+$/`); DV mód. 11 com pesos `[5,4,3,2,9,8,7,6,5,4,3,2]` e `[6,5,4,3,2,9,8,7,6,5,4,3,2]` | O botão "Buscar dados" (mock) só funciona com CNPJ válido | E | 1527-1535, 1354-1362, 1373-1387, 1766-1773, 2065 |
| 1 | `razao` | Razão social | text, `autocomplete=organization` | Sim | `trim()` não vazio | Preenchido pelo mock do CNPJ | E | 1536, 2066 |
| 1 | `fantasia` | Nome fantasia | text | Não | nenhuma | Preenchido pelo mock | E | 1537 |
| 1 | `setor` | Setor de atuação (CNAE principal) | select com `SETORES_OPCOES`: TI, Saúde, Educação, Indústria, Comércio, Serviços Financeiros, Serviços, Agronegócio, Poder Público, Outro | Sim | não vazio | Preenchido pelo mock | E | 1302, 1538, 2067 |
| 1 | `porte` | Porte | select: MEI, ME, EPP, Médio, Grande | Sim | não vazio | Preenchido pelo mock | E | 1303, 1539, 2068 |
| 1 | `site` | Site institucional | `type=url` | Não | **nenhuma** (o `type=url` não é verificado, porque não há `<form>`) | — | E | 1540 |
| 1 | `telefone` | Telefone institucional | tel, máscara `(00) 0000-0000` / `(00) 00000-0000` | Não | se preenchido, 10 ou 11 dígitos | — | E | 1541, 1364-1371, 1783-1791, 2069 |
| 1 | `endereco` | Endereço sede | text livre, `autocomplete=street-address` | Não | nenhuma | Preenchido pelo mock | E | 1542 |
| 1 | `logoInput` / `uploadZone` (estado `logo`, `logoName`, `logoW`, `logoH`, `logoError`) | Logo da empresa | file `accept="image/png"` (oculto), zona com `role=button` e drag-and-drop | Sim | PNG por MIME **ou** extensão; precisa ser quadrado (`w===h`) e ter ≥512×512; sem limite de bytes | Aviso `#logoWarn` | E (T: dimensões, nome do arquivo) | 1501-1521, 1821-1907, 2070-2077 |
| 2 | `total` | Total de colaboradores | number `min=1` | Sim | `parseInt ≥ 1` | A soma dos setores precisa ser igual ao total | E | 1577, 1909-1918, 2080-2081 |
| 2 | `sec-nome-{i}` (`setores[i].nome`) | Nome do setor | text | ≥1 setor com nome e qtd > 0 | `trim()` | Lista dinâmica com "Adicionar setor" e "Remover" (mínimo 1 linha). Valor inicial: Administrativo/60, Operações/120, Tecnologia/40 | E | 1311-1315, 1552-1563, 1919-1954, 2082-2090 |
| 2 | `sec-qtd-{i}` (`setores[i].qtd`) | Colaboradores | number `min=0` (só no HTML) | idem | `parseInt`; aceita valor negativo na lógica | Σ qtd === total | E | 1557-1558, 1548-1550, 2091-2095 |
| 3 | `respNome` | Nome completo (responsável) | text, `autocomplete=name` | Sim | `trim()` | — | ID/P | 1598, 2099 |
| 3 | `respCargo` | Cargo | text | Sim | `trim()` | — | P | 1599, 2100 |
| 3 | `respEmail` | E-mail | email | Sim | `/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/` | — | ID/P | 1600, 1389, 2101 |
| 3 | `respTel` | Telefone | tel com máscara | Sim | 10 ou 11 dígitos | — | ID/P | 1601, 1974-1975, 2102 |
| 3 | `dpoNome` | Nome completo (DPO) | text | Sim, sempre (apesar da nota "Obrigatório para empresas que já tratam dados pessoais", 1605) | `trim()` | — | ID/P | 1607, 2104 |
| 3 | `dpoEmail` | E-mail (DPO) | email | Sim | mesmo regex de e-mail | — | ID/P | 1608, 2105 |
| 4 | `bemestar` (radio) | Já existe programa de bem-estar ou saúde ocupacional? | radio Sim/Não | Sim | não vazio | "Sim" mostra `bemestarQual` | E | 1613-1622, 1647, 1981-1989, 2108-2111 |
| 4 | `bemestarQual` | Qual programa? | text | Se `bemestar=Sim` | `trim()` | Visível só com Sim | E | 1630-1633, 1999, 2112 |
| 4 | `whatsRestrito` (radio) | Existe restrição de uso de WhatsApp corporativo? | radio Sim/Não | Sim | não vazio | "Sim" mostra `whatsDesc` | E | 1648, 1990-1998, 2113-2116 |
| 4 | `whatsDesc` | Descreva a restrição | textarea | Se `whatsRestrito=Sim` | `trim()` | Visível só com Sim | E | 1634-1637, 2000-2001, 2117 |
| 4 | `.canal` (estado `canais[]`) | Canais de comunicação interna disponíveis | checkbox múltiplo: E-mail, Mural físico, Intranet, Grupos de WhatsApp, Outro | Não | nenhuma | "Outro" não abre campo de texto | E | 1304, 1625-1627, 1649-1650, 2002-2009 |
| 4 | `inicio` | Expectativa de início do piloto | date | Sim | não vazio; sem validação de data mínima ou passada | — | E | 1652, 2010, 2118 |
| 4 | `duracao` | Duração do piloto | select: 30, 60, 90 (padrão), Outro | Não (tem padrão) | nenhuma | "Outro" **não mostra campo**: `duracaoOutro` existe no estado (1322) e no resumo (1667), mas não tem UI | E | 1638-1642, 1653, 2011-2015 |
| 5 | `aceite1` | Aceito o termo de tratamento de dados, em que a empresa atua como controladora e a Morpheus como operadora. | checkbox | Sim | `checked` | — | T (registro de aceite) | 1694-1696, 2121 |
| 5 | `aceite2` | Autorizo o uso do logo e do nome da empresa nas comunicações do projeto. | checkbox | Sim | `checked` | — | T | 1697-1699, 2122 |
| 5 | `aceite3` | Declaro que a empresa comunicará os colaboradores sobre o programa. | checkbox | Sim | `checked` | — | T | 1700-1702, 2123 |
| — | `tiNome`, `tiEmail` | (sem rótulo) | só existem no estado | — | — | **Sem UI.** Também não são limpos em `resetState` (1437-1438) | ID/P | 1317 |
| — | `step`, `completed[]` | — | estado de navegação | — | — | Persistido no rascunho | T | 1307, 1324 |

### 1.3 Regras, cálculos, persistência e upload

- **Regras condicionais:**
  - `bemestar=Sim` → `bemestarQual` visível e obrigatório (1628-1633, 1985, 2112).
  - `whatsRestrito=Sim` → `whatsDesc` visível e obrigatório (1629, 1994, 2117).
  - Etapa 2: `total > 0 && Σ setores.qtd === total` controla a caixa `#sumBox` (verde ou vermelha, `role=status aria-live=polite`; 1565-1580, 1957-1968).
- **Cálculos:** só a soma dos setores (`sectorsSum`, 1548-1550) e o percentual de progresso (1452). Não há pontuação.
- **Busca de CNPJ:** `buscarCnpj` (1795-1819) é um **mock** com `setTimeout(900ms)` e valores fixos ("Bluepoint Soluções Ltda.", "Bluepoint", "Tecnologia da Informação", "EPP", "Av. Paulista, 1000, Bela Vista, São Paulo/SP"). Ele sobrescreve sem confirmação o que o usuário já tiver digitado.
- **Retomada:** `init` (2225-2230) chama `loadDraft()`, que restaura todas as chaves existentes em `state` (1417) e a logo (1415). Se `step > 5` (cadastro já enviado), volta para a etapa 1, mas **mantém todos os dados e `completed=[1..5]`** (2227). Aparece o toast "Rascunho restaurado". Não há TTL.
- **Persistência:**
  - Chave **`localStorage['integra-cadastro-rascunho-v2']`** (1299).
  - Conteúdo: JSON de todo o `state`, isto é: `step`, `cnpj`, `razao`, `fantasia`, `setor`, `porte`, `site`, `telefone`, `endereco`, `logo` (**substituído pela data URL base64 completa**, 1405), `logoName`, `logoW`, `logoH`, `logoError`, `total`, `setores[]`, `respNome`, `respCargo`, `respEmail`, `respTel`, `tiNome`, `tiEmail`, `dpoNome`, `dpoEmail`, `bemestar`, `bemestarQual`, `whatsRestrito`, `whatsDesc`, `canais[]`, `inicio`, `duracao`, `duracaoOutro`, `aceite1..3`, `completed[]`.
  - Grava a cada tecla ou mudança. Erros de cota são engolidos em silêncio (1402-1407).
  - Remoção: só por "Limpar rascunho" ou "Fazer novo cadastro" (1422-1424). **Após o envio o rascunho é regravado (2173), não removido.**
  - Nenhum `sessionStorage` nem cookie.
- **Upload da logo** (`processLogo`, 1844-1881):
  - Checagem de tipo: `file.type === 'image/png' || /\.png$/i.test(file.name)` (1845).
  - Leitura com `FileReader.readAsDataURL` (1880), decodificação com `new Image()` (1854-1878), checagem 1:1 e ≥512 px (1861-1867).
  - **Sem limite de tamanho em bytes**, sem verificação de magic bytes e sem re-encode.
  - A data URL é inserida via `innerHTML` em `<img src="…">` sem escape (1516, 1887).
  - Mesmo quando há `logoError`, a imagem fica guardada e aparece na prévia (1859-1860, 1887). A validação final bloqueia o avanço (2070-2077).
- **Textos de consentimento/LGPD:**
  - Rodapé: "Seus dados são tratados conforme a LGPD" (1292).
  - Nota do DPO: "Obrigatório para empresas que já tratam dados pessoais." (1605).
  - `aceite1`: "…a empresa atua como controladora e a Morpheus como operadora." (1695).
  - `aceite2`: "Autorizo o uso do logo e do nome da empresa…" (1698).
  - `aceite3`: "Declaro que a empresa comunicará os colaboradores…" (1701).
  - Não há link para o termo, versão do termo nem data/hora do aceite.
- **Chamadas externas:** apenas Google Fonts (linha 7). Nenhum envio de dados.

---

## 2. Protótipo 2: Diagnóstico Inicial (`2_diagnostico_inicial.html`)

### 2.1 Visão geral

- **Shell da página:**
  - Cabeçalho com "PROGRAMA INTEGRA / Fase 1: Sono · Diagnóstico Inicial (T0)" e uma barra de progresso com `aria-label` (1256-1272).
  - Seção `#hero` (1276-1296) com o título, o **Aviso principal** (1279-1282), o **Aviso de privacidade** (1283-1286) e a caixa de retomada `#resumeBox` (1288-1295).
  - Cartão `#formWrap` (1298-1538) com as 5 etapas estáticas em `<div class="step" data-step="0..4">`, alternadas via `hidden`.
  - Painel final `#donePanel` (1540-1557) e rodapé (1561-1568).
- **Etapas, em ordem** (títulos em `showStep`, 1969-1975):
  1. `data-step=0` **Consentimento e Contexto**: Q01–Q07 (1304-1385).
  2. `data-step=1` **Hábitos e Rotina de Sono**: Q08–Q14 (1388-1434).
  3. `data-step=2` **Qualidade percebida, recuperação e repercussões diurnas**: Q15–Q17, com subtítulo "Repercussões diurnas" (1453) antes de Q18–Q19 (1437-1464).
  4. `data-step=3` **Contexto pessoal, ambiente e sinais de alerta**: Q20–Q24, com subtítulo "Segurança e sinais de alerta" (1507) antes de Q25–Q26 (1467-1518).
  5. `data-step=4` **Escala de Sonolência de Epworth**: ESS-01..ESS-08 gerados em JS e painel de pontuação (1521-1532).
- **Navegação:**
  - "Voltar" fica desabilitado na etapa 1 e salva o rascunho antes de voltar (2099).
  - "Continuar" valida a etapa atual (2103-2106). Na etapa 5 o botão vira "Enviar diagnóstico" (1985).
  - O progresso é `(step+1)/5` (1992), ou seja, indica a posição e não a conclusão.
- **Envio** (2107-2114):
  - Revalida as etapas 0–4. Na primeira inválida, volta para ela.
  - Em seguida faz `clearDraft()` (**apaga o localStorage**) e `showDone()`, com o toast "Envio concluído".
  - **Não há chamada de rede.** O painel final diz "Diagnóstico enviado… Suas respostas foram registradas" (1544-1546).
  - O painel final oferece "Imprimir comprovante" (`window.print`, 2142), "Copiar resumo" (clipboard, 2041-2058) e "Novo preenchimento" (2145-2156).

### 2.2 Inventário completo de campos

| etapa | id/name | rótulo | tipo | obrigatório | validação | regra condicional | classif. | linhas |
|---|---|---|---|---|---|---|---|---|
| 1 | `cpf` | Q01 · CPF do participante | text, `inputmode=numeric`, `maxlength=14`, `autocomplete=off`, máscara `000.000.000-00` | Sim | 11 dígitos; rejeita repetidos `/^(\d)\1{10}$/`; 2 DV mód. 11 | — | **ID** | 1305-1311, 1794-1814, 2074, 1901-1902 |
| 1 | `phone` | Q02 · Telefone celular (WhatsApp) | tel, `maxlength=15`, máscara `(00) 00000-0000` | Sim | 10 ou 11 dígitos (sem checagem de DDD ou do 9º dígito) | Obrigatório mesmo com Q06 = Não | **ID** | 1312-1318, 1816-1827, 2076, 1903-1904 |
| 1 | `q03` (radio) | Q03 · Você tem algum diagnóstico de sono informado por profissional de saúde? | radio Não/Sim | Sim | não nulo | Sim → `q03diag` | **S** | 1319-1347, 1905 |
| 1 | `q03diag` | Qual diagnóstico? | select com 14 opções (catálogo em 2.4) | Se `q03=Sim` | não vazio | Visível só com Sim; zerado quando Não (1849) | **S** | 1325-1345, 1906 |
| 1 | `q04` (checkbox) | Q04 · Qual é o seu turno de trabalho habitual? | checkbox: Manhã, Tarde, Noite | Sim (≥1) | `length>0` | — | P | 1348-1357, 1907 |
| 1 | `q05` (radio) | Q05 · Li e aceito o Termo de Participação e Tratamento de Dados. | radio Sim/Não | Sim, e precisa ser "Sim" | "Não" bloqueia | — | T (consentimento) | 1358-1365, 1908-1909 |
| 1 | `q06` (radio) | Q06 · Autorizo o contato pelo WhatsApp para as interações do programa. | radio Sim/Não | Sim (qualquer valor) | não nulo | Nenhuma consequência no fluxo | T (consentimento) | 1366-1373, 1910 |
| 1 | `q07` (checkbox) | Q07 · Horário que prefere responder mensagens. | checkbox (4) | Sim (≥1) | `length>0` | "Indiferente" não é exclusivo | P | 1374-1384, 1911 |
| 2 | `Q08d` / `Q08a` (`q08.sleep` / `q08.wake`) | Q08 · Em dias úteis, que horas você costuma dormir e acordar? | 2× `type=time` | Sim (ambos) | não vazio; sem plausibilidade | — | S | 1389-1398, 1914 |
| 2 | `Q09d` / `Q09a` (`q09.sleep` / `q09.wake`) | Q09 · No fim de semana… dormir e acordar? | 2× `type=time` | Sim (ambos) | não vazio | — | S | 1399-1408, 1915 |
| 2 | `q10` | Q10 · Quanto tempo você leva… para adormecer? | radio (4) | Sim | não nulo | — | S | 1409-1413, 1590, 1916-1919 |
| 2 | `q11` | Q11 · Com que frequência você acorda durante a noite? | radio (4) | Sim | idem | — | S | 1414-1418, 1591 |
| 2 | `q12` | Q12 · … última cafeína do dia… | radio (5) | Sim | idem | — | S/P | 1419-1423, 1592 |
| 2 | `q13` | Q13 · Quantas doses de cafeína… por dia? | radio (4) | Sim | idem | — | S/P | 1424-1428, 1593 |
| 2 | `q14` | Q14 · … telas antes de se preparar para dormir? | radio (4) | Sim | idem | — | P | 1429-1433, 1594 |
| 3 | `q15` | Q15 · … qualidade do seu sono em geral? | radio (3) | Sim | idem | — | S | 1438-1442, 1595, 1922-1925 |
| 3 | `q16` | Q16 · Como você costuma se sentir ao acordar? | radio (3) | Sim | idem | — | S | 1443-1447, 1596 |
| 3 | `q17` | Q17 · … quantas manhãs… sensação de descanso? | radio (4) | Sim | idem | — | S | 1448-1452, 1597 |
| 3 | `q18` | Q18 · Qual estado de humor… | radio (4) | Sim | idem | — | **S** (saúde mental) | 1454-1458, 1598 |
| 3 | `q19` | Q19 · … clareza mental e… concentração no trabalho? | radio (3) | Sim | idem | — | S | 1459-1463, 1599 |
| 4 | `q20` | Q20 · … acordar antes do horário desejado… | radio (4) | Sim | idem | — | S | 1468-1472, 1600, 1928-1931 |
| 4 | `q21` | Q21 · … luminosidade do… ambiente de dormir? | radio (3) | Sim | idem | — | P | 1473-1477, 1601 |
| 4 | `q22` | Q22 · … ruído do… ambiente de dormir? | radio (3) | Sim | idem | — | P | 1478-1482, 1602 |
| 4 | `q23` (checkbox) | Q23 · Alguma destas condições se aplica à sua rotina? | checkbox (7) | Sim (≥1) | `length>0` | "Nenhuma das opções" é exclusiva (1858-1867); "Outros (informar)" → `q23_outros` | **S** (inclui medicação) / P (família) | 1483-1501, 1932-1936 |
| 4 | `q23_outros` | Descreva outros fatores | text livre (placeholder "Ex.: uso de medicação contínua, escala 12x36") | Se "Outros (informar)" | `trim()` | Visível só nessa condição; zerado ao desmarcar (1855) | **S** (texto livre) | 1495-1499, 1934-1936 |
| 4 | `q24` | Q24 · … pensamentos recorrentes ou dificuldade de desconectar do trabalho? | radio (4) | Sim | não nulo | — | S | 1502-1506, 1603 |
| 4 | `q25` | Q25 · Alguém já relatou que você ronca intensamente? | radio (4) | Sim | idem | Nenhuma regra de alerta | **S** | 1508-1512, 1604, 1937 |
| 4 | `q26` | Q26 · … pausas na sua respiração… sufocamento ou engasgo? | radio (3) | Sim | idem | Nenhuma regra de alerta | **S** | 1513-1517, 1605, 1938 |
| 5 | `ess1`..`ess8` (`data-q="ESS-01".."ESS-08"`) | ESS-0n · situação | radio 0–3 | Sim (todas) | não nulo | Pontuação ao vivo | **S** | 1579-1588, 1648-1681, 1940-1944 |

O formulário não tem campos de idade, sexo/gênero, data de nascimento, nome ou e-mail (buscas por `idade|sexo|gênero|nascimento` sem resultado).

### 2.3 Regras, cálculos, retomada e persistência

- **Condicionais:**
  - `q03=Sim` → `#q03cond` com `q03diag` obrigatório (1846-1849, 1906).
  - `q23` contém "Outros (informar)" → `#q23cond` com `q23_outros` obrigatório (1851-1855, 1934-1936).
  - "Nenhuma das opções" desmarca todas as outras, e marcar outra desmarca "Nenhuma" (1858-1867).
  - `q05="Não"` bloqueia o avanço com a mensagem "É necessário aceitar o termo…" (1909). Não existe tela de saída para quem recusa.
- **Epworth, como implementado** (`essScore`, 1829-1836, e `updateEss`, 1838-1843):
  - `total = Σ parseInt(ess_i)` sobre os itens respondidos, com `answered = nº de itens respondidos`, para i = 1..8.
  - Exibição: `"{total} de 24"` e `"{answered} de 8 situações respondidas"` (1528-1529, 1840-1842). O total aparece também no painel final (`#sumEpworth`, 1549) e no resumo copiado (2035).
  - **Não há faixas de interpretação nem limiares** no código. O texto delega isso: "A interpretação das faixas de pontuação é responsabilidade da equipe científica do programa" (1522). Também diz: "A pontuação total é calculada automaticamente… não representa diagnóstico" (1530).
  - A soma parcial é exibida mesmo com respostas faltando.
- **Outras pontuações:** nenhuma. Também não há regra de alerta para Q25/Q26/Q03, apesar do aviso na 1281.
- **Resumo e máscaras:**
  - `maskedCPF` → `***.DDD.DDD-**` (dígitos 4–9 visíveis, 2013-2017).
  - `maskedPhone` → `"**" + últimos 2 + "-**" + d.slice(-5,-2)` (2019-2023). Isso **não bate** com o padrão anunciado `**99-**99` (1316).
  - "Módulos concluídos" é calculado revalidando as 5 etapas (2006-2008, 2027-2028).
- **Retomada:**
  - `init` (2159-2174) chama `loadDraft()` e, se existir rascunho válido, mostra `#resumeBox` com a data (`formatDate`, 1787-1792).
  - "Retomar preenchimento" chama `applyAll(draft.data)` e `showStep(draft.step)` (2117-2127).
  - "Começar do zero" chama `clearDraft()` e `resetAll()`, sem confirmação (2129-2136).
  - TTL de **3 dias** (`TTL_MS = 3*24*60*60*1000`, 1577), verificado **só na leitura** (1766-1769). Rascunhos sem nenhuma resposta são ignorados (`hasAnswers`, 1775-1781).
- **Persistência:**
  - Chave **`localStorage['integra_sono_t0_v6']`** (1576).
  - Conteúdo: `{ data, step, savedAt }`, em que `data` = `{ cpf, phone, q03, q03diag, q04[], q05, q06, q07[], q08:{sleep,wake}, q09:{sleep,wake}, q10..q22, q24, q25, q26, q23[], q23_outros, ess1..ess8 }` (`collectAll`, 1702-1721).
  - Os valores são **os textos exibidos** (ex.: "De 15 a 30 minutos"), não códigos.
  - Gravação em **todo** evento `input`/`change` do documento (2074, 2076, 2078-2096) e ao voltar ou avançar.
  - Remoção: no envio (2111), em "Começar do zero" e em "Novo preenchimento", ou quando o TTL expira (na leitura).
  - Nenhum `sessionStorage` nem cookie.
- **Textos de consentimento/LGPD:**
  - "Este instrumento não é um exame clínico e não produz diagnóstico. As respostas geram orientação educativa e, quando indicado, recomendação de procurar avaliação profissional." (1281)
  - "Participação voluntária. Suas respostas individuais não são acessadas pela sua empresa, ela visualiza apenas indicadores agregados. Você pode interromper… sem penalidade." (1285)
  - Q01: "Usado apenas para identificação interna e vinculação ao seu cadastro. Não é exibido para a sua empresa." e "Em relatórios aparece mascarado como ***.999.999-**." (1307, 1309)
  - Q02: "Usado para enviar o convite e as interações do programa pelo WhatsApp." (1314)
  - Q05: termo, sem link nem texto (1359). Q06: autorização de WhatsApp (1367).
  - Epworth: "A versão brasileira validada deve ser aplicada integralmente, respeitando instruções, opções de resposta, licença e condições de reprodução." (1522)
  - Rodapé: "…conforme a LGPD · Este instrumento não produz diagnóstico." (1567)
- **Chamadas externas:** apenas Google Fonts (linha 7). A área de transferência recebe o resumo (CPF e telefone mascarados e a pontuação Epworth, 2030-2038).

### 2.4 Catálogo do questionário (para conferência com o seed SQL)

A opção é gravada pelo texto exato (o atributo `value` é igual ao rótulo, exceto em Q05, Q06 e ESS). Os blocos usam a numeração do HTML: "Módulo 0..4" (comentários nas linhas 1303, 1387, 1436, 1466, 1520), que corresponde às Etapas 1..5.

| código (`data-q`) | name/id | bloco (etapa) | texto (resumido) | opções de resposta (valor gravado) | tipo |
|---|---|---|---|---|---|
| Q01 | `cpf` | M0 · Consentimento e Contexto | CPF do participante | texto mascarado `000.000.000-00` | texto |
| Q02 | `phone` | M0 | Telefone celular (WhatsApp) | texto mascarado `(00) 00000-0000` | texto |
| Q03 | `q03` | M0 | Diagnóstico de sono informado por profissional de saúde? | `Não`, `Sim` | única |
| Q03 (cond.) | `q03diag` | M0 | Qual diagnóstico? | `Insônia crônica`, `Insônia de curto prazo`, `Apneia obstrutiva do sono`, `Apneia central do sono`, `Hipersonia (sonolência excessiva diurna)`, `Narcolepsia`, `Síndrome das pernas inquietas`, `Transtorno do ritmo circadiano — atraso de fase`, `Transtorno do ritmo circadiano por trabalho em turnos`, `Parassonias (sonambulismo, terror noturno, pesadelos)`, `Ronco primário`, `Bruxismo do sono`, `Outro`, `Prefiro não informar` (placeholder `""` = "Selecione") | select única (1327-1343) |
| Q04 | `q04` | M0 | Turno de trabalho habitual | `Manhã`, `Tarde`, `Noite` | múltipla |
| Q05 | `q05` | M0 | Li e aceito o Termo de Participação e Tratamento de Dados | `Sim` (rótulo "Sim, li e aceito"), `Não` (rótulo "Não aceito") | única |
| Q06 | `q06` | M0 | Autorizo o contato pelo WhatsApp | `Sim`, `Não` | única |
| Q07 | `q07` | M0 | Horário que prefere responder mensagens | `Manhã (6h–12h)`, `Tarde (12h–18h)`, `Noite (18h–22h)`, `Indiferente` | múltipla |
| Q08 | `Q08d`, `Q08a` | M1 · Hábitos e Rotina | Dias úteis: horário de dormir e acordar | `HH:MM` sleep / `HH:MM` wake | 2× hora |
| Q09 | `Q09d`, `Q09a` | M1 | Fim de semana: horário de dormir e acordar | `HH:MM` sleep / wake | 2× hora |
| Q10 | `q10` | M1 | Tempo para adormecer | `Menos de 15 minutos`, `De 15 a 30 minutos`, `De 30 a 60 minutos`, `Mais de 1 hora` | única |
| Q11 | `q11` | M1 | Frequência de despertares noturnos | `Nunca`, `1 a 2 vezes por semana`, `3 a 4 vezes por semana`, `Quase todas as noites` | única |
| Q12 | `q12` | M1 | Horário da última cafeína | `Não consumo`, `Antes das 12h`, `Entre 12h e 18h`, `Após 18h`, `Após 20h` | única |
| Q13 | `q13` | M1 | Doses de cafeína por dia | `Nenhuma`, `1 a 2`, `3 a 4`, `5 ou mais` | única |
| Q14 | `q14` | M1 | Tempo de telas antes de dormir | `Menos de 30 minutos`, `De 30 a 60 minutos`, `De 1 a 2 horas`, `Mais de 2 horas` | única |
| Q15 | `q15` | M2 · Qualidade percebida | Qualidade do sono em geral | `Boa`, `Razoável`, `Ruim` | única |
| Q16 | `q16` | M2 | Como se sente ao acordar | `Descansado`, `Um pouco cansado`, `Muito cansado` | única |
| Q17 | `q17` | M2 | Manhãs com sensação de descanso (última semana) | `Nenhuma`, `1 a 2 manhãs`, `3 a 4 manhãs`, `5 ou mais manhãs` | única |
| Q18 | `q18` | M2 · subbloco "Repercussões diurnas" | Estado de humor predominante | `Bem-disposto`, `Tranquilo`, `Irritado`, `Desanimado` | única |
| Q19 | `q19` | M2 · "Repercussões diurnas" | Clareza mental e concentração no trabalho | `Boa`, `Oscilando`, `Difícil` | única |
| Q20 | `q20` | M3 · Contexto pessoal e ambiente | Acorda antes do horário e não volta a dormir | `Nunca`, `Às vezes`, `Frequentemente`, `Sempre` | única |
| Q21 | `q21` | M3 | Luminosidade do ambiente de dormir | `Adequada`, `Um pouco clara`, `Muito clara` | única |
| Q22 | `q22` | M3 | Ruído do ambiente de dormir | `Silencioso`, `Ruído moderado`, `Muito ruidoso` | única |
| Q23 | `q23` | M3 | Condições que se aplicam à rotina | `Filhos pequenos`, `Cuidado de familiares`, `Trabalho em turno noturno`, `Duas ou mais jornadas`, `Faço uso de Medicações`, `Outros (informar)`, `Nenhuma das opções` (exclusiva) | múltipla |
| Q23 (cond.) | `q23_outros` | M3 | Descreva outros fatores | texto livre | texto |
| Q24 | `q24` | M3 | Pensamentos recorrentes ou dificuldade de desconectar do trabalho | `Nunca`, `Às vezes`, `Frequentemente`, `Sempre` | única |
| Q25 | `q25` | M3 · subbloco "Segurança e sinais de alerta" | Ronco intenso relatado | `Não`, `Não sei`, `Sim, ocasionalmente`, `Sim, frequentemente` | única |
| Q26 | `q26` | M3 · "Segurança e sinais de alerta" | Pausas respiratórias, sufocamento ou engasgo | `Não`, `Não sei`, `Sim` | única |
| ESS-01 | `ess1` | M4 · Epworth | Sentado lendo | `0`,`1`,`2`,`3` | única |
| ESS-02 | `ess2` | M4 | Assistindo televisão | 0–3 | única |
| ESS-03 | `ess3` | M4 | Sentado, inativo, em local público | 0–3 | única |
| ESS-04 | `ess4` | M4 | Como passageiro em veículo por uma hora, sem parar | 0–3 | única |
| ESS-05 | `ess5` | M4 | Deitado para descansar à tarde, quando as circunstâncias permitem | 0–3 | única |
| ESS-06 | `ess6` | M4 | Sentado conversando com alguém | 0–3 | única |
| ESS-07 | `ess7` | M4 | Sentado tranquilamente após o almoço, sem álcool | 0–3 | única |
| ESS-08 | `ess8` | M4 | Em veículo parado temporariamente no trânsito | 0–3 | única |

Legenda da escala Epworth (1524): 0 = nenhuma chance, 1 = pequena chance, 2 = chance moderada, 3 = grande chance. Os botões mostram só o dígito (1670).

Pontos de atenção para o seed SQL:

- Os códigos não são uniformes: o HTML usa `Q08`, mas os nomes de input são `q10` em minúsculas, os ids de hora são `Q08d`/`Q08a` e as chaves de dados são `q08.sleep`/`q08.wake`.
- Os ids do Epworth também divergem: `ESS-0n` no `data-q` e `essN` no `name`.
- As opções não têm código estável. O valor gravado é o rótulo, que contém acentos e travessões.

---

## 3. Achados

### 3.1 Cadastro de Empresa (PROT-C)

| ID | Severidade | Achado | Evidência | Impacto | Recomendação |
|---|---|---|---|---|---|
| PROT-C-01 | Alto | Dados pessoais (nome, e-mail e telefone do responsável e do DPO) e a logo em base64 ficam em `localStorage` sem TTL e **são regravados após o envio**. Ao recarregar, o formulário volta preenchido. | 1:1299, 1402-1407, 2173, 2227 | Exposição em computador compartilhado; retenção indefinida contra o princípio da necessidade/retenção (LGPD art. 6º, III, e art. 16) | No React, rascunho só no servidor (autenticado) ou em `sessionStorage` sem PII; limpar ao enviar; TTL curto |
| PROT-C-02 | Alto | Não existe envio: `submitAll` só altera o estado local e mostra sucesso. Toda a validação é client-side. | 1:2169-2176, 2057-2130 | O protótipo não define contrato de API; qualquer regra só no cliente pode ser contornada | Replicar todas as regras no backend (seção 4); a UI só mostra sucesso após 201 |
| PROT-C-03 | Médio | Upload aceita arquivo pelo MIME **ou** pela extensão `.png`; sem limite de bytes, sem magic bytes e sem re-encode. O decoder `Image` aceita qualquer formato do navegador (SVG/JPEG/WebP renomeado `.png`). | 1:1845, 1852-1880, 1511 | Arquivos não-PNG ou SVG com script podem chegar ao backend; imagens enormes; risco ao servir como data URL ou SVG | No servidor: checar a assinatura PNG `89 50 4E 47`, limite (ex.: 2 MB), dimensões ≥512 e 1:1, re-encode (strip de metadados), recusar SVG; armazenar em object storage e servir com `Content-Type: image/png` e `nosniff` |
| PROT-C-04 | Médio | A data URL vinda do `localStorage` é concatenada em `innerHTML` (`<img src="' + fileDataUrl + '">`) sem escape. | 1:1415, 1516, 1887 | Um valor adulterado no storage (ex.: `x" onerror="…`) executa script (XSS armazenado local) | Usar DOM/JSX (`<img src={url}>`), validar o prefixo `data:image/png;base64,`, aplicar CSP |
| PROT-C-05 | Médio | Os aceites são todos obrigatórios e agrupados. A autorização de uso de logo e nome (`aceite2`) é condição para concluir. O `aceite1` define a empresa como controladora e a Morpheus como operadora, o que precisa ser compatibilizado com a promessa ao colaborador de que a empresa não vê respostas individuais (2:1285). Não há link do termo, versão nem timestamp. | 1:1694-1702, 2121-2123 | Consentimento e contrato pouco claros; papéis LGPD possivelmente incorretos para dados sensíveis | Tornar `aceite2` opcional; revisar papéis com o jurídico/DPO; persistir `termo_versao`, `aceito_em`, `aceito_por`, IP e user-agent |
| PROT-C-06 | Médio | Google Fonts carregado de terceiro, sem SRI e sem aviso. | 1:7 (igual em 2:7) | Transferência de IP para a Google (já houve decisões na UE nesse sentido); dependência externa | Hospedar a fonte Inter localmente (pacote `@fontsource/inter`) |
| PROT-C-07 | Médio | A busca de CNPJ é um mock que sobrescreve razão social, fantasia, setor, porte e endereço sem confirmação nem tratamento de erro. | 1:1795-1819 | No produto real, perda de edições do usuário; nada definido sobre provedor, timeout e cache | Endpoint backend de lookup com cache, rate limit e timeout; UI pergunta antes de sobrescrever |
| PROT-C-08 | Médio | Setores aceitam qualquer quantidade (inclusive 1–2 pessoas, ou negativas na lógica, já que `min=0` vale só no HTML). | 1:1557-1558, 1549, 2082 | Indicadores agregados por setor pequeno permitem reidentificar colaboradores | No backend, `qtd ≥ 1`; nos relatórios, supressão quando n < k (ex.: k=5) |
| PROT-C-09 | Médio | O DPO é sempre obrigatório, mas o texto diz "Obrigatório para empresas que já tratam dados pessoais". | 1:1605, 2104-2105 | Inconsistência de regra; bloqueia micro e pequenas empresas sem encarregado (dispensa da Res. CD/ANPD nº 2/2022) | Definir a regra (ex.: opcional para ME/EPP com canal alternativo) e aplicá-la igual no front e no back |
| PROT-C-10 | Baixo | Estados órfãos: "Outro" em duração não abre campo (`duracaoOutro` sem UI); `tiNome`/`tiEmail` existem no estado sem UI e não são limpos; "Outro" em canais não tem texto; o rótulo "CNAE principal" é usado para uma lista que não é CNAE. | 1:1317, 1322, 1638-1642, 1667, 1437-1438, 1302, 1538 | Dados incompletos e modelo ambíguo | Decidir se o contato de TI e o CNAE real (código) existem; adicionar campos condicionais |
| PROT-C-11 | Baixo | Validações fracas: `site` sem validação; e-mail com regex permissiva; telefone conta só dígitos (DDD inválido passa); endereço em texto livre; data de início sem limite mínimo. | 1:1540, 1542, 1389-1390, 2118 | Dados de baixa qualidade | Backend: URL https, e-mail (RFC 5322 simplificado), DDD válido, endereço estruturado (CEP/UF/município IBGE), `inicio ≥ hoje` |
| PROT-C-12 | Baixo | `saveDraft` engole erro de cota. Uma logo grande (base64 ≈ +33%) pode estourar ~5 MB e o rascunho inteiro deixa de ser salvo sem aviso. | 1:1402-1407 | Perda silenciosa de dados | Não guardar binário no storage; avisar quando a gravação falhar |
| PROT-C-13 | Baixo | Acessibilidade: erros sem `aria-describedby`/`aria-invalid`; `progressbar` sem `aria-label`; erro dos rádios (etapa 4) não marca o `.field` como inválido, então `focusFirstInvalid` não foca o rádio. | 1:1484-1490, 1270, 2108-2116, 2051-2055 | Leitor de tela não anuncia o erro; foco não chega ao campo | Associar erros aos campos, `role=alert`/`aria-live`, `fieldset`/`legend` nos rádios |
| PROT-C-14 | Baixo | "Limpar rascunho" apaga tudo sem confirmação e fica ao lado de "Voltar". | 1:1724, 2215-2223 | Perda acidental | Diálogo de confirmação |
| PROT-C-15 | Baixo | O CSS usa variáveis inexistentes neste arquivo (`--lav`, `--brown-dark`), copiadas do protótipo 2. | 1:1227, 1229, 1233 | Bordas e cor do rodapé caem no padrão | Tokens únicos no design system React |

### 3.2 Diagnóstico Inicial (PROT-D)

| ID | Severidade | Achado | Evidência | Impacto | Recomendação |
|---|---|---|---|---|---|
| PROT-D-01 | Crítico | CPF, telefone, diagnóstico de sono, uso de medicação, sinais de apneia, humor e Epworth são gravados **em texto claro no `localStorage` a cada tecla**. O TTL de 3 dias só é verificado quando a página é reaberta. | 2:1576-1577, 1702-1721, 1749-1758, 2074-2096, 1766 | Dado sensível de saúde (LGPD art. 5º, II, e art. 11) persistido no dispositivo, possivelmente corporativo ou compartilhado e acessível a qualquer script da origem | No React: nada de PII ou saúde em web storage. Rascunho no servidor, vinculado a token de convite, cifrado em repouso; no máximo o índice da etapa no cliente |
| PROT-D-02 | Crítico | A coleta acontece **antes** do consentimento: CPF, telefone e Q03 (diagnóstico) estão acima de Q05 e já são persistidos ao digitar. "Não aceito" bloqueia o avanço, mas não apaga o que foi salvo. | 2:1305-1347 vs 1358-1365; 2074-2076; 1909 | Tratamento de dado sensível sem consentimento prévio, específico e destacado (art. 11, I) | Tela de consentimento isolada e antes de qualquer campo; sem aceite, não coletar nem salvar nada; registrar a recusa sem PII |
| PROT-D-03 | Alto | O consentimento não é granular e não mostra o texto do termo: um único rádio para "Termo de Participação e Tratamento de Dados", sem link, versão, finalidades nem menção explícita a dados de saúde. Só o WhatsApp (Q06) é separado. | 2:1358-1365 | Consentimento genérico é nulo para dado sensível (art. 8º, §4º); relação de emprego exige cuidado extra com a voluntariedade | Termo versionado e exibido; aceites separados (participação, dados de saúde, contato por WhatsApp, uso agregado/pesquisa); revogação; registrar `versao`, `timestamp` e evidência |
| PROT-D-04 | Alto | Minimização: o CPF é obrigatório só "para identificação interna e vinculação ao cadastro". O mascaramento planejado expõe 6 dos 11 dígitos. | 2:1305-1311, 1902, 2013-2017 | Coleta de identificador forte sem necessidade demonstrada; aumenta o dano em caso de vazamento | Vincular pelo token do convite ou pelo telefone já validado. Se o CPF for indispensável (ex.: elegibilidade), guardar HMAC e cifrar o valor; justificar no RIPD |
| PROT-D-05 | Alto | Nada é enviado: o envio só apaga o rascunho e mostra "Diagnóstico enviado… Suas respostas foram registradas". Toda validação é client-side. | 2:2107-2114, 1544-1545 | O usuário acredita ter enviado; o backend precisa reimplementar todas as regras | `POST` idempotente com validação completa no servidor; tela de sucesso só após confirmação |
| PROT-D-06 | Alto | O aviso promete "recomendação de procurar avaliação profissional", mas não há regra para sinais de alerta (Q25/Q26 = Sim, Q03 com apneia, Epworth alto). | 2:1281, 1507-1517, 1829-1843 | Risco de segurança do participante (apneia ou sonolência ao volante sem orientação) e promessa não cumprida | Definir com a equipe científica as regras de alerta no backend (tabela de regras versionada) e a tela de orientação |
| PROT-D-07 | Médio | Epworth: os itens estão resumidos e parafraseados, embora o próprio texto exija aplicação integral da versão validada e licenciada. A pontuação parcial ("X de 24") aparece mesmo incompleta e sem interpretação. As opções mostram só dígitos. | 2:1522, 1579-1588, 1524, 1662-1671, 1840 | Invalida a comparação com a ESS-BR; questão de licença; pontuação parcial enganosa | Usar o texto licenciado exato, com instruções e rótulos de resposta; calcular o score no backend; mostrar o total só quando os 8 itens estiverem respondidos |
| PROT-D-08 | Médio | Bug: erros das condicionais (`q03diag`, `q23_outros`) chamam `fail($("q03cond"))`, que não é `.q`. O CSS só exibe `.q-error` dentro de `.q.has-error`, então a mensagem fica invisível. | 2:1906, 1935, 1138, 1325, 1495 | O usuário não sabe por que não avança | Marcar o `.q` pai ou ter um estado de erro por campo no React |
| PROT-D-09 | Médio | `stepComplete()` chama `validateStep()`, que tem efeitos colaterais (foco, scroll, toast), e o clique em "Continuar" chama `validateStep` de novo: toast duplicado. O painel final e o resumo revalidam as 5 etapas. | 2:1956-1960, 2104, 2109, 2007, 2028 | UX ruim; lógica de validação acoplada à UI | Validação pura (schema zod/yup) separada da apresentação |
| PROT-D-10 | Médio | Retomada frágil: se o usuário ignora "Retomar" e digita, `saveDraft` sobrescreve o rascunho anterior sem aviso. "Começar do zero" apaga sem confirmar. | 2:1288-1295, 2090-2096, 1749-1758, 2129-2136 | Perda de dados | Exigir a escolha (retomar ou descartar) antes de habilitar o formulário; confirmação |
| PROT-D-11 | Médio | Acessibilidade: os inputs de CPF e telefone não têm rótulo (`<p for="cpf">` não é `<label>`); os grupos de opção não têm `fieldset`/`legend` (só Q03 e ESS têm `role=radiogroup`, sem nome acessível); erros sem `aria-describedby`/`role=alert`; `.q-note` em `#9E9E9E` sobre branco (~2,7:1, abaixo de AA); a escala ESS anuncia só "0/1/2/3". | 2:1306, 1313, 1321, 1661, 1137, 1044, 1136, 1670 | Falha WCAG 1.3.1, 3.3.1, 1.4.3, 4.1.2 | `<label>` real, `fieldset`/`legend` por pergunta, erros associados, contraste ≥4,5:1, rótulo textual em cada ponto da escala |
| PROT-D-12 | Médio | Inconsistências de produto: Q06 = "Não" é aceito, mas o telefone continua obrigatório e a tela final promete "Você receberá pelo WhatsApp…"; Q12 tem opções sobrepostas ("Após 18h" e "Após 20h"); "Indiferente" em Q07 não é exclusivo; Q04 não prevê escala ou turno variável e se sobrepõe a "Trabalho em turno noturno" (Q23); Q03 não tem "Prefiro não informar" no nível principal. | 2:1366-1373, 1546, 1592, 1381, 1352-1354, 1489, 1322-1323 | Dados ambíguos; promessa inconsistente com a escolha do usuário | Revisar o catálogo com a equipe científica; se Q06 = Não, definir o canal alternativo |
| PROT-D-13 | Baixo | A máscara de telefone implementada (`**XX-**YYY`) não segue o padrão anunciado `**99-**99`. | 2:1316, 2019-2023 | Documentação divergente; possível exposição maior que a prevista | Uma única função de mascaramento no backend, com teste |
| PROT-D-14 | Baixo | "Copiar resumo" põe CPF e telefone mascarados e a pontuação Epworth na área de transferência. "Imprimir comprovante" imprime o painel. | 2:2025-2058, 2142 | Vazamento de dado de saúde por clipboard ou impressora compartilhada | Remover o Epworth do resumo copiável ou exigir ação explícita com aviso |
| PROT-D-15 | Baixo | Terminologia conflitante: "Diagnóstico Inicial" e "Diagnóstico enviado" versus "não produz diagnóstico". | 2:1262, 1277, 1544, 1281, 1567 | Risco regulatório e de expectativa (ato de saúde) | Renomear (ex.: "Avaliação inicial do sono", "Questionário T0") |
| PROT-D-16 | Baixo | As classes `int-time-row`, `int-label` e `int-input` não têm CSS (existe `.time-pair`, não usada). Não há validação de plausibilidade para Q08/Q09 (ex.: acordar = dormir). Mensagem sobrescrita pelo `msgOverride` nunca volta ao texto original. | 2:1391-1405, 1166-1167, 1883-1886 | Layout quebrado; dados implausíveis | Componente de horário; regra de duração (ex.: 2–16 h) com aviso |
| PROT-D-17 | Baixo | Google Fonts externo (mesmo caso de PROT-C-06). | 2:7 | Transferência de IP a terceiro | Self-host |

---

## 4. Implicações para o backend/API e o frontend React

### 4.1 Modelo de dados sugerido (derivado dos protótipos)

- **`empresa`**
  - `id`, `cnpj` (char(14), único, DV validado), `razao_social`, `nome_fantasia?`, `setor_atuacao` (enum dos 10 valores, ou `cnae_principal` real a decidir), `porte` (enum MEI/ME/EPP/Médio/Grande), `site_url?`, `telefone?`.
  - Endereço: `endereco` (o ideal é estruturar em `cep`, `logradouro`, `numero`, `bairro`, `municipio_ibge`, `uf`).
  - Logo: `logo_object_key`, `logo_sha256`, `logo_w`, `logo_h`.
  - `total_colaboradores` (int ≥1), `created_at`, `status`.
- **`empresa_setor`**: `id`, `empresa_id`, `nome` (único por empresa), `qtd_colaboradores` (int ≥1). Restrição: Σ qtd = `total_colaboradores`, verificada em transação.
- **`empresa_contato`**: `tipo` (RESPONSAVEL_PILOTO, DPO, TI?), `nome`, `cargo?`, `email`, `telefone?`. São dados pessoais e precisam de base legal (execução de contrato ou legítimo interesse).
- **`empresa_piloto_contexto`**: `tem_programa_bem_estar` (bool), `programa_bem_estar_nome?`, `whatsapp_restrito` (bool), `whatsapp_restricao_desc?`, `canais_comunicacao[]` (enum E-mail, Mural físico, Intranet, Grupos de WhatsApp, Outro, mais `canal_outro?`), `inicio_previsto` (date), `duracao_dias` (30/60/90 ou valor customizado).
- **`aceite`** (empresa e participante): `sujeito_tipo`, `sujeito_id`, `termo_codigo` (ex.: `DPA_CONTROLADORA_OPERADORA`, `USO_MARCA`, `COMUNICACAO_COLABORADORES`, `PARTICIPACAO`, `DADOS_SAUDE`, `CONTATO_WHATSAPP`), `termo_versao`, `aceito` (bool), `registrado_em`, `ip`, `user_agent`, `revogado_em?`.
- **`participante`**: `id`, `empresa_id`, `setor_id?`, `convite_token_hash`, `telefone_e164` (cifrado e com hash para busca), `cpf_hmac?` e `cpf_cifrado?` (só se a necessidade for confirmada), `turnos[]` (Q04), `janelas_contato[]` (Q07), `whatsapp_optin` (Q06, ou derivado de `aceite`).
- **`questionario` / `pergunta` / `opcao`** (seed): código estável (`Q01`…`Q26`, `ESS01`…`ESS08`), `bloco` (M0..M4 e os subblocos "Repercussões diurnas" e "Segurança e sinais de alerta"), `tipo` (texto, unica, multipla, hora_par, select), `obrigatoria`, `condicao` (ex.: `Q03 = SIM`), opções com `codigo` estável e `rotulo`, `exclusiva` (para "Nenhuma das opções") e `valor_numerico` (ESS 0–3). **Não usar o rótulo como chave**, ao contrário do protótipo.
- **`resposta_sessao`** (T0): `participante_id`, `questionario_versao`, `status` (RASCUNHO/ENVIADO), `etapa_atual`, `iniciado_em`, `enviado_em`, `expira_em` (TTL do rascunho no servidor). As **`resposta_item`** guardam `pergunta_codigo`, `opcao_codigo[]` ou `valor_texto` ou `valor_hora`. Por serem dados sensíveis: cifra em repouso, acesso só pela Morpheus e nunca pela empresa.
- **`escore`**: `sessao_id`, `instrumento` (`ESS`), `total` (0–24), `itens_respondidos`, `faixa?` (definida pela equipe científica, versionada), `calculado_em`.
- **`alerta_clinico`**: `sessao_id`, `regra_codigo` (ex.: Q26 = Sim, Q25 = frequentemente, ESS acima do limiar), `gerado_em`, `orientacao_enviada_em`.

### 4.2 Endpoints implícitos

| Método e rota | Uso | Validações server-side obrigatórias |
|---|---|---|
| `GET /api/cnpj/{cnpj}` | Autopreenchimento (hoje é mock) | DV do CNPJ, rate limit, cache, timeout; nunca sobrescrever sem confirmação na UI |
| `POST /api/empresas/logo` (multipart) | Upload da logo | Assinatura PNG, tamanho máximo, 1:1, ≥512 px, re-encode, sem SVG, antivírus opcional; devolve `object_key` |
| `POST /api/empresas` | Envio do cadastro | Todas as regras da seção 1.2: CNPJ único com DV; enums; e-mail e telefone (DDD); Σ setores = total; setores com qtd ≥1 e nomes únicos; condicionais bemestar/whats; `inicio ≥ hoje`; duração válida; aceites com versão do termo; idempotência |
| `PUT /api/empresas/rascunho` (opcional) | Rascunho no servidor em vez de `localStorage` | Autenticação, TTL |
| `GET /api/convites/{token}` | Abre o T0 a partir do link do WhatsApp | Token de uso único com expiração; devolve `empresa` e a sessão |
| `POST /api/t0/{sessao}/consentimentos` | Aceites antes de qualquer pergunta | Termo e versão vigentes; sem aceite de PARTICIPACAO e DADOS_SAUDE, bloquear a coleta |
| `PUT /api/t0/{sessao}/etapas/{n}` | Salvar rascunho por etapa (substitui o localStorage) | Validar só as perguntas da etapa; códigos de opção válidos; condicionais (Q03 → q03diag, Q23 "Outros" → texto, "Nenhuma" exclusiva) |
| `POST /api/t0/{sessao}/envio` | Envio final | Revalidar tudo; CPF com DV (se mantido); telefone 10–11 dígitos (normalizar para E.164); horários `HH:MM`; ESS com 8 itens de 0 a 3; calcular o escore e as regras de alerta **no servidor**; idempotência; marcar ENVIADO |
| `GET /api/t0/{sessao}/comprovante` | Comprovante | Sem dados de saúde, ou só com autenticação forte |
| `DELETE /api/participantes/{id}` e `POST …/revogar-consentimento` | Direitos do titular (art. 18) | Trilha de auditoria |
| `GET /api/empresas/{id}/indicadores` | Painel agregado da empresa | Supressão para n < k por setor ou turno; nunca expor respostas individuais |

### 4.3 Frontend React

- Não portar o shell `skip*`. Tokens visuais: roxo `#6B5B95`, lavanda `#D1C4E9`, sálvia `#99A98F` e demais, unificados (o protótipo 1 usa nomes em português e o 2 em inglês: 1_:1033-1048 vs 2_:1033-1049).
- Formulários com React Hook Form e um schema (zod) **compartilhado ou espelhado** com o backend: máscaras e DV de CNPJ e CPF, telefone, regras condicionais, exclusividade em Q23, soma dos setores.
- Proibir `dangerouslySetInnerHTML`. Prévia da logo por `URL.createObjectURL` e upload direto ao endpoint, sem base64 em storage.
- Rascunho: só no servidor. No cliente, no máximo a etapa atual. Nenhum CPF, telefone ou resposta de saúde em `localStorage`/`sessionStorage`.
- Fluxo do T0: tela de consentimento (termo versionado e aceites granulares) **antes** de Q01. A recusa leva a uma tela de saída sem coleta.
- Estados que faltam nos protótipos: carregando, erro de rede, envio duplicado, sessão expirada, convite inválido, CNPJ já cadastrado, recusa do termo, orientação de alerta clínico.
- Acessibilidade: `fieldset`/`legend` por pergunta, `<label>` em todos os inputs, erros com `aria-describedby` e `aria-invalid`, resumo de erros com foco, contraste AA, rótulos textuais na escala Epworth.
- Self-host da fonte Inter. CSP sem `unsafe-inline` (os protótipos usam `<script>` e `style=""` inline). Dependências de terceiros com SRI quando vierem de CDN.
