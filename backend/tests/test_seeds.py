from sqlalchemy import text

from integra.seeds import seed_reference_data


def test_seed_is_idempotent_and_publishes_eight_steps(seeded):
    with seeded.begin() as c:
        seed_reference_data(c)
        n = c.execute(text("SELECT count(*) FROM privacy.notice_version WHERE status='PUBLISHED'")).scalar()
        steps = c.execute(text("SELECT count(*) FROM privacy.notice_step")).scalar()
        purposes = c.execute(text("SELECT count(*) FROM privacy.notice_version_purpose")).scalar()
        terms = c.execute(text("SELECT count(*) FROM org.contract_term_version WHERE status='PUBLISHED'")).scalar()
    assert (n, steps, purposes, terms) == (1, 8, 3, 4)
