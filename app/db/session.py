from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.models import exercise as _exercise  # noqa: F401
from app.models import user as _user  # noqa: F401
from app.models import workout as _workout  # noqa: F401
from app.models.base import Base


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None
_schema_ready = False


def _build_connect_args(database_url: str) -> dict[str, bool]:
    if database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


def configure_database(database_url: str | None = None, *, echo: bool = False) -> Engine:
    global _engine, _session_factory, _schema_ready

    resolved_url = database_url or settings.DATABASE_URL
    if not resolved_url:
        raise ValueError("DATABASE_URL 未配置，无法初始化数据库连接。")

    _engine = create_engine(
        resolved_url,
        echo=echo,
        future=True,
        pool_pre_ping=True,
        connect_args=_build_connect_args(resolved_url),
    )
    _session_factory = sessionmaker(
        bind=_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )
    _schema_ready = False
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        return configure_database()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    if _session_factory is None:
        configure_database()
    assert _session_factory is not None
    return _session_factory


def create_all_tables(engine: Engine | None = None) -> None:
    global _schema_ready
    target_engine = engine or get_engine()
    Base.metadata.create_all(bind=target_engine)
    _schema_ready = True


def get_db_session() -> Generator[Session, None, None]:
    if not _schema_ready:
        create_all_tables()
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
