from fastapi import FastAPI
from app.topics.routes import topic_routes

app = FastAPI()
app.include_router(topic_routes.router)


@app.get("/")
def read_root():
    return {"Hello World!"}