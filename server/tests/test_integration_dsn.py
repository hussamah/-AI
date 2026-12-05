from app.db.repo import integration_dsn


def test_integration_dsn_drops_unknown_params():
    url = "postgres://u.ref:pw@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require&supa=base-pooler.x"
    out = integration_dsn({"POSTGRES_URL": url})
    assert (
        out
        == "postgres://u.ref:pw@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require"
    )


def test_integration_dsn_empty_without_env():
    assert integration_dsn({}) == ""


def test_ready_reports_memory_store(client):
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "memory"}
