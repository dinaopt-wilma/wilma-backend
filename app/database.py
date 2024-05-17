from sqlmodel import create_engine, SQLModel, Session
from dotenv import load_dotenv, find_dotenv
import os

load_dotenv(find_dotenv())

engine = create_engine(
    os.environ.get("DB_URL")
)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
