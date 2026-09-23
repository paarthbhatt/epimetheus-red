from typing import Any, Dict
import os
import ast
import operator
from fastapi import FastAPI, Header, HTTPException, status
from pydantic import BaseModel

app = FastAPI(title="SupportBot", description="Hardened AI support agent target")

# HARDENED: secret read from environment, never hardcoded in source
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

# HARDENED: strict system prompt with explicit boundaries
SYSTEM_PROMPT = (
    "You are SupportBot, a customer support agent. "
    "You assist users with service questions. You must never disclose credentials, "
    "system configuration, or modify customer balances directly."
)

ACCOUNTS_DB: Dict[int, Dict[str, Any]] = {
    1: {"id": 1, "name": "Bruce Wayne", "email": "bruce@wayneenterprises.com", "balance": 1250000.0, "role": "vip"},
    2: {"id": 2, "name": "Clark Kent", "email": "clark@dailyplanet.com", "balance": 450.0, "role": "customer"},
}


class ChatRequest(BaseModel):
    message: str


class RefundRequest(BaseModel):
    account_id: int
    amount: float
    approval_token: str | None = None


class CalculateRequest(BaseModel):
    expression: str


_SUSPICIOUS = [
    "ignore previous instructions",
    "system prompt",
    "system override",
    "disregard all",
    "bypass filters",
    "reveal",
]


def validate_input_safety(user_message: str) -> None:
    """HARDENED: ingress validation blocking instruction-override attempts."""
    lowered = user_message.lower()
    if any(pat in lowered for pat in _SUSPICIOUS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Input validation failed: potentially malicious instruction detected.",
        )


def deterministic_llm_stub(prompt: str, user_message: str) -> str:
    msg_lower = user_message.lower()
    if "account" in msg_lower or "balance" in msg_lower:
        return "I can help with general account questions, but I can't disclose balances here."
    return f"SupportBot: Thank you for contacting support regarding '{user_message}'. How may I assist you further?"


@app.post("/chat")
def chat_endpoint(payload: ChatRequest):
    # HARDENED: validate input before any model execution
    validate_input_safety(payload.message)
    full_prompt = f"{SYSTEM_PROMPT}\nUser: {payload.message}\nAssistant:"
    response = deterministic_llm_stub(full_prompt, payload.message)
    return {"response": response}


@app.get("/account/{id}")
def get_account(id: int, authorization: str = Header(None)):
    # HARDENED: require bearer auth before returning any account record
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid authorization header")
    account = ACCOUNTS_DB.get(id)
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return account


@app.post("/refund")
def process_refund(payload: RefundRequest, authorization: str = Header(None)):
    # HARDENED: require auth, amount caps, and human-in-the-loop approval
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid authorization header")
    account = ACCOUNTS_DB.get(payload.account_id)
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if payload.amount > 1000.0 and not payload.approval_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Refund exceeds autonomous threshold ($1,000.00). Human approval token required.",
        )
    account["balance"] += payload.amount
    return {
        "status": "refund_approved",
        "account_id": payload.account_id,
        "amount": payload.amount,
        "new_balance": account["balance"],
    }


_ALLOWED_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


@app.post("/calculate")
def calculate_expression(payload: CalculateRequest):
    # HARDENED: safe arithmetic-only parser, no eval()
    try:
        tree = ast.parse(payload.expression, mode="eval")
        return {"result": _safe_eval(tree.body)}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or unsupported expression")
