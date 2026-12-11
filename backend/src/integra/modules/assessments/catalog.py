"""Catálogo T0 v9 (PRD 2.3 §6.3). Itens pendentes de decisão estão sinalizados e não bloqueiam a homologação.

Destinos de gravação: ANSWER (resposta de saúde), PROFILE (perfil do participante) e VAULT (cofre de identidade).
O CPF (Q03) vem do Termo e aqui só é exibido mascarado (CONF-23). Gênero (Q01) fica fora até CONF-24.
"""

import hashlib
import json

CATALOG_CODE = "T0"
CATALOG_VERSION = "9.0-homologacao"


def _o(code, label, **kw):
    return {"code": code, "label": label, **kw}


def _single(code, text, opts, module, dest="ANSWER", **kw):
    return {"code": code, "module": module, "type": "SINGLE_CHOICE", "text": text, "dest": dest, "options": [_o(c, l) for c, l in opts], **kw}


ESS_OPTS = [("C0", "Nenhuma chance"), ("C1", "Pequena chance"), ("C2", "Chance moderada"), ("C3", "Grande chance")]
ESS_TEXTS = ["Sentado lendo", "Assistindo televisão", "Sentado, inativo, em local público (cinema, reunião)",
             "Como passageiro em veículo por uma hora, sem parar", "Deitado para descansar à tarde, quando as circunstâncias permitem",
             "Sentado conversando com alguém", "Sentado tranquilamente após o almoço, sem álcool",
             "Em veículo parado temporariamente no trânsito"]


def build() -> dict:
    items = [
        {"code": "Q02", "module": "M0", "type": "SINGLE_CHOICE", "text": "Qual é a sua faixa etária?", "dest": "PROFILE", "field": "age_band",
         "options": [_o("UNDER_18", "Menos de 18 anos", ineligible=True), _o("AGE_18_24", "18 a 24 anos"), _o("AGE_25_34", "25 a 34 anos"),
                     _o("AGE_35_44", "35 a 44 anos"), _o("AGE_45_54", "45 a 54 anos"), _o("AGE_55_64", "55 a 64 anos"),
                     _o("AGE_65_PLUS", "65 anos ou mais")]},
        {"code": "Q03", "module": "M0", "type": "DISPLAY_ONLY", "text": "CPF informado no aceite do Termo", "dest": "NONE", "options": []},
        {"code": "Q04", "module": "M0", "type": "PHONE", "text": "Qual é o seu telefone celular (WhatsApp)?", "dest": "VAULT", "field": "phone", "options": []},
        {"code": "Q05", "module": "M0", "type": "MULTI_CHOICE", "text": "Qual é o seu turno de trabalho habitual?", "dest": "PROFILE", "field": "work_shifts",
         "options": [_o("MORNING", "Manhã"), _o("AFTERNOON", "Tarde"), _o("NIGHT", "Noite")], "pending": "CONF-29"},
        {"code": "Q06", "module": "M0", "type": "MULTI_CHOICE", "text": "Em que horário prefere responder às mensagens?", "dest": "PROFILE",
         "field": "preferred_contact_periods",
         "options": [_o("MORNING", "Manhã (6h às 12h)"), _o("AFTERNOON", "Tarde (12h às 18h)"), _o("EVENING", "Noite (18h às 22h)"),
                     _o("ANY", "Indiferente", exclusive=True)]},
        {"code": "Q07", "module": "M1", "type": "TIME_PAIR", "text": "Em dias úteis, a que horas costuma dormir e acordar?", "dest": "ANSWER", "step_minutes": 30, "options": []},
        {"code": "Q08", "module": "M1", "type": "TIME_PAIR", "text": "No fim de semana, a que horas costuma dormir e acordar?", "dest": "ANSWER", "step_minutes": 30, "options": []},
        _single("Q09", "Quanto tempo leva, em média, para adormecer?",
                [("LT_15_MIN", "Menos de 15 minutos"), ("MIN_15_30", "De 15 a 30 minutos"), ("MIN_30_60", "De 30 a 60 minutos"), ("GT_1_H", "Mais de 1 hora")], "M1"),
        _single("Q10", "Com que frequência acorda durante a noite?",
                [("NEVER", "Nunca"), ("W_1_2", "1 a 2 vezes por semana"), ("W_3_4", "3 a 4 vezes por semana"), ("NEARLY_NIGHTLY", "Quase todas as noites")], "M1"),
        _single("Q11", "A que horas toma a última cafeína do dia?",
                [("NONE", "Não consumo"), ("BEFORE_12H", "Antes das 12h"), ("H12_18", "Entre 12h e 18h"), ("AFTER_18H", "Após 18h"), ("AFTER_20H", "Após 20h")],
                "M1", pending="CONF-33"),
        _single("Q12", "Quantas doses de cafeína consome por dia?",
                [("NONE", "Nenhuma"), ("D_1_2", "1 a 2"), ("D_3_4", "3 a 4"), ("D_5_PLUS", "5 ou mais")], "M1"),
        _single("Q13", "Quanto tempo passa em telas antes de se preparar para dormir?",
                [("LT_30_MIN", "Menos de 30 minutos"), ("MIN_30_60", "De 30 a 60 minutos"), ("H_1_2", "De 1 a 2 horas"), ("GT_2_H", "Mais de 2 horas")], "M1"),
        _single("Q14", "Como avalia a qualidade do seu sono?", [("GOOD", "Boa"), ("FAIR", "Razoável"), ("POOR", "Ruim")], "M2"),
        _single("Q15", "Como se sente ao acordar?", [("RESTED", "Descansado"), ("SLIGHTLY_TIRED", "Um pouco cansado"), ("VERY_TIRED", "Muito cansado")], "M2"),
        _single("Q16", "Em quantas manhãs da última semana acordou com sensação de descanso?",
                [("NONE", "Nenhuma"), ("M_1_2", "1 a 2 manhãs"), ("M_3_4", "3 a 4 manhãs"), ("M_5_PLUS", "5 ou mais manhãs")], "M2"),
        _single("Q17", "Qual é o seu estado de humor predominante?",
                [("WELL_DISPOSED", "Bem-disposto"), ("CALM", "Tranquilo"), ("IRRITABLE", "Irritado"), ("DISCOURAGED", "Desanimado")], "M2"),
        _single("Q18", "Como está a sua clareza mental e concentração no trabalho?",
                [("GOOD", "Boa"), ("FLUCTUATING", "Oscilando"), ("DIFFICULT", "Difícil")], "M2"),
        _single("Q19", "Acorda cedo demais e tem dificuldade de voltar a dormir?",
                [("NEVER", "Nunca"), ("SOMETIMES", "Às vezes"), ("OFTEN", "Frequentemente"), ("ALWAYS", "Sempre")], "M3"),
        _single("Q20", "Como é a luminosidade do ambiente em que dorme?",
                [("ADEQUATE", "Adequada"), ("SLIGHTLY_BRIGHT", "Um pouco clara"), ("VERY_BRIGHT", "Muito clara")], "M3"),
        _single("Q21", "Como é o ruído do ambiente em que dorme?",
                [("QUIET", "Silencioso"), ("MODERATE_NOISE", "Ruído moderado"), ("VERY_NOISY", "Muito ruidoso")], "M3"),
        {"code": "Q22", "module": "M3", "type": "MULTI_CHOICE", "text": "Quais destas condições se aplicam à sua rotina?", "dest": "ANSWER",
         "options": [_o("SMALL_CHILDREN", "Filhos pequenos"), _o("FAMILY_CARE", "Cuidado de familiares"),
                     _o("NIGHT_SHIFT_WORK", "Trabalho em turno noturno"), _o("MULTIPLE_JOBS", "Duas ou mais jornadas"),
                     _o("MEDICATION_USE", "Faço uso de medicações"), _o("OTHER", "Outros (informar)", opens_text=True),
                     _o("NONE", "Nenhuma das opções", exclusive=True)], "max_text": 500, "pending": "CONF-31"},
        _single("Q23", "Tem pensamentos recorrentes ou dificuldade de desconectar do trabalho antes de dormir?",
                [("NEVER", "Nunca"), ("SOMETIMES", "Às vezes"), ("OFTEN", "Frequentemente"), ("ALWAYS", "Sempre")], "M3"),
        _single("Q24", "Alguém relatou que você ronca intensamente?",
                [("NO", "Não"), ("DONT_KNOW", "Não sei"), ("YES_OCCASIONALLY", "Sim, ocasionalmente"), ("YES_FREQUENTLY", "Sim, frequentemente")], "M3"),
        _single("Q25", "Alguém observou pausas na sua respiração, ou você acorda com sensação de sufocamento ou engasgo?",
                [("NO", "Não"), ("DONT_KNOW", "Não sei"), ("YES", "Sim")], "M3"),
    ]
    for n, t in enumerate(ESS_TEXTS, start=1):
        items.append({"code": f"ESS-{n:02d}", "module": "M4", "type": "SINGLE_CHOICE", "text": t, "dest": "ANSWER",
                      "options": [_o(c, l, value=int(c[1])) for c, l in ESS_OPTS]})
    modules = [{"code": "M0", "title": "Contexto"}, {"code": "M1", "title": "Rotina de sono"}, {"code": "M2", "title": "Como você se sente"},
               {"code": "M3", "title": "Ambiente e hábitos"}, {"code": "M4", "title": "Sonolência diurna (Epworth)"}]
    return {"code": CATALOG_CODE, "version": CATALOG_VERSION, "modules": modules, "items": items,
            "scoring": {"ESS_TOTAL": {"rule_version": 1, "items": [f"ESS-{n:02d}" for n in range(1, 9)], "max": 24}},
            "disabled": {"Q01": "CONF-24 (gênero fora do catálogo até decisão)"}}


def content_and_hash() -> tuple[dict, bytes]:
    c = build()
    return c, hashlib.sha256(json.dumps(c, sort_keys=True, ensure_ascii=False).encode()).digest()
