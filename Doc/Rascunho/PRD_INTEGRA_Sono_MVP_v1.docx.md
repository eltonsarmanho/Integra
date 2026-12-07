# PRD \- INTEGRA Sono (MVP)

**Product Requirements Document \- Agente de IA conversacional no WhatsApp**

1. # **Visão do Produto**

Uma experiência digital de educação e autopercepção que acompanha o colaborador pelo WhatsApp, ajudando a reconhecer hábitos, compreender padrões pessoais e experimentar pequenas mudanças para cuidar melhor do sono e da recuperação.

**Diferencial do produto:** integração entre a experiência noturna e o funcionamento percebido durante o dia, observando cinco dimensões interligadas: Sono, Energia, Cognição, Humor e Função, sempre separadamente, sem pontuação global e sem inferência causal.

2. # **Objetivos e Não-Objetivos**

## **2.1 Objetivo principal**

Estimular a percepção e a melhoria de hábitos relacionados ao sono, acompanhando mudanças autorrelatadas ao longo de um ciclo de 30 dias.

## **2.2 Objetivos específicos**

1. Avaliação inicial de hábitos, qualidade percebida do sono e sonolência diurna.  
2. Acompanhamento de duração, despertares e recuperação ao acordar.  
3. Observação de humor, energia, cansaço, atenção e capacidade funcional percebida.  
4. Identificação de hábitos relevantes (cafeína, telas, horários irregulares, alimentação, atividade física).  
5. Educação científica acessível e estratégias de higiene do sono.  
6. Experimentos comportamentais de 7 dias.  
7. Devolutivas individuais e indicadores corporativos agregados, com privacidade.  
8. Avaliar aceitação, viabilidade e engajamento da agente de IA.

## **2.3 Não-objetivos (fora do escopo)**

* Diagnóstico de distúrbios do sono.  
* Prescrição de tratamentos.  
* Monitoramento de produtividade individual pela empresa.  
* Promessa de melhora causal de indicadores corporativos.  
* Ranking de saúde por funcionário, equipe ou gestor.  
* Wearables e integração com dispositivos (Etapa C).

3. # **Jornada do Colaborador (Ciclo de 30 Dias)**

| Etapa | Período | Descrição |
| :---- | :---- | :---- |
| Dia 0 \- Entrada e consentimento | Dia 0 | Convite via WhatsApp, apresentação da finalidade, privacidade e voluntariedade; configuração de horários e preferências. |
| INTEGRA Scan Sono | Dias 1 a 3 | Avaliação inicial modular (avaliação inicial de hábitos, qualidade percebida e sonolência). |
| INTEGRA Edu | Semanas 1 e 2 | Palestra corporativa, quiz e microconteúdos educativos. |
| INTEGRA Care | Semanas 2 e 3 | Check-ins, estratégias personalizadas e experimento comportamental de 7 dias. |
| INTEGRA Impact | Semana 4 | Reavaliação (T1), tendências, devolutiva individual e indicadores agregados. |

**Regra transversal:** a jornada funciona mesmo sem resposta diária; não há penalização de ausências, sequências obrigatórias nem mensagens que gerem culpa.

4. # **Épicos e User Stories**

## **ÉPICO E1 \- Onboarding, Consentimento e Preferências (RF1, RF2)**

### **US1.1 \- Ativação voluntária**

| ID | US1.1 |
| :---- | :---- |
| História | Como colaborador convidado, quero iniciar minha participação pelo WhatsApp entendendo finalidade e privacidade, para decidir livremente se participo. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) A primeira mensagem apresenta o programa, a MIA, a finalidade e a voluntariedade da participação.  
2) O consentimento LGPD é coletado com versão do aviso, data e histórico registrados.  
3) Sem consentimento, nenhum dado pessoal é coletado.  
4) Mecanismo de interrupção (comando "sair") disponível a qualquer momento e documentado.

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

## **ÉPICO E2 \- INTEGRA Scan Sono (RF3, RF4)**

### **US2.1 \- Scan modular com retomada**

| ID | US2.1 |
| :---- | :---- |
| História | Como participante, quero responder à avaliação inicial em blocos curtos, em momentos diferentes, para não sobrecarregar. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) O scan é dividido em módulos cobrindo as 15 dimensões do escopo (duração, qualidade, recuperação, sonolência, humor, fadiga, concentração, produtividade percebida, apetite, atividade física, cafeína, telas, hábitos noturnos, regularidade, contexto ocupacional) e as 6 complementares (continuidade do sono, ambiente, sono e segurança, possíveis sinais de distúrbios, contexto pessoal, preocupações antes de dormir).  
2) Retomada exata do bloco em que o participante parou.  
3) Conclusão registrada por meio do evento scan\_completed.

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

## **ÉPICO E3 \- Check-ins Diários (RF5, RF6, RF7)**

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

### **US3.2 \- Check-in diurno opcional**

| ID | US3.2 |
| :---- | :---- |
| História | Como participante, quero registrar como estou funcionando durante o dia, em dias alternados, para observar padrões de energia e atenção. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Variáveis do escopo (energia, sonolência, humor, concentração, raciocínio, cansaço interferindo nas atividades, fome, vontade de doces, vontade de praticar atividade física) distribuídas ao longo da semana.  
2) No máximo 3 a 4 variáveis por interação.  
3) "Vontade de praticar atividade física" é distinta de "atividade realizada".  
4) Interação opcional, sem cobrança por ausência.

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

## **ÉPICO E4 \- INTEGRA Care e Edu (RF8, RF-10)**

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

## **ÉPICO E5 \- Experimentos de 7 Dias (RF9)**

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

## **ÉPICO E6 \- Insights e Panorama Individual (RF-11, RF-12)**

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

## **ÉPICO E7 \- INTEGRA Impact e Painéis (RF-13, RF-15)**

### **US7.1 \- Painel corporativo agregado**

| ID | US7.1 |
| :---- | :---- |
| História | Como gestor da empresa contratante, quero visualizar indicadores agregados do programa, para acompanhar adesão e tendências sem acessar dados individuais. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Indicadores por grupo: alcance (convidados/ativos), adesão (percentual de conclusão do scan), engajamento (check-ins e continuidade), educação (palestra e quiz), experimentação (iniciados/concluídos), sono (tendências agregadas de duração e qualidade), recuperação, sonolência, funcionamento e aceitação (satisfação e facilidade).  
2) Tamanho mínimo de grupo configurável, com proteção contra reidentificação por filtros.  
3) Nenhum registro individual; nenhum ranking de saúde, produtividade ou sono.  
4) Comparação T0–T1 com tratamento de perdas documentado.

### **US7.2 \- Painel administrativo e perfis**

| ID | US7.2 |
| :---- | :---- |
| História | Como administrador INTEGRA, quero configurar campanhas, conteúdos e fluxos com permissões e auditoria, para operar o programa com governança. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Cinco perfis com permissões distintas: colaborador (responder, consultar seus registros, controlar lembretes, solicitar exclusão); administrador (campanhas, conteúdos, fluxos, métricas operacionais); responsável científico (revisar instrumentos, regras e conteúdo); profissional assistencial autorizado (acesso estritamente necessário ao cuidado, com autorização e finalidade); empresa contratante (somente agregados).  
2) Trilha de auditoria de acessos e alterações.  
3) Gestão de consentimentos versionada.

## **ÉPICO E8 \- Segurança, Encaminhamento e Limites da IA (RF-14 e RNFs)**

### **US8.1 \- Orientação para atendimento**

| ID | US8.1 |
| :---- | :---- |
| História | Como participante com sinais de alerta, quero receber orientação segura de procurar avaliação profissional, para cuidar de mim adequadamente. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Sinais do protocolo (sonolência ao dirigir ou operar equipamentos, pausas respiratórias observadas, sensação de sufocamento noturno, queixas persistentes) acionam mensagens de segurança e orientação previamente aprovadas.  
2) O sistema nunca se apresenta como serviço de emergência.  
3) Encaminhamentos registrados com a orientação apresentada, motivo e estado, sem presumir atendimento realizado.

### **US8.2 \- Limites da IA**

| ID | US8.2 |
| :---- | :---- |
| História | Como gestor do produto, quero que a IA opere apenas dentro de regras aprovadas, para garantir segurança científica e jurídica. |
| Prioridade | Essencial |

**Critérios de aceite:**

1) Proibições absolutas implementadas e testadas: diagnosticar apneia, insônia, depressão ou qualquer condição; atribuir causalidade; prescrever ou modificar tratamentos; encaminhar dados individuais à empresa; garantir monitoramento de emergências.  
2) Fluxos alternativos para mensagens não compreendidas, indisponibilidade de serviços e falhas de envio.  
3) Cada interação registra tipo, contexto autorizado, regra acionada e resultado.

5. # **Requisitos Não Funcionais**

| Categoria | Requisitos |
| :---- | :---- |
| Integração | WhatsApp Business oficial (templates, janelas de atendimento, consentimento). |
| Dados | Banco estruturado para registros longitudinais, separado da identificação direta; diferenciação entre respostas ausentes, ignoradas e explicitamente negativas; preservação da data da noite avaliada. |
| Segurança e LGPD | Autenticação, autorização, criptografia e trilhas de auditoria; mecanismos de correção, pausa, retomada, exportação e eliminação de dados conforme avaliação jurídica; avaliação de privacidade antes da implantação. |
| IA | Regras limitadas a conteúdo cientificamente aprovado, sem geração autônoma de diagnóstico ou tratamento. |
| UX | Acessibilidade, linguagem clara, suporte a leitores de tela e alternativa para formulários longos; check-in concluído em 30 a 60 segundos. |
| Operação | Monitoramento de custo por conversa, uso de IA, armazenamento e infraestrutura. |
| Analytics | Eventos: scan\_started, scan\_completed, checkin\_completed, content\_viewed, experiment\_started, experiment\_logged, experiment\_finished, reminder\_disabled, reassessment\_completed. |

6. # **Modelo Inicial de Dados**

| Entidade | Atributos principais |
| :---- | :---- |
| Participante | Identificador interno, preferências, estado de participação |
| Consentimento e privacidade | Versão do aviso, manifestação, data, histórico |
| Campanha | Empresa, tema, período, configuração |
| Scan | Instrumento, versão, respostas, data, estado |
| Registro de sono | Data de referência, horários, duração estimada, qualidade, recuperação |
| Registro diurno | Energia, humor, fadiga, sonolência, funcionamento |
| Hábitos | Cafeína, telas, atividade física |
| Experimento | Estratégia, período, registros, avaliação final |
| Conteúdo | Tema, evidência, versão, responsável científico |
| Interação IA | Tipo, contexto autorizado, regra acionada, resultado |
| Encaminhamento | Orientação, motivo, estado |
| Indicador agregado | Campanha, período, população elegível, estatística permitida |

7. # **Glossário**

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

