import contextvars

from sqlmodel import create_engine, Session

db_url_context = contextvars.ContextVar("db_url", default=None)
user_id_context = contextvars.ContextVar("user_id", default=None)


def set_db_url(db_url: str = None, user_id: str = None) -> None:
    if user_id:
        db_url = f"postgresql://postgres:postgres@db_{user_id}:5432"
        set_user(user_id=user_id)
    db_url_context.set(db_url)


def set_user(user_id: str) -> None:
    user_id_context.set(user_id)


def get_session():
    db_url = db_url_context.get()
    engine = create_engine(db_url)

    with Session(engine) as session:
        yield session
