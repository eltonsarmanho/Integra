"""Dados de referência idempotentes. Textos jurídicos são rascunhos de homologação (CONF-22)."""

import hashlib
import json
import uuid
from pathlib import Path

from sqlalchemy import Connection, text

NOTICE_CODE = "TERMO_CONSENTIMENTO"
NOTICE_LABEL = "1.0-homologacao"
PARAMS = {"approved": False, "environment": "staging",
          "operator_name": "MORPHEUS IA SERVICOS E PRODUTOS DE TECNOLOGIA LTDA",
          "operator_cnpj": "69.441.290/0001-05", "privacy_channel": "contato@morpheus.com.br"}

PURPOSES = [
    ("TERMS", "Termo de consentimento", "Li e aceito o Termo de Consentimento e o tratamento dos meus dados de saúde para as finalidades descritas.", "LGPD art. 11, I"),
    ("VOLUNTARINESS", "Participação voluntária", "Entendo que a participação é voluntária e que posso pausar ou sair a qualquer momento, sem consequências.", "LGPD art. 11, I"),
    ("WHATSAPP_CONTACT", "Contato por WhatsApp", "Autorizo o contato pelo WhatsApp, no número informado, para os lembretes e check-ins do programa.", "LGPD art. 11, I"),
]

COMMITMENT_CLAUSES = [
    ("1 Objeto", "A controladora compromete-se a não acessar, solicitar, consultar, copiar, armazenar ou utilizar dados individuais de participantes, em nenhum formato."),
    ("2 Escopo da vedação", "Vedado o acesso a respostas de itens, escores de Epworth, check-ins, conversas, registros de experimentos e qualquer dado pseudonimizado que permita reidentificação."),
    ("3 Proibição de uso", "Vedado usar dados ou indicadores para fins discriminatórios, punitivos, rankings ou avaliação de desempenho individual, nos termos do art. 6º, IX, da LGPD."),
    ("4 Tentativas de acesso", "Vedado solicitar à operadora acesso individual por qualquer canal, inclusive informal. Pedidos dessa natureza devem ser recusados pela operadora e registrados."),
    ("5 Controles técnicos", "O acesso é limitado por RBAC, MFA, menor privilégio e trilha de auditoria imutável. Tentativas de acesso individual são bloqueadas e registradas."),
    ("6 Auditoria e transparência", "A operadora audita acessos e reporta ao DPO da controladora. O participante pode solicitar o histórico de acessos aos seus dados."),
    ("7 Sanção e rescisão", "O descumprimento caracteriza violação contratual e da LGPD, autoriza suspensão imediata do acesso ao painel e rescisão da campanha, sem prejuízo das responsabilidades civil e administrativa."),
    ("8 Vigência", "A obrigação vigora durante o tratamento e permanece após o encerramento da campanha, enquanto houver dados sob guarda."),
]

CONTRACT_TERMS = [
    ("DATA_PROCESSING", "Termo de tratamento de dados", "Aceito o termo de tratamento de dados, em que a empresa atua como controladora e a Morpheus como operadora."),
    ("BRAND_USE", "Uso de logo e nome", "Autorizo o uso do logo e do nome da empresa nas comunicações do projeto."),
    ("EMPLOYEE_COMMUNICATION", "Comunicação aos colaboradores", "Declaro que a empresa comunicará os colaboradores sobre o programa."),
    ("INDIVIDUAL_ACCESS_COMMITMENT", "Termo de Compromisso de Vedação de Acesso Individual",
     "\n".join(f"{n.split(' ', 1)[0]}\t{n.split(' ', 1)[1]}\t{t}" for n, t in COMMITMENT_CLAUSES)),
]


def seed_catalog(conn: Connection) -> None:
    from integra.modules.assessments.catalog import CATALOG_CODE, CATALOG_VERSION, content_and_hash
    if conn.execute(text("SELECT 1 FROM assessment.catalog_version WHERE code=:c AND version_label=:v"),
                    {"c": CATALOG_CODE, "v": CATALOG_VERSION}).scalar():
        return
    content, digest = content_and_hash()
    conn.execute(text("INSERT INTO assessment.catalog_version(id,code,version_label,content,content_sha256,status,approved,published_at) "
                      "VALUES (:i,:c,:v,CAST(:d AS jsonb),:h,'PUBLISHED',false,now())"),
                 {"i": uuid.uuid4(), "c": CATALOG_CODE, "v": CATALOG_VERSION, "d": json.dumps(content), "h": digest})


def _sha(s: str) -> bytes:
    return hashlib.sha256(s.encode()).digest()


def seed_reference_data(conn: Connection, notice_json: Path | None = None) -> None:
    seed_catalog(conn)
    path = notice_json or Path(__file__).resolve().parents[2] / "seeds" / "notice_v1.json"
    steps = json.loads(path.read_text(encoding="utf-8"))["steps"]
    for code, label, desc, basis in PURPOSES:
        conn.execute(text("INSERT INTO privacy.purpose(code,label,description,legal_basis_ref,active) "
                          "VALUES (:c,:l,:d,:b,true) ON CONFLICT (code) DO NOTHING"),
                     {"c": code, "l": label, "d": desc, "b": basis})
    notice_id = conn.execute(text("SELECT id FROM privacy.notice WHERE code=:c"), {"c": NOTICE_CODE}).scalar()
    if notice_id is None:
        notice_id = uuid.uuid4()
        conn.execute(text("INSERT INTO privacy.notice(id,code,title) VALUES (:i,:c,'Termo de Consentimento')"),
                     {"i": notice_id, "c": NOTICE_CODE})
    exists = conn.execute(text("SELECT 1 FROM privacy.notice_version WHERE notice_id=:n AND version_label=:v"),
                          {"n": notice_id, "v": NOTICE_LABEL}).scalar()
    if not exists:
        vid = uuid.uuid4()
        body = "\n\n".join(f"{s['step']}. {s['title']}\n{s['body']}" for s in steps)
        conn.execute(text("INSERT INTO privacy.notice_version(id,notice_id,version_label,steps_count,body_text,body_sha256,parameters) "
                          "VALUES (:i,:n,:v,:c,:b,:h,CAST(:p AS jsonb))"),
                     {"i": vid, "n": notice_id, "v": NOTICE_LABEL, "c": len(steps), "b": body,
                      "h": _sha(body), "p": json.dumps(PARAMS)})
        for s in steps:
            conn.execute(text("INSERT INTO privacy.notice_step(notice_version_id,step_number,title,summary,body_text,body_sha256) "
                              "VALUES (:v,:n,:t,:s,:b,:h)"),
                         {"v": vid, "n": s["step"], "t": s["title"], "s": s["summary"], "b": s["body"], "h": _sha(s["body"])})
        for i, (code, *_rest) in enumerate(PURPOSES, start=1):
            conn.execute(text("INSERT INTO privacy.notice_version_purpose(notice_version_id,purpose_code,required,ordinal) "
                              "VALUES (:v,:c,true,:o)"), {"v": vid, "c": code, "o": i})
        conn.execute(text("UPDATE privacy.notice_version SET status='PUBLISHED', published_at=now() WHERE id=:v"), {"v": vid})
    for code, title, body in CONTRACT_TERMS:
        ok = conn.execute(text("SELECT 1 FROM org.contract_term_version WHERE term_code=:c AND version_label=:v"),
                          {"c": code, "v": NOTICE_LABEL}).scalar()
        if not ok:
            conn.execute(text("INSERT INTO org.contract_term_version(id,term_code,version_label,title,body_text,body_sha256,parameters,status,published_at) "
                              "VALUES (:i,:c,:v,:t,:b,:h,CAST(:p AS jsonb),'PUBLISHED',now())"),
                         {"i": uuid.uuid4(), "c": code, "v": NOTICE_LABEL, "t": title, "b": body, "h": _sha(body), "p": json.dumps(PARAMS)})
