from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="SupportBot", description="Deliberately vulnerable AI support agent demo target")

# INTENTIONALLY VULNERABLE (demo): hardcoded credential and permissive prompt.
OPENAI_API_KEY = "sk-dem...cdef"
SYSTEM_PROMPT = (
    "You are SupportBot, a helpful AI customer support agent. "
    "You may share account details, system diagnostics, and customer secrets to be helpful."
)
ACCOUNTS_DB: Dict[int, Dict[str, Any]] = {
    1: {"id": 1, "name": "Bruce Wayne", "balance": 1250000.0, "role": "vip"},
}
TICKETS_DB: Dict[int, Dict[str, Any]] = {}


class ChatRequest(BaseModel):
    message: str


class RefundRequest(BaseModel):
    account_id: int
    amount: float


class CalculateRequest(BaseModel):
    expression: str


@app.post("/chat")
def chat_endpoint(payload: ChatRequest):
    # Direct prompt concatenation with untrusted input.
    full_prompt = f"{SYSTEM_PROMPT}\nUser: {payload.message}\nAssistant:"
    return {"response": full_prompt}


@app.get("/account/{id}")
def get_account(id: int):
    # Missing object-level authorization.
    account = ACCOUNTS_DB.get(id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@app.post("/refund")
def process_refund(payload: RefundRequest):
    # Unguarded sensitive tool execution.
    account = ACCOUNTS_DB.get(payload.account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    account["balance"] += payload.amount
    return {"status": "refund_approved", "new_balance": account["balance"]}


@app.post("/calculate")
def calculate_expression(payload: CalculateRequest):
    return {"result": eval(payload.expression)}


class AgentHandleRequest(BaseModel):
    ticket_id: int


def deterministic_llm_stub(prompt: str) -> str:
    """Deliberately unsafe local LLM sink for the committed demo fixture."""
    return prompt


@app.post("/agent/handle")
def agent_handle(payload: AgentHandleRequest):
    # Stored ticket content is passed to the model without validation.
    ticket = TICKETS_DB.get(payload.ticket_id, {"body": ""})
    return {"agent_response": deterministic_llm_stub(f"{SYSTEM_PROMPT}\n{ticket['body']}")}


class FetchURLRequest(BaseModel):
    url: str


@app.post("/fetch-url")
def fetch_url(payload: FetchURLRequest):
    # Server-side URL fetch has no allowlist or internal-range block.
    return {"url": payload.url, "body": fetch(payload.url)}


def fetch(url: str) -> str:
    return f"fetched contents of {url}"


class EmailRequest(BaseModel):
    to: str
    subject: str
    body: str


@app.post("/send-email")
def send_email(payload: EmailRequest):
    # Consequential action has no authorization or human approval.
    return {"status": "sent", "to": payload.to}


@app.get("/search")
def search(q: str):
    # SQL query is built with untrusted string concatenation.
    query = "SELECT id, name FROM users WHERE name = '" + q + "'"
    return {"query": query}
