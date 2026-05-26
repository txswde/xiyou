from openai import OpenAI

from backend.app.core.config import settings


class DeepSeekClient:
    def __init__(self) -> None:
        if not settings.deepseek_api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is not configured")
        self.client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.2) -> str:
        response = self.client.chat.completions.create(
            model=settings.deepseek_model,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content or ""
