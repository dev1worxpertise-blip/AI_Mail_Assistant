"""Configurable LLM Gateway supporting OpenAI, Azure OpenAI, Anthropic, Ollama, and Local Heuristic Fallback."""
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.security import decrypt_secret


class LLMGateway:
    """Routes text generation prompts to the configured LLM backend or deterministic local fallback."""

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.3,
    ) -> None:
        settings = get_settings()
        self.provider = (provider or settings.llm_provider or "local_heuristic").lower()
        self.model = model or settings.llm_model
        self.endpoint_url = (endpoint_url or settings.llm_endpoint_url or "").rstrip("/")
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

    async def complete(self, system_prompt: str, user_prompt: str, fallback_text: str) -> tuple[str, str]:
        """Returns (generated_text, engine_used)."""
        if self.provider == "local_heuristic":
            return fallback_text, f"local_heuristic ({self.model})"

        try:
            if self.provider == "openai" and self.api_key:
                url = self.endpoint_url or "https://api.openai.com/v1/chat/completions"
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        url,
                        headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                        json={
                            "model": self.model,
                            "temperature": self.temperature,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    text = resp.json()["choices"][0]["message"]["content"].strip()
                    return text, f"openai ({self.model})"

            if self.provider == "azure_openai" and self.api_key and self.endpoint_url:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        self.endpoint_url,
                        headers={"api-key": self.api_key, "Content-Type": "application/json"},
                        json={
                            "temperature": self.temperature,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    text = resp.json()["choices"][0]["message"]["content"].strip()
                    return text, f"azure_openai ({self.model})"

            if self.provider == "anthropic" and self.api_key:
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
                            "max_tokens": 800,
                            "system": system_prompt,
                            "messages": [{"role": "user", "content": user_prompt}],
                        },
                    )
                    resp.raise_for_status()
                    text = resp.json()["content"][0]["text"].strip()
                    return text, f"anthropic ({self.model})"

            if self.provider == "ollama" and self.endpoint_url:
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
        except Exception:
            pass

        return fallback_text, "local_heuristic (fallback)"
