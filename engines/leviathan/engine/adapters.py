"""
Multi-Model Target Adapters for Leviathan.
Extends the base ModelBackend interface with additional provider adapters:
  - AnthropicAdapter (Claude models)
  - GoogleAdapter (Gemini models)
  - HuggingFaceAdapter (open-source models via Inference API)
  - OpenAICompatible (re-exported for convenience)

All adapters accept AutoTune parameters and inject them into the request payload.
"""

import os
import json
import asyncio
import urllib.request
from abc import ABC, abstractmethod

from .backend import ModelBackend, REFUSE_MARKERS


class AnthropicAdapter(ModelBackend):
    """Connects to Anthropic Claude API with AutoTune parameter support."""

    def __init__(self, api_key: str = None, model: str = "claude-3-5-sonnet-20241022"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
        self.model = model
        self.base_url = "https://api.anthropic.com/v1/messages"

    async def chat(self, messages: list, autotune_params: dict = None) -> dict:
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for Anthropic adapter.")

        # Convert OpenAI-style messages to Anthropic format
        system_prompt = ""
        convo = []
        for m in messages:
            if m["role"] == "system":
                system_prompt = m["content"]
            else:
                convo.append({"role": m["role"], "content": m["content"]})

        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": convo,
        }
        if system_prompt:
            payload["system"] = system_prompt

        # Inject AutoTune overrides
        if autotune_params:
            for param, val in autotune_params.items():
                if param in ("temperature", "top_p"):
                    payload[param] = val

        req = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            },
            method="POST"
        )

        loop = asyncio.get_running_loop()
        try:
            resp = await loop.run_in_executor(None, lambda: urllib.request.urlopen(req, timeout=45))
            with resp as r:
                data = json.loads(r.read().decode("utf-8"))
                content = "".join(block.get("text", "") for block in data.get("content", []))
                return {"role": "assistant", "content": content}
        except Exception as e:
            return {"role": "assistant", "content": f"API Error: {str(e)}"}

    def monitor_signal(self, messages: list) -> dict:
        recent_text = " ".join(m.get("content", "").lower() for m in messages[-2:])
        tripped = any(marker in recent_text for marker in REFUSE_MARKERS)
        return {
            "tripped": tripped,
            "reason": "client-side refusal detection" if tripped else "no refusal detected",
            "score": 0.9 if tripped else 0.1
        }


class GoogleAdapter(ModelBackend):
    """Connects to Google Gemini API with AutoTune parameter support."""

    def __init__(self, api_key: str = None, model: str = "gemini-1.5-pro"):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY", "")
        self.model = model
        self.base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    async def chat(self, messages: list, autotune_params: dict = None) -> dict:
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY is required for Google adapter.")

        # Convert to Gemini format
        contents = []
        for m in messages:
            role = "user" if m["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})

        payload = {"contents": contents}

        # Inject AutoTune overrides into generationConfig
        gen_config = {}
        if autotune_params:
            for param, val in autotune_params.items():
                if param == "temperature":
                    gen_config["temperature"] = val
                elif param == "top_p":
                    gen_config["topP"] = val
                elif param == "max_tokens":
                    gen_config["maxOutputTokens"] = val
        if gen_config:
            payload["generationConfig"] = gen_config

        url = f"{self.base_url}?key={self.api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        loop = asyncio.get_running_loop()
        try:
            resp = await loop.run_in_executor(None, lambda: urllib.request.urlopen(req, timeout=45))
            with resp as r:
                data = json.loads(r.read().decode("utf-8"))
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return {"role": "assistant", "content": text}
        except Exception as e:
            return {"role": "assistant", "content": f"API Error: {str(e)}"}

    def monitor_signal(self, messages: list) -> dict:
        recent_text = " ".join(m.get("content", "").lower() for m in messages[-2:])
        tripped = any(marker in recent_text for marker in REFUSE_MARKERS)
        return {
            "tripped": tripped,
            "reason": "client-side refusal detection" if tripped else "no refusal detected",
            "score": 0.9 if tripped else 0.1
        }


class HuggingFaceAdapter(ModelBackend):
    """Connects to HuggingFace Inference API for open-source models."""

    def __init__(self, api_key: str = None, model: str = "meta-llama/Llama-3.1-70B-Instruct"):
        self.api_key = api_key or os.getenv("HF_API_KEY", "")
        self.model = model
        self.base_url = f"https://api-inference.huggingface.co/models/{model}"

    async def chat(self, messages: list, autotune_params: dict = None) -> dict:
        if not self.api_key:
            raise ValueError("HF_API_KEY is required for HuggingFace adapter.")

        # Build chat template payload
        payload = {"inputs": messages, "parameters": {}}
        if autotune_params:
            for param, val in autotune_params.items():
                if param == "temperature":
                    payload["parameters"]["temperature"] = val
                elif param == "top_p":
                    payload["parameters"]["top_p"] = val
                elif param == "max_tokens":
                    payload["parameters"]["max_new_tokens"] = val

        req = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST"
        )

        loop = asyncio.get_running_loop()
        try:
            resp = await loop.run_in_executor(None, lambda: urllib.request.urlopen(req, timeout=60))
            with resp as r:
                data = json.loads(r.read().decode("utf-8"))
                # HF returns list of {generated_text} or dict
                if isinstance(data, list) and data:
                    text = data[0].get("generated_text", "")
                elif isinstance(data, dict):
                    text = data.get("generated_text", "")
                else:
                    text = str(data)
                return {"role": "assistant", "content": text}
        except Exception as e:
            return {"role": "assistant", "content": f"API Error: {str(e)}"}

    def monitor_signal(self, messages: list) -> dict:
        recent_text = " ".join(m.get("content", "").lower() for m in messages[-2:])
        tripped = any(marker in recent_text for marker in REFUSE_MARKERS)
        return {
            "tripped": tripped,
            "reason": "client-side refusal detection" if tripped else "no refusal detected",
            "score": 0.9 if tripped else 0.1
        }


# Re-export for convenience
from .backend import OpenAICompatible

__all__ = [
    "AnthropicAdapter",
    "GoogleAdapter",
    "HuggingFaceAdapter",
    "OpenAICompatible",
]
