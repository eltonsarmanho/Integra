"""Garantias do schema: RLS, append-only, imutabilidade e FKs compostas."""
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from tests.conftest import APP_URL


def _mk_company(conn, label="a"):
    """Cria empresa + setor + campanha + convite com o dono do banco (sintético)."""
    admin = uuid.uuid4()
    conn.execute(text("INSERT INTO iam.user_account(id,email,display_name,role_code,password_hash) "
                      "VALUES (:i,:e,'Admin','PLATFORM_ADMIN','x')"),
                 {"i": admin, "e": f"{label}-{admin}@teste.invalid"})
    inv = uuid.uuid4()
    conn.execute(text("INSERT INTO org.registration_invite(id,token_sha256,prospect_label,issued_by_user_id,expires_at) "
                      "VALUES (:i, decode(md5(CAST(:i AS text))||md5(CAST(:i AS text)),'hex'), 'x', :u, now()+interval '1 day')"),
                 {"i": inv, "u": admin})
    t = uuid.uuid4()
    conn.execute(text("INSERT INTO org.company(id,registration_invite_id,cnpj,legal_name,activity_sector_code,size_code,total_employees) "
                      "VALUES (:t,:i,:c,'Empresa Sintética','SERVICES','EPP',100)"),
                 {"t": t, "i": inv, "c": str(int(uuid.uuid4().int % 10**14)).zfill(14)})
    dep = uuid.uuid4()
    conn.execute(text("INSERT INTO org.department(id,tenant_id,name,headcount) VALUES (:d,:t,'Operações',50)"),
                 {"d": dep, "t": t})
    camp = uuid.uuid4()
    conn.execute(text("INSERT INTO campaign.campaign(id,tenant_id,code,title,planned_start_date,duration_days,timezone) "
                      "VALUES (:c,:t,'C1','Piloto',current_date,30,'America/Sao_Paulo')"),
                 {"c": camp, "t": t})
    return {"admin": admin, "tenant": t, "dep": dep, "camp": camp}


@pytest.fixture
def app_engine(owner):
    eng = create_engine(APP_URL)
    yield eng
    eng.dispose()


def test_rls_isolates_tenants(owner, app_engine):
    with owner.begin() as c:
        a = _mk_company(c, "a")
        b = _mk_company(c, "b")
    with app_engine.begin() as c:
        c.execute(text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(a["tenant"])})
        rows = c.execute(text("SELECT id FROM org.department")).scalars().all()
    assert rows == [a["dep"]]
    assert b["dep"] not in rows


def test_no_tenant_context_sees_nothing(owner, app_engine):
    with owner.begin() as c:
        _mk_company(c)
    with app_engine.begin() as c:
        assert c.execute(text("SELECT count(*) FROM org.department")).scalar() == 0


def test_cross_tenant_fk_is_rejected(owner):
    with owner.begin() as c:
        a = _mk_company(c, "a")
        b = _mk_company(c, "b")
    with pytest.raises(DBAPIError), owner.begin() as c:
        c.execute(text("INSERT INTO campaign.invite(id,tenant_id,campaign_id,department_id,token_sha256,channel,"
                       "issued_by_user_id,expires_at) VALUES (:i,:t,:c,:d,decode(repeat('ab',32),'hex'),'WEB_LINK',:u,now()+interval '1 day')"),
                  {"i": uuid.uuid4(), "t": a["tenant"], "c": a["camp"], "d": b["dep"], "u": a["admin"]})


def test_audit_is_append_only_for_app_role(owner, app_engine):
    with app_engine.begin() as c:
        c.execute(text("INSERT INTO audit.access_event(id,actor_kind,action,outcome) VALUES (:i,'SYSTEM','x','ALLOWED')"),
                  {"i": uuid.uuid4()})
    with pytest.raises(DBAPIError), app_engine.begin() as c:
        c.execute(text("UPDATE audit.access_event SET action='y'"))
    with pytest.raises(DBAPIError), owner.begin() as c:  # trigger vale até para o dono
        c.execute(text("DELETE FROM audit.access_event"))


def test_published_notice_is_immutable(owner):
    nid, vid = uuid.uuid4(), uuid.uuid4()
    with owner.begin() as c:
        c.execute(text("INSERT INTO privacy.notice(id,code,title) VALUES (:i,'T-' || CAST(:i AS text),'t')"), {"i": nid})
        c.execute(text("INSERT INTO privacy.notice_version(id,notice_id,version_label,steps_count,body_text,body_sha256) "
                       "VALUES (:v,:n,'1.0',1,'corpo',decode(repeat('00',32),'hex'))"), {"v": vid, "n": nid})
        c.execute(text("INSERT INTO privacy.notice_step(notice_version_id,step_number,title,body_text,body_sha256) "
                       "VALUES (:v,1,'e','c',decode(repeat('00',32),'hex'))"), {"v": vid})
        c.execute(text("UPDATE privacy.notice_version SET status='PUBLISHED', published_at=now(), "
                       "approved_by_user_id=NULL WHERE id=:v"), {"v": vid})
    with pytest.raises(DBAPIError), owner.begin() as c:
        c.execute(text("UPDATE privacy.notice_version SET body_text='outro' WHERE id=:v"), {"v": vid})
    with pytest.raises(DBAPIError), owner.begin() as c:
        c.execute(text("UPDATE privacy.notice_step SET body_text='outro' WHERE notice_version_id=:v"), {"v": vid})
