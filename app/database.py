import os

from dotenv import load_dotenv, find_dotenv
from sqlmodel import create_engine, Session

load_dotenv(find_dotenv())

engine = create_engine(
    os.environ.get("DB_URL")
)


def get_session():
    with Session(engine) as session:
        yield session
