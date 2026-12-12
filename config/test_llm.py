from unittest.mock import Mock, patch

from config.llm_service import call_llm


class TestLLM:
    @patch("config.llm_service.requests.post")
    def test_openai_compat_success(self, mock_post, settings):
        settings.LLM_PROVIDER = "openai_compat"
        settings.LLM_API_KEY = "test-key"
        settings.LLM_BASE_URL = "https://example.com/v1"
        settings.CACHE_ENABLED = False

        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Test response"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        result = call_llm("Test prompt")
        assert result.success is True
        assert result.text == "Test response"

    @patch("config.llm_service.requests.post")
    def test_timeout(self, mock_post, settings):
        settings.LLM_PROVIDER = "openai_compat"
        settings.LLM_API_KEY = "test-key"
        settings.CACHE_ENABLED = False

        from requests import Timeout

        mock_post.side_effect = Timeout()

        result = call_llm("Test")
        assert result.success is False
        assert result.error == "Timeout"

    @patch("config.llm_service.requests.post")
    def test_caching(self, mock_post, settings):
        settings.LLM_PROVIDER = "openai_compat"
        settings.LLM_API_KEY = "test-key"
        settings.CACHE_ENABLED = True
        settings.CACHE_TTL_S = 3600

        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Cached"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        call_llm("Test")
        assert mock_post.call_count == 1
        call_llm("Test")  # другий раз — з кешу
        assert mock_post.call_count == 1

    def test_mock_provider(self, settings):
        settings.LLM_PROVIDER = "mock"
        settings.CACHE_ENABLED = False  # ← важливо: без кешу
        result = call_llm("Test")
        assert result.success is True
        assert "[MOCK]" in result.text

    def test_missing_api_key(self, settings):
        settings.LLM_PROVIDER = "openai_compat"
        settings.LLM_API_KEY = ""
        settings.CACHE_ENABLED = False  # ← важливо: без кешу
        result = call_llm("Test")
        assert result.success is False
        assert "LLM_API_KEY" in result.error
