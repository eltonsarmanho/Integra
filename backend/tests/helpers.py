"""Fábricas de dados sintéticos para testes (nunca dados reais)."""
import uuid

from sqlalchemy import text

from integra.shared.tokens import generate_token, hash_token

CPF_A = "52998224725"
CPF_B = "11144477735"


def make_company(conn, label="a", cnpj=None, with_commitment=True):
    admin = uuid.uuid4()
    conn.execute(text("INSERT INTO iam.user_account(id,email,display_name,role_code,password_hash) "
                      "VALUES (:i,:e,'Admin Sintético','PLATFORM_ADMIN','x')"),
                 {"i": admin, "e": f"{label}-{admin}@teste.invalid"})
    reg = uuid.uuid4()
    conn.execute(text("INSERT INTO org.registration_invite(id,token_sha256,prospect_label,issued_by_user_id,status,submitted_at,expires_at) "
                      "VALUES (:i,:h,'x',:u,'SUBMITTED',now(),now()+interval '1 day')"),
                 {"i": reg, "h": hash_token(generate_token()), "u": admin})
    t = uuid.uuid4()
    conn.execute(text("INSERT INTO org.company(id,registration_invite_id,cnpj,legal_name,trade_name,activity_sector_code,size_code,total_employees,status,approved_at) "
                      "VALUES (:t,:r,:c,'Empresa Sintética Ltda','Empresa Sintética','SERVICES','EPP',100,'ACTIVE',now())"),
                 {"t": t, "r": reg, "c": cnpj or str(uuid.uuid4().int % 10**14).zfill(14)})
    dep = uuid.uuid4()
    conn.execute(text("INSERT INTO org.department(id,tenant_id,name,headcount) VALUES (:d,:t,'Operações',100)"), {"d": dep, "t": t})
    camp = uuid.uuid4()
    conn.execute(text("INSERT INTO campaign.campaign(id,tenant_id,code,title,planned_start_date,start_date,duration_days,timezone,status,"
                      "compliance_status,approved_at,activated_at,approved_by_user_id) "
                      "VALUES (:c,:t,'C1','Piloto',current_date,current_date,30,'America/Sao_Paulo','ACTIVE','IN_FORCE',now(),now(),:u)"),
                 {"c": camp, "t": t, "u": admin})
    return {"admin": admin, "tenant": t, "dep": dep, "camp": camp}


def make_invite(conn, co, hours=48):
    token = generate_token()
    inv = uuid.uuid4()
    conn.execute(text("INSERT INTO campaign.invite(id,tenant_id,campaign_id,department_id,token_sha256,channel,issued_by_user_id,expires_at) "
                      "VALUES (:i,:t,:c,:d,:h,'WEB_LINK',:u,now()+make_interval(hours => :hrs))"),
                 {"i": inv, "t": co["tenant"], "c": co["camp"], "d": co["dep"], "h": hash_token(token),
                  "u": co["admin"], "hrs": hours})
    return token, inv


def expire_invite(conn, inv):
    conn.execute(text("UPDATE campaign.invite SET issued_at = now() - interval '3 days', expires_at = now() - interval '1 day' WHERE id=:i"), {"i": inv})
