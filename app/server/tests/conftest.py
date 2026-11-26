import pytest

from app.server.config import Settings
from app.server.db.engine import init_db, make_engine


@pytest.fixture(scope="session")
def engine():
    eng = make_engine(Settings(_env_file=None).test_database_url)
    init_db(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def conn(engine):
    """Kết nối trong một transaction, rollback sau mỗi test để DB test luôn sạch."""
    with engine.connect() as c:
        tx = c.begin()
        yield c
        tx.rollback()
