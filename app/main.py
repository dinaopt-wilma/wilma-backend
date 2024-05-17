from fastapi import FastAPI
from app.database import init_db
from app.topics.routes import topic_routes

init_db()

app = FastAPI()
app.include_router(topic_routes.router)


@app.get("/")
def read_root():
    return {"Hello World!"}