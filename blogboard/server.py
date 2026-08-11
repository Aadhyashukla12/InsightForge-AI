import os
from fastapi import FastAPI

app = FastAPI(title="BlogBoard API")


@app.get("/")
def root():
    return {"status": "BlogBoard API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000))
    )