from unittest.mock import Mock, patch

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
