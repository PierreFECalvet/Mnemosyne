""" LLM service for text correction and assistance via LM Studio."""

import json
import logging
from typing import AsyncGenerator, Optional

import httpx

from ..config import settings

logger = logging.getLogger(__name__)


# Prompt templates in French
PROMPTS = {
    "review": """Tu es un assistant de correction de texte. Corrige les erreurs d'orthographe et de grammaire dans le texte suivant tout en préservant le sens original. Réponds uniquement avec le texte corrigé, sans explications.

Texte à corriger:
{text}""",
    "correct_word": """Le mot "{word}" a été transcrit dans le contexte suivant:
"{context}"

Est-ce la bonne orthographe? Si non, propose la correction appropriée. Réponds uniquement avec le mot corrigé ou confirme que l'orthographe est correcte.""",
    "context": """L'utilisateur a fourni le contexte suivant pour améliorer la transcription:
{context}

Garde ce contexte en mémoire pour les prochaines corrections.""",
    "style": """Améliore le style du texte suivant tout en gardant le même niveau de formalité et le sens original. Réponds uniquement avec le texte amélioré.

Texte:
{text}""",
    "help": """Commandes disponibles:
/review - Révision complète du texte (orthographe, grammaire)
/correct [mot] - Corriger un mot spécifique
/context [info] - Ajouter du contexte pour améliorer la transcription
/style - Améliorer le style du texte
/undo - Annuler la dernière modification
/help - Afficher cette aide""",
}

SYSTEM_INSTRUCTION = "Tu es un assistant de prise de notes qui aide à corriger et améliorer des textes transcrits à partir de la parole."


class LLMService:
    """Service for LLM interactions via LM Studio."""

    def __init__(self):
        self.base_url = settings.lm_studio_url
        self._configured_model = settings.lm_studio_model
        self._resolved_model: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None
        self._context: list[str] = []

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=120.0,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _resolve_model(self) -> str:
        """Resolve the model ID to use.

        If configured model is 'default', auto-detect the first
        non-embedding model available in LM Studio.
        """
        if self._resolved_model:
            return self._resolved_model

        if self._configured_model != "default":
            self._resolved_model = self._configured_model
            return self._resolved_model

        # Auto-detect: query LM Studio for available models
        try:
            client = await self._get_client()
            response = await client.get("/v1/models")
            response.raise_for_status()
            data = response.json()

            models = data.get("data", [])
            # Pick the first model that is not an embedding model
            for model in models:
                model_id = model.get("id", "")
                if "embed" not in model_id.lower():
                    self._resolved_model = model_id
                    logger.info(f"Auto-detected LLM model: {self._resolved_model}")
                    return self._resolved_model

            # Fallback: use the first model available
            if models:
                self._resolved_model = models[0]["id"]
                logger.info(f"Using first available model: {self._resolved_model}")
                return self._resolved_model

        except Exception as e:
            logger.error(f"Failed to auto-detect model: {e}")

        # Last resort fallback
        self._resolved_model = self._configured_model
        return self._resolved_model

    async def check_connection(self) -> bool:
        """Check if LM Studio is available."""
        try:
            client = await self._get_client()
            response = await client.get("/v1/models")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"LM Studio connection check failed: {e}")
            return False

    def add_context(self, context: str) -> None:
        """Add context for better understanding."""
        self._context.append(context)
        logger.info(f"Added context: {context}")

    def clear_context(self) -> None:
        """Clear all stored context."""
        self._context = []

    def _build_instruction_prefix(self) -> str:
        """Build instruction prefix to prepend to user messages.

        Many models (e.g. Mistral Instruct) only support user/assistant
        roles. Instead of sending a separate system message, we prepend
        the instructions to the user message.
        """
        parts = [SYSTEM_INSTRUCTION]

        if self._context:
            context_str = "\n".join(f"- {c}" for c in self._context)
            parts.append(f"Contexte fourni par l'utilisateur:\n{context_str}")

        return "\n\n".join(parts)

    def _build_messages(self, prompt: str) -> list[dict]:
        """Build messages array with instructions merged into user message."""
        instruction = self._build_instruction_prefix()
        user_content = f"{instruction}\n\n---\n\n{prompt}"

        return [{"role": "user", "content": user_content}]

    async def complete(
        self,
        prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """
        Get a completion from LM Studio.

        Args:
            prompt: The prompt to send
            temperature: Sampling temperature

        Returns:
            The completion text
        """
        client = await self._get_client()
        model = await self._resolve_model()
        messages = self._build_messages(prompt)

        try:
            response = await client.post(
                "/v1/chat/completions",
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

        except httpx.HTTPStatusError as e:
            logger.error(f"LM Studio HTTP error: {e}")
            raise RuntimeError(f"LM Studio request failed: {e}") from e
        except Exception as e:
            logger.error(f"LM Studio error: {e}")
            raise RuntimeError(f"LM Studio error: {e}") from e

    async def stream_complete(
        self,
        prompt: str,
        temperature: float = 0.3,
    ) -> AsyncGenerator[str, None]:
        """
        Stream a completion from LM Studio.

        Args:
            prompt: The prompt to send
            temperature: Sampling temperature

        Yields:
            Chunks of the completion text
        """
        client = await self._get_client()
        model = await self._resolve_model()
        messages = self._build_messages(prompt)

        try:
            async with client.stream(
                "POST",
                "/v1/chat/completions",
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break

                        try:
                            data = json.loads(data_str)
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

        except httpx.HTTPStatusError as e:
            logger.error(f"LM Studio HTTP error: {e}")
            raise RuntimeError(f"LM Studio request failed: {e}") from e
        except Exception as e:
            logger.error(f"LM Studio error: {e}")
            raise RuntimeError(f"LM Studio error: {e}") from e

    async def review_text(self, text: str) -> str:
        """Review and correct text."""
        prompt = PROMPTS["review"].format(text=text)
        return await self.complete(prompt)

    async def correct_word(self, word: str, context: str) -> str:
        """Correct a specific word in context."""
        prompt = PROMPTS["correct_word"].format(word=word, context=context)
        return await self.complete(prompt)

    async def improve_style(self, text: str) -> str:
        """Improve the style of text."""
        prompt = PROMPTS["style"].format(text=text)
        return await self.complete(prompt)

    def get_help(self) -> str:
        """Get help text for available commands."""
        return PROMPTS["help"]


# Singleton instance
llm_service = LLMService()
