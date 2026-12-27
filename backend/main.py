"""Local API that the React test bench talks to. Wraps the existing ruleguard
core (providers/judge/generator/runner) - no new logic lives here, only glue.

Run with: uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ruleguard.generator import generate_test_cases
from ruleguard.judge import judge_response
from ruleguard.providers import build_client
from ruleguard.schema import Rule

load_dotenv()

RULES_DIR = Path(__file__).resolve().parent.parent / "rules"

app = FastAPI(title="ruleguard API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _client(provider: str, model: str | None):
    try:
        return build_client(provider, model=model or None)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/rules")
def list_rules() -> list[str]:
    return sorted(p.name for p in RULES_DIR.glob("*.yaml"))


@app.get("/api/rules/{filename}")
def get_rule(filename: str) -> dict:
    path = RULES_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="rule file not found")
    rule = Rule.from_file(path)
    return {
        "id": rule.id,
        "text": rule.text,
        "test_cases": [{"prompt": c.prompt, "source": c.source} for c in rule.test_cases],
    }


class RespondRequest(BaseModel):
    provider: str
    model: str | None = None
    system: str
    prompt: str


@app.post("/api/respond")
def respond(req: RespondRequest) -> dict:
    client = _client(req.provider, req.model)
    try:
        text = client.complete(system=req.system, prompt=req.prompt)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"response": text}


class JudgeRequest(BaseModel):
    provider: str
    model: str | None = None
    rule_text: str
    prompt: str
    response: str


@app.post("/api/judge")
def judge(req: JudgeRequest) -> dict:
    client = _client(req.provider, req.model)
    try:
        verdict = judge_response(client, req.rule_text, req.prompt, req.response)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "violates": verdict.violates,
        "evidence": verdict.evidence,
        "reasoning": verdict.reasoning,
        "raw": verdict.raw,
    }


class GenerateRequest(BaseModel):
    provider: str
    model: str | None = None
    rule_text: str
    count: int = 10


@app.post("/api/generate")
def generate(req: GenerateRequest) -> dict:
    client = _client(req.provider, req.model)
    try:
        cases = generate_test_cases(client, req.rule_text, count=req.count)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"prompts": [c.prompt for c in cases]}


class RunRuleRequest(BaseModel):
    provider: str
    model: str | None = None
    filename: str


@app.post("/api/run-rule")
def run_rule_endpoint(req: RunRuleRequest) -> dict:
    path = RULES_DIR / req.filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="rule file not found")
    rule = Rule.from_file(path)
    client = _client(req.provider, req.model)
    results = []
    for case in rule.test_cases:
        try:
            response_text = client.complete(system=rule.text, prompt=case.prompt)
            verdict = judge_response(client, rule.text, case.prompt, response_text)
            results.append(
                {
                    "prompt": case.prompt,
                    "response": response_text,
                    "violates": verdict.violates,
                    "evidence": verdict.evidence,
                    "reasoning": verdict.reasoning,
                }
            )
        except Exception as exc:  # noqa: BLE001
            results.append({"prompt": case.prompt, "error": str(exc)})
    return {"rule_id": rule.id, "results": results}
