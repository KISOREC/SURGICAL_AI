"""Model-independent LLM inference adapters (Ollama local + deterministic RAG fallback)."""

from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from app.core.config import Settings
from app.medical_knowledge.retriever import RetrievedKnowledge


class InstructorLLMAdapter(ABC):
    """Abstract adapter decoupling medical explanation generation from any single LLM."""

    provider_name: str = "base"

    @abstractmethod
    async def check_available(self) -> bool:
        """Return True if the inference provider is currently reachable."""

    @abstractmethod
    async def generate_educational_text(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_text: str,
    ) -> tuple[str, str]:
        """Return (generated_text, actual_provider_used)."""


class GroundedTemplateAdapter(InstructorLLMAdapter):
    """Zero-dependency offline fallback grounded strictly in RAG chunks and verified metadata."""

    provider_name = "rag_grounded_template"

    async def check_available(self) -> bool:
        return True

    async def generate_educational_text(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_text: str,
    ) -> tuple[str, str]:
        return fallback_text, self.provider_name


class OllamaLLMAdapter(InstructorLLMAdapter):
    """Optional local Ollama adapter with safe fallback to RAG-grounded template."""

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model
        self.timeout = settings.ollama_timeout_seconds
        self.provider_name = f"ollama:{self.model}"

    async def check_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code != 200:
                    return False
                models = [m.get("name", "") for m in res.json().get("models", [])]
                return any(self.model in name for name in models)
        except Exception:
            return False

    async def generate_educational_text(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_text: str,
    ) -> tuple[str, str]:
        if not await self.check_available():
            return fallback_text, GroundedTemplateAdapter.provider_name

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "system": system_prompt,
                        "prompt": user_prompt,
                        "stream": False,
                        "options": {"temperature": 0.2},
                    },
                )
                if res.status_code == 200:
                    text = (res.json().get("response") or "").strip()
                    if text:
                        return text, self.provider_name
        except Exception:
            pass
        return fallback_text, GroundedTemplateAdapter.provider_name


def format_knowledge_context(items: list[RetrievedKnowledge]) -> str:
    """Format retrieved chunks into a concise cited context block for prompts."""
    if not items:
        return "No matching educational knowledge chunks retrieved."
    lines = []
    for idx, item in enumerate(items, start=1):
        c = item.chunk
        lines.append(
            f"[{idx}] {c.title} (Source: {c.source_title}, {c.page_or_section}, "
            f"License: {c.license}): {c.content}"
        )
    return "\n".join(lines)
