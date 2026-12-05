from app.db.repo import integration_dsn


def test_integration_dsn_drops_unknown_params():
    url = "postgres://u.ref:pw@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require&supa=base-pooler.x"
    out = integration_dsn({"POSTGRES_URL": url})
    assert (
        out
        == "postgres://u.ref:pw@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require"
    )


def test_integration_dsn_moves_direct_host_to_pooler():
    env = {
        "POSTGRES_URL": "postgres://postgres:p%40ss@db.abc.supabase.co:5432/postgres?supa=x",
        "POSTGRES_POOLER_HOST": "aws-0-eu-central-1.pooler.supabase.com",
    }
    out = integration_dsn(env)
    assert out == (
        "postgres://postgres.abc:p%40ss@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
        "?sslmode=require"
    )


def test_integration_dsn_empty_without_env():
    assert integration_dsn({}) == ""


def test_ready_reports_memory_store(client):
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "memory"}


def test_integration_dsn_uses_default_pooler():
    env = {"POSTGRES_URL": "postgresql://postgres:pw@db.abc.supabase.co:5432/postgres"}
    out = integration_dsn(env)
    assert "@aws-0-eu-central-1.pooler.supabase.com:6543/" in out
    assert out.startswith("postgresql://postgres.abc:pw@")


def test_integration_dsn_password_with_brackets():
    env = {"POSTGRES_URL": "postgres://postgres:a[b]c@d@db.abc.supabase.co:5432/postgres?supa=x"}
    out = integration_dsn(env)
    assert out == (
        "postgres://postgres.abc:a%5Bb%5Dc%40d@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
        "?sslmode=require"
    )


def test_normalize_dsn_moves_pasted_direct_url():
    from app.db.repo import normalize_dsn

    out = normalize_dsn("postgresql://postgres:pw@db.abc.supabase.co:5432/postgres", {})
    assert out.startswith(
        "postgresql://postgres.abc:pw@aws-0-eu-central-1.pooler.supabase.com:6543/"
    )
    pooled = "postgresql://postgres.abc:pw@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
    assert normalize_dsn(pooled, {}) == pooled + "?sslmode=require"
