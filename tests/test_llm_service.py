"""Tests for LLMService. """

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from notetool.services.llm_service import LLMService, PROMPTS


class TestLLMService:
    """Tests for LLMService class."""

    def test_init(self):
        """Test LLMService initialization."""
        service = LLMService()
        assert service.base_url == "http://localhost:1234"
        assert service._client is None
        assert service._context == []

    def test_add_context(self):
        """Test adding context."""
        service = LLMService()
        service.add_context("Technical meeting about AI")
        service.add_context("Speaker: Jean Dupont")

        assert len(service._context) == 2
        assert "Technical meeting about AI" in service._context

    def test_clear_context(self):
        """Test clearing context."""
        service = LLMService()
        service.add_context("Some context")
        service.clear_context()

        assert service._context == []

    def test_build_instruction_prefix_without_context(self):
        """Test instruction prefix without context."""
        service = LLMService()
        prefix = service._build_instruction_prefix()

        assert "assistant de prise de notes" in prefix
        assert "Contexte fourni" not in prefix

    def test_build_instruction_prefix_with_context(self):
        """Test instruction prefix with context."""
        service = LLMService()
        service.add_context("Meeting about project X")

        prefix = service._build_instruction_prefix()

        assert "Contexte fourni" in prefix
        assert "Meeting about project X" in prefix

    def test_build_messages_no_system_role(self):
        """Test that messages only use 'user' role, not 'system'."""
        service = LLMService()
        messages = service._build_messages("Hello")

        assert len(messages) == 1
        assert messages[0]["role"] == "user"
        # No system role should be present
        for msg in messages:
            assert msg["role"] != "system"

    def test_build_messages_contains_instruction_and_prompt(self):
        """Test that user message contains both instruction and prompt."""
        service = LLMService()
        messages = service._build_messages("Corrige ce texte")

        content = messages[0]["content"]
        assert "assistant de prise de notes" in content
        assert "Corrige ce texte" in content

    def test_get_help(self):
        """Test help text retrieval."""
        service = LLMService()
        help_text = service.get_help()

        assert "/review" in help_text
        assert "/correct" in help_text
        assert "/context" in help_text
        assert "/style" in help_text
        assert "/undo" in help_text

    def test_prompts_format(self):
        """Test that prompts can be formatted correctly."""
        review = PROMPTS["review"].format(text="Test text")
        assert "Test text" in review

        correct = PROMPTS["correct_word"].format(word="tset", context="ceci est un tset")
        assert "tset" in correct

        style = PROMPTS["style"].format(text="Simple text")
        assert "Simple text" in style

    @pytest.mark.asyncio
    async def test_check_connection_success(self):
        """Test successful connection check."""
        service = LLMService()

        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch.object(service, '_get_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client

            result = await service.check_connection()
            assert result is True

    @pytest.mark.asyncio
    async def test_check_connection_failure(self):
        """Test failed connection check."""
        service = LLMService()

        with patch.object(service, '_get_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(side_effect=Exception("Connection refused"))
            mock_get_client.return_value = mock_client

            result = await service.check_connection()
            assert result is False

    @pytest.mark.asyncio
    async def test_resolve_model_auto_detect(self):
        """Test auto-detection of model from LM Studio."""
        service = LLMService()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "data": [
                {"id": "mistralai/mistral-7b-instruct-v0.3", "object": "model"},
                {"id": "text-embedding-nomic-embed-text-v1.5", "object": "model"},
            ]
        }

        with patch.object(service, '_get_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client

            model = await service._resolve_model()

            # Should pick the non-embedding model
            assert model == "mistralai/mistral-7b-instruct-v0.3"

    @pytest.mark.asyncio
    async def test_complete(self):
        """Test completion request."""
        service = LLMService()
        service._resolved_model = "test-model"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Corrected text"}}]
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(service, '_get_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client

            result = await service.complete("Test prompt")

            assert result == "Corrected text"
            mock_client.post.assert_called_once()

            # Verify no system role in the request
            call_args = mock_client.post.call_args
            messages = call_args[1]["json"]["messages"]
            for msg in messages:
                assert msg["role"] != "system"

    @pytest.mark.asyncio
    async def test_review_text(self):
        """Test review_text method."""
        service = LLMService()

        with patch.object(service, 'complete', new_callable=AsyncMock) as mock_complete:
            mock_complete.return_value = "Texte corrigé"

            result = await service.review_text("Texte à corriger")

            assert result == "Texte corrigé"
            call_args = mock_complete.call_args[0][0]
            assert "Texte à corriger" in call_args

    @pytest.mark.asyncio
    async def test_correct_word(self):
        """Test correct_word method."""
        service = LLMService()

        with patch.object(service, 'complete', new_callable=AsyncMock) as mock_complete:
            mock_complete.return_value = "test"

            result = await service.correct_word("tset", "ceci est un tset")

            assert result == "test"

    @pytest.mark.asyncio
    async def test_improve_style(self):
        """Test improve_style method."""
        service = LLMService()

        with patch.object(service, 'complete', new_callable=AsyncMock) as mock_complete:
            mock_complete.return_value = "Texte amélioré avec style"

            result = await service.improve_style("Texte simple")

            assert result == "Texte amélioré avec style"

    @pytest.mark.asyncio
    async def test_close(self):
        """Test closing the client."""
        service = LLMService()

        mock_client = AsyncMock()
        mock_client.aclose = AsyncMock()
        service._client = mock_client

        await service.close()

        mock_client.aclose.assert_called_once()
        assert service._client is None
