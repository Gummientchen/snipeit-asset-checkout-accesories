# api.py
import re
import requests
import json
import config

# --- Custom Exceptions for Granular Error Handling ---

class SnipeITError(Exception):
    """Base exception for Snipe-IT API errors."""
    def __init__(self, message, details=""):
        super().__init__(message)
        self.message = message
        self.details = details

class SnipeITAuthError(SnipeITError):
    """Raised when authentication (401) or permissions (403) fail."""
    pass

class AssetNotFoundError(SnipeITError):
    """Raised when an asset is not found (404 or search returns 0 results)."""
    pass

class SnipeITValidationError(SnipeITError):
    """Raised when a request is invalid or cannot be processed (e.g. 422)."""
    pass

class SnipeITNetworkError(SnipeITError):
    """Raised for network connection failures or timeouts."""
    pass

class SnipeITServerError(SnipeITError):
    """Raised when the Snipe-IT server returns a 5xx status code."""
    pass

# --- Helper Functions ---

def parse_asset_id_from_url(url_or_string):
    """
    Parses a Snipe-IT URL to extract the numeric Asset ID.
    Looks for the pattern '/hardware/<digits>'.
    Returns the string ID if found, otherwise None.
    """
    match = re.search(r'/hardware/(\d+)', url_or_string)
    if match:
        return match.group(1)
    return None

def _get_headers():
    """Generates the required headers for the Snipe-IT API."""
    return {
        "Authorization": f"Bearer {config.SNIPEIT_API_KEY}",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

def _handle_request_exception(e, context="API Request"):
    """Translates requests exceptions into friendly custom exceptions."""
    if isinstance(e, requests.exceptions.ConnectionError):
        raise SnipeITNetworkError(
            "Network Connection Failed",
            f"Could not connect to Snipe-IT server at '{config.SNIPEIT_URL}'.\n"
            "Please check your internet connection and verify that SNIPEIT_URL in .env is correct."
        )
    elif isinstance(e, requests.exceptions.Timeout):
        raise SnipeITNetworkError(
            "Request Timeout",
            "The request to Snipe-IT timed out. The server might be slow or unreachable."
        )
    elif isinstance(e, requests.exceptions.HTTPError):
        response = e.response
        status_code = response.status_code
        
        # Try to parse error message from JSON response
        server_msg = ""
        try:
            res_json = response.json()
            # Snipe-IT errors often contain 'messages' or 'message'
            if 'messages' in res_json:
                server_msg = str(res_json['messages'])
            elif 'message' in res_json:
                server_msg = str(res_json['message'])
        except Exception:
            server_msg = response.text[:300]

        if status_code == 401:
            raise SnipeITAuthError(
                "Authentication Failed (401 Unauthorized)",
                "The SNIPEIT_API_KEY in your .env file is invalid or has expired.\n"
                "Please generate a new API token in Snipe-IT and update your configuration."
            )
        elif status_code == 403:
            raise SnipeITAuthError(
                "Access Forbidden (403 Forbidden)",
                "Your API key does not have permission to perform this action.\n"
                "Please verify your user roles and permissions in Snipe-IT."
            )
        elif status_code == 404:
            raise AssetNotFoundError(
                "Resource Not Found (404)",
                f"The requested API endpoint or resource was not found. Context: {context}"
            )
        elif status_code == 422:
            raise SnipeITValidationError(
                "Validation Error (422 Unprocessable Entity)",
                f"The Snipe-IT server rejected the request parameters:\n{server_msg}"
            )
        elif status_code >= 500:
            raise SnipeITServerError(
                f"Server Error ({status_code})",
                f"The Snipe-IT server encountered an internal error:\n{server_msg}"
            )
        else:
            raise SnipeITError(
                f"HTTP Error ({status_code})",
                f"Request failed with status code {status_code}.\nDetails: {server_msg}"
            )
    else:
        raise SnipeITError("Unexpected API Error", str(e))

# --- API Methods ---

def get_asset_by_id(asset_id):
    """
    Fetches details of a specific asset by its numeric ID.
    
    Returns:
        dict: Asset detail dict.
    Raises:
        AssetNotFoundError: If the asset doesn't exist.
        SnipeITError: On other API/network errors.
    """
    url = f"{config.SNIPEIT_URL}/api/v1/hardware/{asset_id}"
    try:
        response = requests.get(url, headers=_get_headers(), timeout=10)
        response.raise_for_status()
        
        data = response.json()
        if not data or 'id' not in data:
            raise AssetNotFoundError(
                "Asset Not Found",
                f"No asset details returned for ID '{asset_id}'."
            )
        return data
    except SnipeITError:
        raise
    except Exception as e:
        _handle_request_exception(e, f"fetching asset ID '{asset_id}'")

def get_asset_by_serial(serial_number):
    """
    Fetches details of an asset by its Serial Number.
    
    Returns:
        dict: The asset details of the first match.
    Raises:
        AssetNotFoundError: If no asset matches the serial number.
        SnipeITError: On other API/network errors.
    """
    url = f"{config.SNIPEIT_URL}/api/v1/hardware/byserial/{serial_number}"
    try:
        response = requests.get(url, headers=_get_headers(), timeout=10)
        response.raise_for_status()
        
        data = response.json()
        # GET byserial returns a collection-like structure {"total": X, "rows": [...]}
        if isinstance(data, dict) and 'total' in data and 'rows' in data:
            total = data['total']
            if total == 0 or not data['rows']:
                raise AssetNotFoundError(
                    "Asset Not Found",
                    f"No asset found with serial number '{serial_number}'."
                )
            # If multiple rows, we return the first one
            return data['rows'][0]
        else:
            # If by chance it directly returned an asset object
            if isinstance(data, dict) and 'id' in data:
                return data
            raise SnipeITError(
                "Unexpected API Response",
                "The server returned an unexpected JSON structure for the serial query."
            )
    except SnipeITError:
        raise
    except Exception as e:
        _handle_request_exception(e, f"searching serial '{serial_number}'")

def checkout_accessory(accessory_id, main_asset_id):
    """
    Checks out an accessory asset to a main asset.
    
    Args:
        accessory_id (int/str): The ID of the accessory asset to checkout.
        main_asset_id (int/str): The ID of the main asset context.
    Returns:
        dict: Snipe-IT API response dictionary.
    Raises:
        SnipeITError: On API checkout failure.
    """
    url = f"{config.SNIPEIT_URL}/api/v1/hardware/{accessory_id}/checkout"
    payload = {
        "checkout_to_type": "asset",
        "assigned_asset": int(main_asset_id)
    }
    try:
        response = requests.post(url, headers=_get_headers(), json=payload, timeout=10)
        response.raise_for_status()
        
        res_json = response.json()
        # Validate checkout status
        if isinstance(res_json, dict) and res_json.get("status") == "error":
            messages = res_json.get("messages", "Unknown error checking out asset.")
            raise SnipeITValidationError("Checkout Rejected by Snipe-IT", str(messages))
        return res_json
    except SnipeITError:
        raise
    except Exception as e:
        _handle_request_exception(e, f"checking out accessory '{accessory_id}' to main asset '{main_asset_id}'")

def checkin_accessory(accessory_id, note="Checked in via Accessory Checkout TUI Undo"):
    """
    Checks an accessory asset back in (used to undo a checkout).
    
    Args:
        accessory_id (int/str): The ID of the asset to check in.
        note (str): Optional audit note.
    Returns:
        dict: Snipe-IT API response dictionary.
    Raises:
        SnipeITError: On API checkin failure.
    """
    url = f"{config.SNIPEIT_URL}/api/v1/hardware/{accessory_id}/checkin"
    payload = {
        "note": note
    }
    try:
        response = requests.post(url, headers=_get_headers(), json=payload, timeout=10)
        response.raise_for_status()
        
        res_json = response.json()
        if isinstance(res_json, dict) and res_json.get("status") == "error":
            messages = res_json.get("messages", "Unknown error checking in asset.")
            raise SnipeITValidationError("Checkin Rejected by Snipe-IT", str(messages))
        return res_json
    except SnipeITError:
        raise
    except Exception as e:
        _handle_request_exception(e, f"checking in accessory '{accessory_id}'")
