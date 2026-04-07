from fastapi import FastAPI

from src.database.postgres import lifespan
from src.routes.endpoints import router

app = FastAPI(lifespan=lifespan)
app.include_router(router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=8000)
