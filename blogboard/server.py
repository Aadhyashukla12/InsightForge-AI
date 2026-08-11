import os
from datetime import datetime, timezone, timedelta

from fastapi import FastAPI
from pydantic import BaseModel

from blogboard.graph.graph import graph

app = FastAPI(title="BlogBoard API")


class GenerateRequest(BaseModel):
    domain: str | None = None
    dry_run: bool = False


@app.get("/")
def root():
    return {"status": "BlogBoard API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate")
def generate_article(request: GenerateRequest):
    ist = timezone(timedelta(hours=5, minutes=30))
    date_str = datetime.now(ist).strftime("%Y-%m-%d")

    initial_state = {
        "date": date_str,
        "dry_run": request.dry_run,
    }

    if request.domain:
        initial_state["domain"] = request.domain

    config = {
        "configurable": {
            "thread_id": f"api-{date_str}"
        }
    }

    final_state = graph.invoke(
        initial_state,
        config=config
    )

    return {
        "success": True,
        "domain": final_state.get("domain"),
        "topic": final_state.get("topic"),
        "title": final_state.get("title"),
        "description": final_state.get("description"),
        "slug": final_state.get("slug"),
        "read_time": final_state.get("read_time"),
        "md_path": final_state.get("md_path"),
        "revision_needed": final_state.get("revision_needed", False),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000))
    )