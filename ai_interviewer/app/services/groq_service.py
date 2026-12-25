import json
import asyncio
from typing import TypeVar

from groq import AsyncGroq
from pydantic import BaseModel

from app.core.config import get_settings


T = TypeVar("T", bound=BaseModel)


class GroqService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.groq_model
        self.client = AsyncGroq(api_key=settings.groq_api_key) if settings.groq_api_key else None

    async def _chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        if self.client is None:
            raise RuntimeError("Groq API key is not configured")
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            timeout=25,
        )
        return response.choices[0].message.content or ""

    async def structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        temperature: float = 0.2,
    ) -> T:
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                text = await self._chat(system_prompt, user_prompt, temperature)
                start = text.find("{")
                end = text.rfind("}")
                if start < 0 or end < start:
                    raise ValueError("Groq did not return JSON")
                return schema.model_validate(json.loads(text[start : end + 1]))
            except Exception as exc:
                last_error = exc
                if attempt == 0:
                    await asyncio.sleep(0.2)
                    user_prompt = (
                        "Return only valid JSON matching the requested schema. "
                        "Correct your previous response.\n\n"
                        + user_prompt
                    )
        raise RuntimeError("Groq returned invalid structured data") from last_error

    async def text(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        return await self._chat(system_prompt, user_prompt, temperature)
