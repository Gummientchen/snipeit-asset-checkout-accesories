# test_app.py
import unittest
from unittest.mock import patch, MagicMock
import requests

# We must mock config before importing api to avoid configuration failure on import
with patch('config.SNIPEIT_URL', 'https://mock-snipeit.com'), \
     patch('config.SNIPEIT_API_KEY', 'mock-api-key'):
    import api

class TestSnipeITApi(unittest.TestCase):

    def test_parse_asset_id_from_url(self):
        """Test URL parsing for extracting Asset ID."""
        # Standard https URL
        url_1 = "https://demo.snipeitapp.com/hardware/12345"
        self.assertEqual(api.parse_asset_id_from_url(url_1), "12345")
        
        # Subpath view URL
        url_2 = "https://demo.snipeitapp.com/hardware/98765/view"
        self.assertEqual(api.parse_asset_id_from_url(url_2), "98765")
        
        # HTTP and port URL
        url_3 = "http://localhost:8000/hardware/44"
        self.assertEqual(api.parse_asset_id_from_url(url_3), "44")
        
        # Invalid / Serial strings
        self.assertIsNone(api.parse_asset_id_from_url("hardware/abc"))
        self.assertIsNone(api.parse_asset_id_from_url("ABC12345678"))
        self.assertIsNone(api.parse_asset_id_from_url("https://demo.snipeitapp.com/accessories/123"))

    @patch('requests.get')
    def test_handle_request_exception_401(self, mock_get):
        """Test authentication error mapping (401)."""
        # Setup mock response
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.json.return_value = {"status": "error", "messages": "Unauthorized"}
        
        # Raise HTTPError
        mock_get.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with self.assertRaises(api.SnipeITAuthError) as context:
            api.get_asset_by_id("100")
            
        self.assertIn("401 Unauthorized", str(context.exception))

    @patch('requests.get')
    def test_handle_request_exception_404(self, mock_get):
        """Test resource not found mapping (404)."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with self.assertRaises(api.AssetNotFoundError) as context:
            api.get_asset_by_id("100")
            
        self.assertIn("Resource Not Found", str(context.exception))

    @patch('requests.get')
    def test_handle_request_exception_422(self, mock_get):
        """Test validation error mapping (422)."""
        mock_response = MagicMock()
        mock_response.status_code = 422
        mock_response.json.return_value = {"messages": {"assigned_asset": ["The assigned asset must be a number."]}}
        mock_get.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with self.assertRaises(api.SnipeITValidationError) as context:
            api.get_asset_by_id("100")
            
        self.assertIn("Validation Error", str(context.exception))

    @patch('requests.get')
    def test_handle_request_connection_error(self, mock_get):
        """Test network connection failure mapping."""
        mock_get.side_effect = requests.exceptions.ConnectionError("Connection timed out")
        
        with self.assertRaises(api.SnipeITNetworkError) as context:
            api.get_asset_by_id("100")
            
        self.assertIn("Network Connection Failed", str(context.exception))

    @patch('requests.get')
    def test_get_asset_by_serial_success(self, mock_get):
        """Test successful lookup by serial number."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "total": 1,
            "rows": [
                {"id": 42, "name": "Logitech MX Master 3", "asset_tag": "ACC-042", "serial": "123456"}
            ]
        }
        mock_get.return_value = mock_response
        
        asset = api.get_asset_by_serial("123456")
        self.assertEqual(asset["id"], 42)
        self.assertEqual(asset["name"], "Logitech MX Master 3")
        self.assertEqual(asset["asset_tag"], "ACC-042")

    @patch('requests.get')
    def test_get_asset_by_serial_not_found(self, mock_get):
        """Test lookup by serial when 0 results are returned."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"total": 0, "rows": []}
        mock_get.return_value = mock_response
        
        with self.assertRaises(api.AssetNotFoundError):
            api.get_asset_by_serial("UNKNOWN_SERIAL")

    @patch('requests.post')
    def test_checkout_accessory_success(self, mock_post):
        """Test successful checkout of an accessory."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "success", "messages": "Asset checked out successfully."}
        mock_post.return_value = mock_response
        
        # Should not raise any error
        result = api.checkout_accessory(99, 42)
        self.assertEqual(result["status"], "success")

    @patch('requests.post')
    def test_checkout_accessory_failed(self, mock_post):
        """Test checkout rejection response from server."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "error", "messages": "Asset is already checked out."}
        mock_post.return_value = mock_response
        
        with self.assertRaises(api.SnipeITValidationError) as context:
            api.checkout_accessory(99, 42)
            
        self.assertIn("Checkout Rejected", str(context.exception))

if __name__ == '__main__':
    unittest.main()
