"""
Startup health checks for required services.
Call check_all() before running the pipeline to fail fast with clear messages.
"""
from __future__ import annotations


def check_neo4j(uri: str, user: str, password: str) -> tuple[bool, str]:
    """Return (ok, message) for Neo4j connectivity."""
    try:
        from neo4j import GraphDatabase
        driver = GraphDatabase.driver(uri, auth=(user, password))
        with driver.session() as session:
            session.run("RETURN 1").consume()
        driver.close()
        return True, f"Neo4j OK ({uri})"
    except Exception as exc:
        return False, f"Neo4j FAILED ({uri}): {exc}"


def check_redis(url: str) -> tuple[bool, str]:
    """Return (ok, message) for Redis connectivity."""
    try:
        import redis
        r = redis.from_url(url, socket_connect_timeout=3)
        r.ping()
        return True, f"Redis OK ({url})"
    except Exception as exc:
        return False, f"Redis FAILED ({url}): {exc}"


def check_all(raise_on_failure: bool = True) -> list[tuple[bool, str]]:
    """
    Run all health checks. If raise_on_failure=True, raises RuntimeError
    on the first failure so the pipeline exits immediately with a clear message.
    """
    from config.settings import settings

    results = [
        check_neo4j(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password),
        check_redis(settings.redis_url),
    ]

    if raise_on_failure:
        for ok, msg in results:
            if not ok:
                raise RuntimeError(f"Health check failed: {msg}")

    return results
