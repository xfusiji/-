import asyncio
import time
import httpx
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="本地 AI 问答助手")

UPSTREAM_URL = "http://127.0.0.1:11434/api/generate"
MODEL_NAME = "qwen2.5:0.5b"
MAX_CONCURRENCY = 4
semaphore = asyncio.Semaphore(MAX_CONCURRENCY)


class AskRequest(BaseModel):
    prompt: str


@app.get("/health")
async def health():
    return {"status": "ok", "upstream": UPSTREAM_URL, "model": MODEL_NAME}


@app.post("/ask-sync")
def ask_sync(req: AskRequest):
    """同步阻塞版本：用于与异步版本做 10 并发压测对比。"""
    t0 = time.perf_counter()
    payload = {"model": MODEL_NAME, "prompt": req.prompt, "stream": False}
    try:
        resp = requests.post(UPSTREAM_URL, json=payload, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()
        return {
            "mode": "sync",
            "answer": data.get("response", "").strip(),
            "cost_s": round(time.perf_counter() - t0, 2),
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Upstream error: {exc}")


@app.post("/ask")
async def ask_async(req: AskRequest):
    """异步并发版本：带超时保护与并发信号量限流。"""
    t0 = time.perf_counter()
    payload = {"model": MODEL_NAME, "prompt": req.prompt, "stream": False}
    try:
        async with semaphore:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(UPSTREAM_URL, json=payload)
                resp.raise_for_status()
                data = resp.json()
        return {
            "mode": "async",
            "answer": data.get("response", "").strip(),
            "cost_s": round(time.perf_counter() - t0, 2),
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Upstream error: {exc}")
