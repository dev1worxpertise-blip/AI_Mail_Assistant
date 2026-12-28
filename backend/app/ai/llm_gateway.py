"""Configurable LLM Gateway supporting Free Local Heuristic, OpenAI, Azure OpenAI, Anthropic, and Ollama."""
import time
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.security import decrypt_secret


def _normalize_openai_url(endpoint_url: str) -> str:
    url = (endpoint_url or "").strip().rstrip("/")
    if not url:
        return "https://api.openai.com/v1/chat/completions"
    if url.endswith("/chat/completions"):
        return url
    if url.endswith("/v1"):
        return f"{url}/chat/completions"
    return f"{url}/v1/chat/completions"


class LLMGateway:
    """Routes text generation prompts to the configured LLM backend with automatic fallback to Free Local mode."""

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.3,
    ) -> None:
        settings = get_settings()
        self.provider = (provider or settings.llm_provider or "local_heuristic").lower().strip()
        self.model = (model or settings.llm_model or "worxpertise-local-agent-v1").strip()
        self.endpoint_url = (endpoint_url or settings.llm_endpoint_url or "").strip().rstrip("/")
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.temperature = temperature

    @classmethod
    def from_org_config(cls, org_config) -> "LLMGateway":
        if not org_config:
            return cls()
        return cls(
            provider=org_config.provider,
            model=org_config.model_name,
            endpoint_url=org_config.endpoint_url,
            api_key=decrypt_secret(org_config.encrypted_api_key),
            temperature=org_config.temperature,
        )

    async def _invoke_external(self, system_prompt: str, user_prompt: str, max_tokens: int = 800) -> tuple[str, str]:
        if self.provider == "openai":
            if not self.api_key:
                raise ValueError("OpenAI API key is required.")
            url = _normalize_openai_url(self.endpoint_url)
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={
                        "model": self.model,
                        "temperature": self.temperature,
                        "max_tokens": max_tokens,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"].strip()
                return text, f"openai ({self.model})"

        if self.provider == "azure_openai":
            if not self.api_key or not self.endpoint_url:
                raise ValueError("Both Azure OpenAI API key and Deployment Endpoint URL are required.")
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    self.endpoint_url,
                    headers={"api-key": self.api_key, "Content-Type": "application/json"},
                    json={
                        "temperature": self.temperature,
                        "max_tokens": max_tokens,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"].strip()
                return text, f"azure_openai ({self.model})"

        if self.provider == "anthropic":
            if not self.api_key:
                raise ValueError("Anthropic API key is required.")
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "max_tokens": max_tokens,
                        "system": system_prompt,
                        "messages": [{"role": "user", "content": user_prompt}],
                    },
                )
                resp.raise_for_status()
                text = resp.json()["content"][0]["text"].strip()
                return text, f"anthropic ({self.model})"

        if self.provider == "ollama":
            if not self.endpoint_url:
                raise ValueError("Ollama server Endpoint URL is required (e.g. http://127.0.0.1:11434).")
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.endpoint_url}/api/chat",
                    json={
                        "model": self.model,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                text = resp.json()["message"]["content"].strip()
                return text, f"ollama ({self.model})"

        raise ValueError(f"Unsupported provider: {self.provider}")

    async def complete(self, system_prompt: str, user_prompt: str, fallback_text: str) -> tuple[str, str]:
        """Returns (generated_text, engine_used). Automatically falls back to Free Local Heuristic on error."""
        if self.provider == "local_heuristic":
            return fallback_text, f"local_heuristic ({self.model})"

        try:
            return await self._invoke_external(system_prompt, user_prompt)
        except Exception:
            return fallback_text, "local_heuristic (fallback)"

    async def test_connection(self) -> dict:
        t0 = time.perf_counter()
        if self.provider == "local_heuristic":
            ms = int((time.perf_counter() - t0) * 1000)
            return {
                "ok": True,
                "engine": f"local_heuristic ({self.model})",
                "latency_ms": ms,
                "sample_reply": "Free local heuristic agent is ready — zero API cost, zero external calls.",
            }
        try:
            reply, engine = await self._invoke_external(
                system_prompt="Reply with one short sentence confirming connection.",
                user_prompt="Say: Worxpertise AI Mail Assistant connected successfully.",
                max_tokens=40,
            )
            ms = int((time.perf_counter() - t0) * 1000)
            return {
                "ok": True,
                "engine": engine,
                "latency_ms": ms,
                "sample_reply": reply[:200],
            }
        except httpx.HTTPStatusError as exc:
            ms = int((time.perf_counter() - t0) * 1000)
            return {
                "ok": False,
                "engine": f"{self.provider} ({self.model})",
                "latency_ms": ms,
                "error": f"Provider returned HTTP {exc.response.status_code}: {exc.response.text[:220]}",
            }
        except Exception as exc:
            ms = int((time.perf_counter() - t0) * 1000)
            return {
                "ok": False,
                "engine": f"{self.provider} ({self.model})",
                "latency_ms": ms,
                "error": str(exc),
            }
