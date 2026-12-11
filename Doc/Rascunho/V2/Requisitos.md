# PRD \- INTEGRA Sono (MVP)

**Product Requirements Document \- Agente de IA conversacional no WhatsApp — Versão 2.3**

1. # **Histórico de revisões**

| Versão | Data | Descrição |
| :---- | :---- | :---- |
| 1.0 | — | Versão inicial do PRD do MVP INTEGRA Sono. |
| 2.0 | 09/12/2026 | Revisão com base nos três instrumentos web validados: Termo de Consentimento v1.0, Cadastro de Empresa v1.0 e Diagnóstico Inicial do Sono T0 v9. Reorganiza a jornada em dois canais (web e WhatsApp), cria o épico de cadastro da empresa, detalha o consentimento em 8 etapas com 3 aceites finais, especifica o instrumento T0 (25 itens \+ Escala de Epworth), atualiza regras de dados, privacidade, segurança, limites da IA, eventos analíticos e modelo de dados, e registra decisões pendentes e gaps de implementação. |
| 2.1 | 09/12/2026 | Remoção da coleta do nome do titular no Termo de Consentimento. O aceite passa a ser identificado exclusivamente pelo CPF, alinhando a etapa 8 ao texto da etapa 3 e ao princípio de minimização da LGPD. Resolve a decisão pendente correspondente e reduz o rol de decisões em aberto para sete. |
| 2.2 | 09/12/2026 | Decisão sobre titularidade dos dados: a empresa contratante passa a ser controladora e a Morpheus operadora, alinhando o Termo de Consentimento ao aceite do cadastro da empresa. Cria o Termo de Compromisso de Vedação de Acesso Individual, que transfere a proteção contra acesso individual do plano estrutural para o contratual e técnico, e fixa a regra de agregação n ≥ 10 como obrigação contratual. Retira o campo "unidade" do Termo de Consentimento. Resolve duas decisões pendentes, reduzindo o rol a cinco. |
| 2.3 | 09/12/2026 | Removida a cláusula 3 do Termo de Compromisso de Vedação de Acesso Individual, que fixava o acesso exclusivo a indicadores agregados com n ≥ 10, com renumeração das cláusulas seguintes; a regra de agregação permanece estabelecida no Termo de Consentimento, na US7.1 e nos requisitos não funcionais. Retirados do escopo os campos apetite, vontade de doces e atividade física, previstos na US3.2 mas ausentes no instrumento validado, com ajuste do objetivo correspondente e do modelo de dados. Resolve mais uma decisão pendente, reduzindo o rol a quatro. |

2. # **1\. Visão do Produto**

Uma experiência digital de educação e autopercepção que acompanha o colaborador pelo WhatsApp, ajudando a reconhecer hábitos, compreender padrões pessoais e experimentar pequenas mudanças para cuidar melhor do sono e da recuperação.

**Diferencial do produto:** integração entre a experiência noturna e o funcionamento percebido durante o dia, observando cinco dimensões interligadas: Sono, Energia, Cognição, Humor e Função, sempre separadamente, sem pontuação global e sem inferência causal.

3. # **2\. Objetivos e Não-Objetivos**

## **2.1 Objetivo principal**

Estimular a percepção e a melhoria de hábitos relacionados ao sono, acompanhando mudanças autorrelatadas ao longo de um ciclo de 30 dias.

## **2.2 Objetivos específicos**

1. Avaliação inicial de hábitos, qualidade percebida do sono e sonolência diurna.  
2. Acompanhamento de duração, despertares e recuperação ao acordar.  
3. Observação de humor, energia, cansaço, atenção e capacidade funcional percebida.  
4. Identificação de hábitos relevantes (cafeína, telas e horários irregulares).  
5. Educação científica acessível e estratégias de higiene do sono.  
6. Experimentos comportamentais de 7 dias.  
7. Devolutivas individuais e indicadores corporativos agregados, com privacidade.  
8. Avaliar aceitação, viabilidade e engajamento da agente de IA.  
9. Conformidade: gerar indicadores agregados e anonimizados que apoiem o inventário de riscos psicossociais do PGR (NR-1), sem exposição individual.

## **2.3 Não-objetivos (fora do escopo)**

* Diagnóstico de distúrbios do sono.  
* Prescrição de tratamentos.  
* Monitoramento de produtividade individual pela empresa.  
* Promessa de melhora causal de indicadores corporativos.  
* Ranking de saúde por funcionário, equipe ou gestor.  
* Wearables e integração com dispositivos (Etapa C).  
* Diagnóstico de condições de saúde mental, inclusive triagem de risco suicida, fora do escopo — nesses casos aplica-se apenas protocolo de acolhimento e encaminhamento.

4. # **3\. Arquitetura de Canais e Instrumentos Validados**

O v1 concentrava consentimento e avaliação inicial no WhatsApp. Os três instrumentos validados definem execução em formulários web guiados pela MIA, com o WhatsApp reservado a interações curtas. A jornada passa a ser híbrida, e esta seção prevalece sobre qualquer indicação anterior de canal.

| Instrumento | Canal | Etapas / estrutura | Quem preenche | Momento |
| :---- | :---- | :---- | :---- | :---- |
| Cadastro da Empresa (v1.0) | Web | 5 etapas | Empresa contratante (RH / responsável do piloto) | Antes do convite aos colaboradores |
| Termo de Consentimento (v1.0) | Web, link enviado no convite | 8 etapas | Colaborador | Dia 0, antes de qualquer coleta de dado pessoal |
| Diagnóstico Inicial do Sono (T0, v9) | Web, com retomada de rascunho | 5 módulos, 25 itens \+ 8 itens da Escala de Epworth | Colaborador | Dias 1 a 3 |
| Check-ins, INTEGRA Edu, INTEGRA Care e experimentos de 7 dias | WhatsApp (Meta Cloud API) | Interações curtas de até 3 a 4 variáveis | Colaborador | Semanas 1 a 4 |
| Reavaliação (T1) | Web | Mesmos instrumentos do T0 | Colaborador | Semana 4 |

Regras:

* (a) Formulários longos nunca são aplicados no WhatsApp.  
* (b) Todo instrumento web é acessível por link individual e não exige instalação de aplicativo.  
* (c) A versão do instrumento aplicada é registrada e imutável após o envio.  
* (d) O preenchimento parcial é retomável.

5. # **4\. Jornada do Colaborador e da Empresa**

| Etapa | Período | Canal | Descrição |
| :---- | :---- | :---- | :---- |
| Cadastro da empresa | Antes do Dia 0 | Web | Empresa informa identificação, estrutura de setores, responsável do piloto, DPO, contexto, duração e aceites de conformidade. |
| Dia 0 — Convite e consentimento | Dia 0 | Web | Convite com link individual; apresentação da finalidade, privacidade e voluntariedade; 8 etapas do Termo de Consentimento conduzidas pela MIA, com aceite eletrônico registrado em versão, data e hora. |
| INTEGRA Scan Sono (T0) | Dias 1 a 3 | Web | Avaliação inicial em 5 módulos (consentimento e contexto, hábitos e rotina, qualidade e repercussões diurnas, contexto pessoal e sinais de alerta, Escala de Epworth), com retomada. |
| INTEGRA Edu | Semanas 1 e 2 | WhatsApp | Palestra corporativa, quiz e microconteúdos educativos. |
| INTEGRA Care | Semanas 2 e 3 | WhatsApp | Check-ins, estratégias personalizadas, Modo Desaceleração Noturna e experimento comportamental de 7 dias. |
| INTEGRA Impact | Semana 4 | Web \+ WhatsApp | Reavaliação (T1), tendências por dimensão, devolutiva individual e indicadores agregados. |

**Regra transversal:** a jornada funciona mesmo sem resposta diária; não há penalização de ausências, sequências obrigatórias nem mensagens que gerem culpa.

6. # **5\. Épicos e User Stories**

## **5.1 ÉPICO E0 — Cadastro da Empresa e Governança do Piloto**

História: Como responsável da empresa contratante, quero cadastrar a organização em um formulário guiado, para configurar o piloto com dados oficiais, escopo de setores e conformidade.

Prioridade: Essencial.

Critérios de aceite:

* Formulário em 5 etapas com stepper e salvamento automático de rascunho.  
* CNPJ validado por dígitos verificadores, com preenchimento assistido dos dados cadastrais.  
* A soma de colaboradores por setor deve ser igual ao total informado, com bloqueio de avanço em caso de divergência.  
* Logo obrigatória em PNG quadrada, com no mínimo 512×512 px.  
* Ao menos um setor cadastrado.  
* Três aceites obrigatórios para envio.  
* Resumo final editável antes do envio.  
* A conclusão gera o registro da campanha e libera a geração de convites.

## **5.2 ÉPICO E1 \- Onboarding, Consentimento e Preferências (RF1, RF2)**

### **US1.1 — Termo de Consentimento em 8 etapas**

| ID | US1.1 |
| :---- | :---- |
| História | Como colaborador convidado, quero compreender e aceitar o Termo de Consentimento em etapas guiadas pela MIA, para decidir com clareza e segurança se participo do programa. |
| Prioridade | Essencial |

Critérios de aceite:

* O termo é apresentado em 8 etapas navegáveis, cada uma com narrativa da MIA em linguagem simples e o texto oficial disponível em bloco expansível.  
* Barra de progresso com a indicação "Etapa X de 8".  
* Não é possível avançar sem marcar os três aceites finais.  
* O aceite registra CPF, data, hora e versão do termo (v1.0); o comprovante é imprimível e copiável e exibe o CPF mascarado; o nome do titular não é coletado em nenhuma etapa.  
* É emitido comprovante imprimível e copiável.  
* Nenhum dado pessoal é coletado antes do aceite.  
* A revogação por palavra-chave é imediata e não notifica o gestor.

### **US1.2 \- Preferências de mensagens**

| ID | US1.2 |
| :---- | :---- |
| História | Como participante, quero configurar horários, frequência e pausa das mensagens, para que o bot respeite minha rotina. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Horário de desaceleração e janela de sono configuráveis.  
2) Lembretes ativáveis e desativáveis individualmente.  
3) Nenhum lembrete é enviado em horário incompatível com a rotina informada, inclusive para trabalhadores noturnos.  
4) O comando de pausa interrompe os envios imediatamente.  
* O horário preferido de resposta é coletado no T0: manhã (6h–12h), tarde (12h–18h), noite (18h–22h) ou indiferente.  
* A janela escolhida limita todo envio.  
* "Indiferente" deve ser mutuamente exclusivo com as demais opções.  
* Nenhum lembrete é enviado fora da janela, inclusive para trabalhadores noturnos.

## **5.3 ÉPICO E2 \- INTEGRA Scan Sono (RF3, RF4)**

### **US2.1 — Scan modular web com retomada**

| ID | US2.1 |
| :---- | :---- |
| História | Como participante, quero responder à avaliação inicial em módulos web curtos, com retomada, para não sobrecarregar minha rotina. |
| Prioridade | Essencial |

Critérios de aceite:

* Estrutura em 5 módulos conforme a seção 6.3.  
* 25 itens obrigatórios, com validação por módulo.  
* Rascunho persistido com prazo de retomada de 3 dias.  
* Opção explícita de retomar ou começar do zero.  
* Conclusão registrada pelo evento t0\_completed.  
* Retomada do módulo exato em que o participante parou.  
* O scan cobre as dimensões efetivamente instrumentadas nos itens da seção 6.3 (regularidade de horários, latência, continuidade, duração estimada, qualidade percebida, recuperação, sonolência, humor, clareza mental e concentração no trabalho, cafeína, telas, ambiente de dormir, contexto pessoal, preocupações antes de dormir e sinais de alerta).

### **US2.2 \- Epworth autorizada**

| ID | US2.2 |
| :---- | :---- |
| História | Como participante, quero responder à Escala de Sonolência de Epworth na versão brasileira validada, para que minha sonolência habitual seja avaliada com instrumento reconhecido. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Aplicada no Scan (T0) e reaplicada no encerramento (T1).  
2) Pontuação de 0 a 24 calculada conforme a versão aprovada pelo responsável científico.  
3) A IA explica o resultado como medida autorrelatada, sem comunicar diagnóstico de apneia, insônia ou outros distúrbios.  
4) A escala não é repetida diariamente; a sonolência cotidiana usa uma pergunta breve separada.  
* Aplicação integral dos 8 itens da versão brasileira validada, com instruções, opções de resposta, licença e condições de reprodução respeitadas.  
* Pontuação de 0 a 24 calculada automaticamente e exibida como "X de 24"; a faixa interpretativa é definida pela equipe científica.  
* A pontuação da Epworth não é repetida nos check-ins diários.

## **5.4 ÉPICO E3 \- Check-ins Diários (RF5, RF6, RF7)**

### **US3.1 \- Check-in matinal**

| ID | US3.1 |
| :---- | :---- |
| História | Como participante, quero registrar como acordei em menos de 1 minuto, para acompanhar meu sono sem esforço. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Perguntas: horas dormidas (estimativa), qualidade percebida (Boa/Razoável/Ruim), sensação de recuperação (Descansado/Um pouco cansado/Muito cansado) e humor ao despertar.  
2) Conclusão em 30 a 60 segundos nos testes de usabilidade.  
3) Se o sono for ruim, pergunta adicional opcional sobre dificuldade para adormecer ou despertares, sem exigir resposta completa.  
4) A data da noite avaliada é preservada mesmo com resposta no dia seguinte.  
5) Evento checkin\_completed registrado.  
* O check-in matinal usa as mesmas escalas do T0 para permitir comparação T0–T1: qualidade (Boa/Razoável/Ruim) e recuperação (Descansado/Um pouco cansado/Muito cansado).

### **US3.2 \- Check-in diurno opcional**

| ID | US3.2 |
| :---- | :---- |
| História | Como participante, quero registrar como estou funcionando durante o dia, em dias alternados, para observar padrões de energia e atenção. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Variáveis do escopo (energia, sonolência, humor, concentração, raciocínio, cansaço interferindo nas atividades) distribuídas ao longo da semana.  
2) No máximo 3 a 4 variáveis por interação.  
3) Interação opcional, sem cobrança por ausência.

### **US3.3 \- Check-in noturno e hábitos**

| ID | US3.3 |
| :---- | :---- |
| História | Como participante, quero registrar cafeína, telas e desaceleração à noite, para entender o que pode interferir no meu sono. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Perguntas: cafeína nas últimas horas (quantidade e horário), tempo de tela antes de dormir, momento de desaceleração e oferta de estratégia breve.  
2) Horário escolhido pelo participante.  
3) A conversa não estimula o uso prolongado do celular.  
4) Registro de hábitos e de contexto ocupacional (turno, deslocamento) no scan inicial e quando houver mudança.  
* O "Modo Desaceleração Noturna" é um recurso nomeado do programa, oferecido no check-in noturno como estratégia breve guiada pela MIA.

## **5.5 ÉPICO E4 \- INTEGRA Care e Edu (RF8, RF-10)**

### **US4.1 \- Biblioteca de estratégias**

| ID | US4.1 |
| :---- | :---- |
| História | Como participante, quero receber estratégias breves de sono aprovadas cientificamente, para agir sobre o que observo. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Estratégias do escopo: desconexão digital, ritual de desaceleração, regularidade e luz natural, cafeína e hábitos noturnos.  
2) Cada conteúdo registra tema, evidência, versão e responsável científico.  
3) O conteúdo diferencia evidência, hipótese e "Ainda Não Sabemos" (princípio Mito/Evidência/Ainda Não Sabemos).  
4) Evento content\_viewed registrado.

### **US4.2 \- Personalização com transparência**

| ID | US4.2 |
| :---- | :---- |
| História | Como participante, quero entender por que recebi uma sugestão, para confiar no programa. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Regras de personalização implementadas conforme tabela do escopo: sono curto recorrente \- educação sobre duração e regularidade; dificuldade para desconectar \- ritual breve e redução de estímulos; cafeína próxima ao sono \- experimento de ajuste de horário; sono irregular \- observação de consistência; cansaço diurno \- estratégia breve e avaliação de orientação profissional; sonolência com risco ocupacional \- mensagem de segurança prioritária; queixas persistentes \- sugestão de avaliação profissional; registros insuficientes \- pedido de observações sem conclusões.  
2) Toda sugestão permite a pergunta "Por que estou recebendo isso?", com resposta que esclarece o gatilho e nega diagnóstico.  
3) A IA não gera conteúdo fora das regras aprovadas.  
* Enquetes, quizzes e microexperimentos são registrados como dados de engajamento, conforme o Termo de Consentimento.

## **5.6 ÉPICO E5 \- Experimentos de 7 Dias (RF9)**

### **US5.1 \- Criar experimento**

| ID | US5.1 |
| :---- | :---- |
| História | Como participante, quero escolher uma microação de sono com meta e lembretes, para testar o que cabe na minha rotina. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Estratégias oferecidas: reduzir telas antes de dormir, ritual de desaceleração, observar horário da última cafeína, horários MIAs consistentes e momento de relaxamento.  
2) Meta configurável em 3, 5 ou 7 dias.  
3) Lembretes opcionais e configuráveis.  
4) Plano exibido antes da confirmação.  
5) Eventos experiment\_started, experiment\_logged e experiment\_finished registrados.

### **US5.2 \- Registrar e avaliar**

| ID | US5.2 |
| :---- | :---- |
| História | Como participante, quero registrar diariamente Sim/Parcialmente/Não e decidir ao final, para aprender sem culpa. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Registro diário de uma pergunta, com opção de comentário sobre dificuldade ou benefício.  
2) Ausência não gera penalidade nem sequência perdida; mensagem de não cumprimento sem culpa: "Experimentos servem para descobrir o que cabe \- ou não cabe \- na rotina".  
3) A avaliação final pergunta se a estratégia coube na rotina e se o participante prefere manter, adaptar ou experimentar outra.  
4) O experimento não é apresentado como ensaio clínico nem atribui causalidade.

## **5.7 ÉPICO E6 \- Insights e Panorama Individual (RF-11, RF-12)**

### **US6.1 \- Panorama semanal**

| ID | US6.1 |
| :---- | :---- |
| História | Como participante, quero ver minhas tendências de sono por dimensão, para compreender meus padrões. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Indicadores separados por dimensão: duração estimada, média de noites válidas, regularidade (variação de horários), qualidade percebida, recuperação matinal, despertares noturnos, sonolência diurna, energia, humor, fadiga, concentração, funcionamento no trabalho, cafeína, tempo de tela, hábitos de desaceleração e experimentos.  
2) Cada indicador exibe período, número de registros e limitações dos dados.  
3) Nenhuma pontuação global de saúde.  
4) Associações só são exibidas com quantidade mínima de registros (regra científica a definir) e em linguagem de associação ("apresentaram", nunca "causaram").  
5) A métrica oportunidade vs. duração do sono é apresentada como observação, sem diagnóstico de eficiência.  
* Todo indicador exibe o número de registros que o compõe.

### **US6.2 \- Reavaliação T1 e devolutiva**

| ID | US6.2 |
| :---- | :---- |
| História | Como participante, quero comparar meu início e meu fim de ciclo, para ver minha evolução autorrelatada. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Reaplicação da Epworth e dos instrumentos definidos no encerramento.  
2) A comparação T0–T1 considera perdas de acompanhamento e diferenças de participação.  
3) A devolutiva individual distingue evolução autorrelatada de impacto causal.  
4) Evento reassessment\_completed registrado.  
* Exibições por recorte respeitam o limite mínimo de 10 participantes.

## **5.8 ÉPICO E7 \- INTEGRA Impact e Painéis (RF-13, RF-15)**

### **US7.1 \- Painel corporativo agregado**

| ID | US7.1 |
| :---- | :---- |
| História | Como gestor da empresa contratante, quero visualizar indicadores agregados do programa, para acompanhar adesão e tendências sem acessar dados individuais. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Indicadores por grupo: alcance (convidados/ativos), adesão (percentual de conclusão do scan), engajamento (check-ins e continuidade), educação (palestra e quiz), experimentação (iniciados/concluídos), sono (tendências agregadas de duração e qualidade), recuperação, sonolência, funcionamento e aceitação (satisfação e facilidade).  
2) Tamanho mínimo de grupo fixo em 10 participantes (n ≥ 10), com supressão automática de recortes menores e proteção contra reidentificação por filtros.  
3) Nenhum registro individual; nenhum ranking de saúde, produtividade ou sono.  
4) Comparação T0–T1 com tratamento de perdas documentado.  
5) O acesso da empresa ao painel é condicionado à assinatura do Termo de Compromisso de Vedação de Acesso Individual; sem assinatura ativa, o painel permanece bloqueado.  
6) Toda tentativa de recorte que resultaria em grupo menor que 10 participantes é bloqueada e registrada como evento de auditoria, não apenas exibida como vazia.

### **US7.2 \- Painel administrativo e perfis**

| ID | US7.2 |
| :---- | :---- |
| História | Como administrador INTEGRA, quero configurar campanhas, conteúdos e fluxos com permissões e auditoria, para operar o programa com governança. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Quatro perfis de acesso definidos no Termo: colaborador; empresa contratante com agregados; responsável científico/admin INTEGRA; DPO/admin técnico, com permissões distintas.  
2) Trilha de auditoria de acessos e alterações.  
3) Gestão de consentimentos versionada.  
* O perfil "profissional assistencial autorizado", previsto no v1, permanece como decisão pendente (seção 11).

## **5.9 ÉPICO E8 \- Segurança, Encaminhamento e Limites da IA (RF-14 e RNFs)**

### **US8.1 — Orientação e protocolo de segurança**

| ID | US8.1 |
| :---- | :---- |
| História | Como participante, quero receber orientação segura e acolhedora quando houver sinais de alerta, para buscar avaliação profissional sem me sentir diagnosticado pelo programa. |
| Prioridade | Essencial |

Critérios de aceite:

* Sinais de alerta (sonolência ao dirigir ou operar equipamentos, pausas respiratórias observadas, sensação de sufocamento ou engasgo noturno, ronco intenso frequente, queixas persistentes) acionam mensagens de segurança previamente aprovadas e convite à avaliação profissional.  
* A menção a autolesão ou ideação suicida aciona protocolo imediato de acolhimento, com indicação de CVV (188), SAMU (192) e orientação de contato com a equipe de saúde.  
* O sistema nunca se apresenta como serviço de emergência.  
* Os encaminhamentos são registrados com a orientação apresentada, o motivo e o estado, sem presumir atendimento realizado.

### **US8.2 — Limites da IA**

| ID | US8.2 |
| :---- | :---- |
| História | Como participante, quero saber o que a IA pode e o que não pode fazer no programa, para confiar nas mensagens que recebo. |
| Prioridade | Essencial |

Critérios de aceite:

| ID | US8.2 |
| :---- | :---- |
| História | Como gestor do produto, quero que a IA opere apenas dentro de regras aprovadas, para garantir segurança científica e jurídica. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Proibições absolutas implementadas e testadas: diagnosticar apneia, insônia, depressão ou qualquer condição; atribuir causalidade; prescrever ou modificar tratamentos; encaminhar dados individuais à empresa; garantir monitoramento de emergências.  
2) Fluxos alternativos para mensagens não compreendidas, indisponibilidade de serviços e falhas de envio.  
3) Cada interação registra tipo, contexto autorizado, regra acionada e resultado.  
* A IA opera com regras determinísticas e conteúdo cientificamente aprovado.  
* Em interações abertas, o modelo de linguagem recebe apenas o texto necessário, sem dados identificáveis.  
* Toda sugestão personalizada oferece a opção "Por que estou recebendo isso?", com explicação do gatilho.  
* É proibido usar qualquer dado ou indicador do programa para fins discriminatórios, punitivos, rankings ou avaliação de desempenho individual (art. 6º, IX, da LGPD).  
* As mensagens no WhatsApp adotam minimização de conteúdo, sem nomes de doenças nem escores clínicos.

7. # **6\. Especificação dos Instrumentos Validados**

## **6.1 Termo de Consentimento (v1.0)**

| Etapa | Título | Conteúdo registrado |
| :---- | :---- | :---- |
| 1 | Voluntariedade | Participação 100% voluntária; recusa ou revogação sem penalidade, cobrança, avaliação negativa ou consequência trabalhista; ausências não penalizadas. |
| 2 | Agentes de tratamento | Controladora: a empresa contratante, na qualidade de empregadora, responsável pelas decisões sobre o tratamento no âmbito do PGR (NR-1). Operadora: MORPHEUS IA SERVICOS E PRODUTOS DE TECNOLOGIA LTDA, CNPJ 69.441.290/0001-05, que trata os dados conforme as instruções da controladora. Encarregado (DPO): o indicado pela controladora no cadastro da empresa (art. 41 da LGPD), com canal de privacidade da operadora em contato@morpheus.com.br. A controladora assina, no cadastro da empresa, o Termo de Compromisso de Vedação de Acesso Individual. |
| 3 | Dados coletados | Identificação e contexto ocupacional em armazenamento separado: CPF, telefone celular (WhatsApp), faixa etária (sem data de nascimento completa), setor, turno. Dados sensíveis (art. 5º, II): T0/T1 (continuidade do sono, ambiente do quarto, sinais de alerta, contexto pessoal, preocupações antes de dormir, Epworth); check-ins (horários e duração estimada, qualidade, recuperação, sonolência, energia, humor, fadiga, concentração, cafeína e álcool, telas, desaceleração, funcionamento percebido); engajamento educativo (enquetes, quizzes, microexperimentos de 7 dias, Modo Desaceleração Noturna); preferências de contato. |
| 4 | Finalidades e bases legais | (a) Avaliação, check-ins, quizzes, experimentos e devolutivas: consentimento específico e destacado (art. 11, I); (b) indicadores agregados e anonimizados para o inventário de riscos psicossociais do PGR (NR-1): dados anonimizados (art. 12\) e obrigação legal (art. 11, II, a); (c) auditoria, logs, segurança e prevenção a fraudes: obrigação legal e exercício regular de direitos (art. 11, II, a e d). |
| 5 | Perfis de acesso e pseudonimização | pseudo\_id separado da identificação direta; colaborador vê apenas seus registros; empresa vê apenas agregados com n ≥ 10; responsável científico sem identificação direta vinculada a dados de saúde; DPO/admin técnico vê trilhas de auditoria, não conteúdo de saúde. A vedação de acesso individual pela empresa é reforçada pelo Termo de Compromisso de Vedação de Acesso Individual, com previsão de sanção, e por trilha de auditoria imutável de qualquer tentativa de acesso. |
| 6 | Canal, IA e segurança | API oficial do WhatsApp Business (Meta Cloud API), com a Meta apenas como infraestrutura de mensageria; janela de 24 horas com modelos pré-aprovados para opt-in; limites da IA; TLS 1.3 em trânsito e AES-256 em repouso; RBAC, MFA, menor privilégio e auditoria imutável; comunicação de incidentes à ANPD pela controladora, com apoio da operadora, em até 3 dias úteis (Resolução CD/ANPD nº 15/2024); proibição de uso discriminatório (art. 6º, IX). |
| 7 | Natureza e limites | Não realiza diagnóstico clínico, não estabelece relação causal entre sono e desempenho, não prescreve medicamentos, não substitui atendimento médico ou psicológico, não funciona como serviço de emergência; protocolo de risco com CVV 188 e SAMU 192\. |
| 8 | Direitos, retenção e aceite | Palavras-chave MEUS DADOS, PAUSAR e SAIR; retenção: ciclo do piloto inicialmente de 30 dias, extensível até 12 semanas, com exclusão ou anonimização conforme o RIPD e manutenção apenas de séries agregadas para o PGR (NR-1); três aceites finais obrigatórios (termo, voluntariedade, autorização de contato por WhatsApp); identificação do titular exclusivamente pelo CPF, armazenado cifrado e exibido apenas de forma mascarada (\*\*\*.999.999-\*\*); o nome não é coletado; comprovante com data, hora e versão. |

**Nota em destaque: as palavras-chave de atendimento são MEUS DADOS, PAUSAR e SAIR — o v1 previa apenas "sair". O Termo não coleta o nome do titular: o aceite é vinculado ao CPF, o que torna a etapa 8 coerente com o texto da etapa 3 e com o princípio de minimização.**

## **6.2 Cadastro da Empresa (v1.0)**

| Etapa | Campo | Regra |
| :---- | :---- | :---- |
| 1 Identificação | CNPJ | 14 dígitos, validação dos dois dígitos verificadores, máscara 00.000.000/0000-00, busca assistida dos dados cadastrais |
| 1 Identificação | Razão social | obrigatório |
| 1 Identificação | Nome fantasia | opcional |
| 1 Identificação | Setor de atuação (CNAE principal) | obrigatório; opções: Tecnologia da Informação, Saúde, Educação, Indústria, Comércio, Serviços Financeiros, Serviços, Agronegócio, Poder Público, Outro |
| 1 Identificação | Porte | obrigatório; MEI, ME, EPP, Médio, Grande |
| 1 Identificação | Site institucional | opcional, URL completa com https\:// |
| 1 Identificação | Telefone institucional | opcional, 10 ou 11 dígitos |
| 1 Identificação | Endereço da sede | opcional (rua, número, bairro, cidade/UF) |
| 1 Identificação | Logo | obrigatório; PNG; proporção 1:1; mínimo 512×512 px; pré-visualização e mensagem de erro específica por tipo, proporção e resolução |
| 2 Estrutura | Total de colaboradores | obrigatório, mínimo 1 |
| 2 Estrutura | Setores (nome \+ quantidade) | ao menos um setor com nome e quantidade maior que zero; soma deve ser igual ao total, com indicador visual de conferência e bloqueio de avanço em caso de divergência |
| 3 Contato e governança | Responsável pelo piloto (nome, cargo, e-mail, telefone) | todos obrigatórios; e-mail válido; telefone com 10 ou 11 dígitos |
| 3 Contato e governança | DPO da empresa (nome, e-mail) | obrigatórios; e-mail válido |
| 4 Contexto | Programa de bem-estar ou saúde ocupacional existente | Sim/Não obrigatório; se Sim, nome do programa obrigatório |
| 4 Contexto | Restrição de uso de WhatsApp corporativo | Sim/Não obrigatório; se Sim, descrição obrigatória |
| 4 Contexto | Canais de comunicação interna | múltipla escolha: E-mail, Mural físico, Intranet, Grupos de WhatsApp, Outro |
| 4 Contexto | Expectativa de início do piloto | data obrigatória |
| 4 Contexto | Duração do piloto | 30, 60, 90 dias ou Outro; padrão 90 |
| 5 Conformidade | Aceite do termo de tratamento de dados | obrigatório (empresa como controladora; Morpheus como operadora) |
| 5 Conformidade | Autorização de uso do logo e do nome da empresa | obrigatório |
| 5 Conformidade | Declaração de comunicação aos colaboradores | obrigatório |
| 5 Conformidade | Resumo do cadastro | exibição de todos os campos antes do envio, com retorno editável a qualquer etapa |

**Nota: rascunho salvo automaticamente durante o preenchimento.**

## **6.3 Diagnóstico Inicial do Sono (T0, v9)**

| Item | Pergunta | Tipo / opções |
| :---- | :---- | :---- |
| **Módulo 0 — Consentimento e contexto** |  |  |
| Q01 | Gênero | Feminino, Masculino, Não binário, Outro, Prefiro não informar |
| Q02 | Faixa etária | Menos de 18 anos, 18 a 24, 25 a 34, 35 a 44, 45 a 54, 55 a 64, 65 anos ou mais |
| Q03 | CPF do participante | 11 dígitos com validação; exibido mascarado como \*\*\*.999.999-\*\* |
| Q04 | Telefone celular (WhatsApp) | 10 ou 11 dígitos; exibido mascarado como \*\*99-\*\*99 |
| Q05 | Turno de trabalho habitual | múltipla escolha: Manhã, Tarde, Noite |
| Q06 | Horário preferido para responder mensagens | múltipla escolha: Manhã (6h–12h), Tarde (12h–18h), Noite (18h–22h), Indiferente |
| **Módulo 1 — Hábitos e rotina de sono** |  |  |
| Q07 | Horário de dormir e acordar em dias úteis | dois seletores de hora em intervalos de 30 minutos |
| Q08 | Horário de dormir e acordar no fim de semana | dois seletores de hora |
| Q09 | Tempo médio para adormecer | Menos de 15 minutos, De 15 a 30 minutos, De 30 a 60 minutos, Mais de 1 hora |
| Q10 | Frequência de despertares noturnos | Nunca, 1 a 2 vezes por semana, 3 a 4 vezes por semana, Quase todas as noites |
| Q11 | Horário da última cafeína do dia | Não consumo, Antes das 12h, Entre 12h e 18h, Após 18h, Após 20h |
| Q12 | Doses de cafeína por dia | Nenhuma, 1 a 2, 3 a 4, 5 ou mais |
| Q13 | Tempo de telas antes de se preparar para dormir | Menos de 30 minutos, De 30 a 60 minutos, De 1 a 2 horas, Mais de 2 horas |
| **Módulo 2 — Qualidade percebida, recuperação e repercussões diurnas** |  |  |
| Q14 | Avaliação da qualidade do sono | Boa, Razoável, Ruim |
| Q15 | Sensação ao acordar | Descansado, Um pouco cansado, Muito cansado |
| Q16 | Manhãs com sensação de descanso na última semana | Nenhuma, 1 a 2 manhãs, 3 a 4 manhãs, 5 ou mais manhãs |
| Q17 | Estado de humor predominante | Bem-disposto, Tranquilo, Irritado, Desanimado |
| Q18 | Clareza mental e concentração no trabalho | Boa, Oscilando, Difícil |
| **Módulo 3 — Contexto pessoal, ambiente e sinais de alerta** |  |  |
| Q19 | Despertar precoce com dificuldade de voltar a dormir | Nunca, Às vezes, Frequentemente, Sempre |
| Q20 | Luminosidade do ambiente de dormir | Adequada, Um pouco clara, Muito clara |
| Q21 | Ruído do ambiente de dormir | Silencioso, Ruído moderado, Muito ruidoso |
| Q22 | Condições aplicáveis à rotina | múltipla escolha: Filhos pequenos, Cuidado de familiares, Trabalho em turno noturno, Duas ou mais jornadas, Faço uso de medicações, Outros (informar), Nenhuma das opções; "Nenhuma" é exclusiva; "Outros" abre campo de descrição obrigatório |
| Q23 | Pensamentos recorrentes ou dificuldade de desconectar do trabalho antes de dormir | Nunca, Às vezes, Frequentemente, Sempre |
| Q24 | Relato de ronco intenso | Não, Não sei, Sim ocasionalmente, Sim frequentemente |
| Q25 | Pausas respiratórias observadas ou despertar com sufocamento/engasgo | Não, Não sei, Sim |
| **Módulo 4 — Escala de Sonolência de Epworth** |  |  |
| ESS-01 | Sentado lendo | 0 a 3 |
| ESS-02 | Assistindo televisão | 0 a 3 |
| ESS-03 | Sentado, inativo, em local público | 0 a 3 |
| ESS-04 | Como passageiro em veículo por uma hora, sem parar | 0 a 3 |
| ESS-05 | Deitado para descansar à tarde, quando as circunstâncias permitem | 0 a 3 |
| ESS-06 | Sentado conversando com alguém | 0 a 3 |
| ESS-07 | Sentado tranquilamente após o almoço, sem álcool | 0 a 3 |
| ESS-08 | Em veículo parado temporariamente no trânsito | 0 a 3 |

Escala: 0 \= nenhuma chance; 1 \= pequena chance; 2 \= chance moderada; 3 \= grande chance. Total de 0 a 24, calculado pelo sistema.

Regras transversais:

* Todos os itens são obrigatórios para conclusão do módulo.  
* Erros exibidos por item, com foco no primeiro campo inválido.  
* Rascunho com prazo de retomada de 3 dias.  
* A conclusão gera resumo com módulos concluídos, pontuação Epworth e data.

## **6.4 Termo de Compromisso de Vedação de Acesso Individual**

## **Instrumento assinado eletronicamente pela empresa contratante no ato do cadastro, como condição para ativação da campanha. Existe porque a empresa, ao assumir o papel de controladora, passa a deter em tese o direito de acesso aos dados que trata; a proteção do colaborador deixa de ser estrutural e passa a depender de obrigação contratual, controles técnicos e auditoria.**

| Cláusula | Conteúdo |
| :---- | :---- |
| 1 Objeto | A controladora compromete-se a não acessar, solicitar, consultar, copiar, armazenar ou utilizar dados individuais de participantes, em nenhum formato. |
| 2 Escopo da vedação | Vedado o acesso a respostas de itens, escores de Epworth, check-ins, conversas, registros de experimentos e qualquer dado pseudonimizado que permita reidentificação. |
| 3 Proibição de uso | Vedado usar dados ou indicadores para fins discriminatórios, punitivos, rankings ou avaliação de desempenho individual, nos termos do art. 6º, IX, da LGPD. |
| 4 Tentativas de acesso | Vedado solicitar à operadora acesso individual por qualquer canal, inclusive informal; pedidos dessa natureza devem ser recusados pela operadora e registrados. |
| 5 Controles técnicos | O acesso é limitado por RBAC, MFA, menor privilégio e trilha de auditoria imutável; tentativas de acesso individual são bloqueadas e registradas. |
| 6 Auditoria e transparência | A operadora audita acessos e reporta ao DPO da controladora; o participante pode solicitar o histórico de acessos aos seus dados. |
| 7 Sanção e rescisão | O descumprimento caracteriza violação contratual e da LGPD, autoriza suspensão imediata do acesso ao painel e rescisão da campanha, sem prejuízo das responsabilidades civil e administrativa. |
| 8 Vigência | A obrigação vigora durante o tratamento e permanece após o encerramento da campanha, enquanto houver dados sob guarda. |

* O compromisso é versionado e sua versão assinada é vinculada à campanha.  
* A recusa em assiná-lo impede a ativação da campanha.  
* O Termo de Consentimento do colaborador cita o compromisso como garantia.  
* O descumprimento é tratado como incidente de segurança e segue o fluxo de comunicação à ANPD quando houver risco aos titulares.  
* A regra de recorte mínimo de 10 participantes não integra o compromisso: permanece estabelecida no Termo de Consentimento (etapa 5), na US7.1 e nos requisitos não funcionais, e é aplicada tecnicamente pelo painel, que suprime automaticamente recortes menores.

8. # **7\. Gaps de Implementação dos Protótipos**

Os três instrumentos estão validados como experiência de interface, mas ainda não possuem persistência em backend. Antes do desenvolvimento, os pontos abaixo devem ser resolvidos.

* Submissão simulada: nenhum dos três instrumentos envia dados a um servidor; a persistência ocorre apenas no navegador (chaves locais de rascunho). É necessário especificar API de submissão, autenticação por link individual e trilha de auditoria do aceite.  
* Busca de CNPJ: o preenchimento assistido retorna dados fixos de exemplo; deve ser substituído por integração real com base cadastral oficial.  
* Comprovante do consentimento: hoje é gerado apenas no cliente; deve ser emitido e arquivado no servidor com versão, data e hora.  
* Modelo de dados do T0: os identificadores internos dos itens não são consistentes entre pergunta e campo (por exemplo, o grupo Q22 usa nome de campo distinto e o item Q09 usa contêiner com outro identificador). Normalizar a nomenclatura antes da implementação.  
* Vínculo colaborador–setor: nenhum instrumento coleta o setor do participante; o cadastro da empresa registra apenas a lista de setores. Sem esse vínculo não há recorte agregado por setor.  
* Q05 não oferece turno noturno, madrugada ou escala 12x36, embora o programa exija suporte a trabalhadores noturnos.  
* Q06 permite combinar "Indiferente" com janelas específicas; aplicar exclusividade, como já ocorre em Q22.  
* Duplicidade de coleta de CPF, telefone e faixa etária entre Termo e T0; definir fonte única da verdade.  
* Política de rascunho: o T0 expira em 3 dias e o cadastro da empresa não expira; unificar.  
* Logo: validar tipo, proporção e resolução também no servidor e definir armazenamento.  
* Epworth: confirmar licença e condições de reprodução da versão brasileira antes da publicação.  
* O campo "unidade" foi retirado do Termo de Consentimento na versão v1.3; a estrutura organizacional passa a considerar apenas o setor como dimensão de recorte, e o gap de vínculo colaborador–setor permanece em aberto.

9. # **8\. Requisitos Não Funcionais**

| Categoria | Requisitos |
| :---- | :---- |
| Integração | WhatsApp Business oficial (Meta Cloud API), templates, janela de 24 horas, opt-in; formulários web responsivos sem instalação de aplicativo. |
| Governança contratual | Termo de Compromisso de Vedação de Acesso Individual assinado pela controladora como condição de ativação da campanha; bloqueio do painel sem assinatura vigente; auditoria de acessos e de tentativas; tratamento do descumprimento como incidente de segurança. |
| Dados | Banco estruturado para registros longitudinais separado da identificação direta; pseudo\_id; mascaramento de CPF e telefone em relatórios; diferenciação entre resposta ausente, ignorada e explicitamente negativa; preservação da data da noite avaliada; versionamento imutável de instrumentos e do termo. o CPF é o identificador do aceite do Termo e deve ser armazenado cifrado, com exibição apenas mascarada em relatórios e comprovantes. O setor é a única dimensão organizacional de recorte por participante. |
| Segurança e LGPD | Autenticação, autorização, criptografia TLS 1.3 em trânsito e AES-256 em repouso; RBAC; MFA; menor privilégio; auditoria imutável de acessos; comunicação de incidentes à ANPD pela controladora, com apoio da operadora, em até 3 dias úteis (Resolução CD/ANPD nº 15/2024); RIPD; mecanismos de correção, pausa, retomada, exportação e eliminação. |
| IA | Regras limitadas a conteúdo cientificamente aprovado; nenhuma geração autônoma de diagnóstico ou tratamento; ausência de dados identificáveis nos modelos de linguagem. |
| UX | Acessibilidade, leitores de tela, linguagem clara, retomada de preenchimento, validação por campo, check-in concluído em 30 a 60 segundos. |
| Operação | Monitoramento de custo por conversa, uso de IA, armazenamento e infraestrutura. |
| Analytics | Eventos da seção 10\. |

10. # **9\. Modelo de Dados**

| Entidade | Atributos principais |
| :---- | :---- |
| Empresa | CNPJ, razão social, nome fantasia, setor, porte, contato, endereço, logo, DPO, canais internos, programa de bem-estar, restrição de WhatsApp |
| Evento de acesso | Perfil, campanha, recorte solicitado, resultado (permitido, bloqueado), data e hora, motivo |
| Termo de Compromisso | Campanha, versão, data de assinatura, responsável pela assinatura, estado (vigente, suspenso, rescindido), histórico |
| Setor | Empresa, nome, quantidade de colaboradores |
| Campanha | Empresa, tema, período, configuração, data prevista de início, duração (30/60/90 dias), estado de conformidade e aceites |
| Convite | Participante, campanha, canal, data, estado |
| Termo de Consentimento | Versão, etapas visualizadas, aceites, CPF, data e hora, comprovante, histórico de revogação |
| Instrumento | Nome, versão, itens, opções, regra de pontuação, responsável científico, licença |
| Sessão de preenchimento | Instrumento, participante, módulo atual, rascunho, expiração, estado |
| Resposta de item | Sessão, item, valor, data e hora |
| Participante | Identificador interno, preferências, estado de participação, setor |
| Consentimento e privacidade | Versão do aviso, manifestação, data, histórico |
| Scan | Instrumento, versão, respostas, data, estado |
| Registro de sono | Data de referência, horários, duração estimada, qualidade, recuperação |
| Registro diurno | Energia, humor, fadiga, sonolência, funcionamento |
| Hábitos | Cafeína, telas |
| Experimento | Estratégia, período, registros, avaliação final |
| Conteúdo | Tema, evidência, versão, responsável científico |
| Interação IA | Tipo, contexto autorizado, regra acionada, resultado |
| Encaminhamento | Orientação, motivo, estado |
| Indicador agregado | Campanha, período, população elegível, estatística permitida |

11. # **10\. Eventos de Analytics**

Eventos mantidos do v1:

* scan\_started  
* scan\_completed  
* checkin\_completed  
* content\_viewed  
* experiment\_started  
* experiment\_logged  
* experiment\_finished  
* reminder\_disabled  
* reassessment\_completed

Eventos acrescentados na versão 2.0:

* consent\_started  
* consent\_step\_viewed  
* consent\_completed  
* consent\_revoked  
* company\_registration\_started  
* company\_registration\_step\_completed  
* company\_registration\_draft\_restored  
* company\_registration\_submitted  
* sector\_sum\_mismatch  
* t0\_started  
* t0\_module\_completed  
* t0\_resumed  
* t0\_completed  
* ess\_completed  
* keyword\_command\_received  
* safety\_protocol\_triggered  
* aggregate\_suppressed (recorte com n \< 10\)

Eventos acrescentados na versão 2.2:

* commitment\_signed  
* commitment\_declined  
* panel\_access\_blocked  
* aggregate\_scope\_blocked  
* individual\_access\_attempted  
* individual\_access\_sanctioned

12. # **11\. Decisões Pendentes**

| Tema | Divergência | Encaminhamento sugerido |
| :---- | :---- | :---- |
| Faixa "Menos de 18 anos" | Presente no T0, sem previsão de consentimento de responsável | Restringir a faixa ou criar fluxo específico |
| Gênero | Coletado no T0, ausente na lista de dados do Termo | Incluir no Termo ou retirar do instrumento |
| Acesso assistencial | Termo define 4 perfis; o v1 previa 5, incluindo profissional assistencial autorizado | Definir se o perfil existe no MVP |
| Duração do piloto | Cadastro oferece 30, 60 ou 90 dias; o Termo prevê 30 dias extensíveis até 12 semanas | Harmonizar, ajustando a opção de 90 dias ou o texto do Termo |

Resolvido na versão 2.1: o Termo deixa de coletar o nome do titular e o aceite passa a ser identificado exclusivamente pelo CPF, eliminando a divergência entre as etapas 3 e 8\.

Resolvido na versão 2.2: a empresa contratante é a controladora e a Morpheus é a operadora, decisão incorporada ao Termo de Consentimento v1.3 e ao Termo de Compromisso de Vedação de Acesso Individual. Como a controladora detém, em tese, o direito de acesso aos dados que trata, a garantia de que o gestor não verá respostas individuais deixa de ser estrutural e passa a ser contratual e técnica: sustenta-se no compromisso assinado no cadastro, na regra n ≥ 10, no controle de acesso baseado em papéis e na auditoria imutável. A mesma decisão encerra a pendência sobre o limite de agregação, fixado em n ≥ 10 na política do produto e no Termo de Consentimento. Naquela versão, permaneciam cinco decisões em aberto.

Resolvido na versão 2.3: os campos apetite, vontade de doces e atividade física foram retirados do escopo do MVP, e a US3.2 passa a cobrir apenas energia, sonolência, humor, concentração, raciocínio e cansaço interferindo nas atividades. A mesma versão retirou do Termo de Compromisso a cláusula que fixava o acesso exclusivo a agregados com n ≥ 10, que passa a constar apenas do Termo de Consentimento, da US7.1 e dos requisitos não funcionais. Permanecem quatro decisões em aberto.

13. # **Termo de Consentimento**     **Implementar conforme: https\://sites.morpheusia.com/prototipos/0\_termo\_consentimento.html**

14. # **12\. Glossário**

| Termo | Definição |
| :---- | :---- |
| MIA | Agente de IA do programa |
| Scan | Avaliação inicial |
| Check-in | Registro rápido |
| CAT/CTA | Call to Action |
| Experimento de 7 dias | Microação comportamental |
| T0/T1 | Avaliações inicial e final |
| Epworth/ESS | Escala de Sonolência |
| LGPD | Lei Geral de Proteção de Dados |
| MARS/uMARS | Escala de avaliação de aplicativos móveis |
| T0/T1 | Avaliação inicial (T0) e reavaliação (T1) do programa. |
| pseudo\_id | Identificador interno separado da identificação direta. |
| PGR | Programa de Gerenciamento de Riscos. |
| NR-1 | Norma Regulamentadora nº 1, que trata do gerenciamento de riscos ocupacionais, incluindo riscos psicossociais. |
| RIPD | Relatório de Impacto à Proteção de Dados Pessoais. |
| DPO | Encarregado pelo Tratamento de Dados Pessoais. |
| Modo Desaceleração Noturna | Recurso nomeado do programa que oferece estratégia breve e guiada de desaceleração antes de dormir. |
| Supressão de recorte | Regra que oculta qualquer recorte agregado com menos de 10 participantes (n \< 10). |

