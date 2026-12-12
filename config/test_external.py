from unittest.mock import Mock, patch

from config.ai_service import generate_lesson_description
from config.geocoding import Coordinates, geocode_address


class TestNominatim:
    @patch("config.geocoding.requests.get")
    def test_successful_geocoding(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [{"lat": "50.4501", "lon": "30.5234"}]
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        result = geocode_address("Київ")
        assert result == Coordinates(latitude=50.4501, longitude=30.5234)

    @patch("config.geocoding.requests.get")
    def test_no_results(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = []
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        assert geocode_address("Невідома адреса") is None

    @patch("config.geocoding.requests.get")
    def test_timeout(self, mock_get):
        from requests import Timeout

        mock_get.side_effect = Timeout()
        assert geocode_address("Київ") is None

    @patch("config.geocoding.requests.get")
    def test_caching(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [{"lat": "50.4501", "lon": "30.5234"}]
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        geocode_address("Київ")
        assert mock_get.call_count == 1
        geocode_address("київ")  # інший регістр → з кешу
        assert mock_get.call_count == 1


class TestGemini:
    @patch("config.ai_service.requests.post")
    def test_successful_generation(self, mock_post, settings):
        settings.GEMINI_API_KEY = "test-key"
        mock_response = Mock()
        mock_response.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Test description"}]}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        result = generate_lesson_description("Intro", "Python")
        assert result == "Test description"

    @patch("config.ai_service.requests.post")
    def test_timeout(self, mock_post, settings):
        settings.GEMINI_API_KEY = "test-key"
        from requests import Timeout

        mock_post.side_effect = Timeout()
        assert generate_lesson_description("Intro", "Python") is None

    @patch("config.ai_service.requests.post")
    def test_caching(self, mock_post, settings):
        settings.GEMINI_API_KEY = "test-key"
        mock_response = Mock()
        mock_response.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Cached"}]}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        generate_lesson_description("Intro", "Python")
        assert mock_post.call_count == 1
        generate_lesson_description("Intro", "Python")
        assert mock_post.call_count == 1
