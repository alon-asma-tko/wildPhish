from app import db as db_module


def test_job_lifecycle(tmp_path):
    db = db_module.Database(tmp_path / "test.db")
    job_id = db.create_job("phish")
    job = db.get_job(job_id)
    assert job["status"] == "queued"
    assert job["url_class"] == "phish"

    db.update_job(job_id, status="running", stage="dns", progress_done=3, progress_total=10)
    job = db.get_job(job_id)
    assert job["status"] == "running"
    assert job["progress_done"] == 3

    db.update_job(job_id, status="done")
    assert db.active_job() is None


def test_lookup_caches_roundtrip(tmp_path):
    db = db_module.Database(tmp_path / "test.db")

    assert db.get_dns("example.com") is None
    db.put_dns("example.com", "93.184.216.34", 300.0, 1, 2)
    row = db.get_dns("example.com")
    assert row["ip"] == "93.184.216.34"
    assert row["ip_count"] == 1

    db.put_geo("93.184.216.34", "US", 37.75, -97.82, "Example Org")
    assert db.get_geo("93.184.216.34")["country"] == "US"

    db.put_whois("example.com", "1995-01-01", "2030-01-01", "Example Registrar", "John Doe")
    row = db.get_whois("example.com")
    assert row["registrar"] == "Example Registrar"
    assert "John Doe" in row["registrant"]

    stats = db.cache_stats()
    assert stats == {"cache_dns": 1, "cache_geo": 1, "cache_whois": 1}


def test_fail_stale_jobs(tmp_path):
    db = db_module.Database(tmp_path / "test.db")
    job_id = db.create_job("benign")
    db.update_job(job_id, status="running")
    assert db.fail_stale_jobs() == 1
    assert db.get_job(job_id)["status"] == "failed"
