# config.py
import os
import sys
from dotenv import load_dotenv

# Path to the .env file in the workspace root
ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')

# Load the environment variables from the .env file if it exists
if os.path.exists(ENV_PATH):
    load_dotenv(ENV_PATH)
else:
    load_dotenv()

def _critical_error(field_name, message):
    """Prints a styled critical error message and exits."""
    try:
        from rich.console import Console
        from rich.panel import Panel
        console = Console()
        console.print(Panel(
            f"[bold red]CRITICAL CONFIGURATION ERROR:[/bold red] Invalid setting [yellow]{field_name}[/yellow]\n\n{message}",
            title="[bold red]Configuration Failure[/bold red]",
            border_style="red"
        ))
    except ImportError:
        print("*" * 60)
        print(f"CRITICAL CONFIGURATION ERROR: Invalid setting '{field_name}'")
        print(f"  {message}")
        print("*" * 60)
    sys.exit(1)

# Raw values loaded from environment
SNIPEIT_URL = os.getenv("SNIPEIT_URL", "")
SNIPEIT_API_KEY = os.getenv("SNIPEIT_API_KEY", "")

def validate_config():
    """Validates the SNIPEIT_URL and SNIPEIT_API_KEY configuration."""
    global SNIPEIT_URL, SNIPEIT_API_KEY
    
    # Reload from env if empty (helps in testing scenarios)
    if not SNIPEIT_URL:
        SNIPEIT_URL = os.getenv("SNIPEIT_URL", "")
    if not SNIPEIT_API_KEY:
        SNIPEIT_API_KEY = os.getenv("SNIPEIT_API_KEY", "")
        
    # Validate SNIPEIT_URL
    if not SNIPEIT_URL or SNIPEIT_URL.strip() == "" or SNIPEIT_URL.strip() == "YOUR_SNIPEIT_URL":
        _critical_error(
            "SNIPEIT_URL",
            "The Snipe-IT base URL is missing or set to the default placeholder.\n\n"
            "Please create a '.env' file based on '.env.example' and configure 'SNIPEIT_URL' "
            "to point to your Snipe-IT instance (e.g., https://assets.example.com)."
        )

    SNIPEIT_URL = SNIPEIT_URL.strip().rstrip('/')
    if not (SNIPEIT_URL.startswith("http://") or SNIPEIT_URL.startswith("https://")):
        _critical_error(
            "SNIPEIT_URL",
            f"The URL '{SNIPEIT_URL}' is invalid.\n\n"
            "It must begin with 'http://' or 'https://'."
        )

    # Validate SNIPEIT_API_KEY
    if not SNIPEIT_API_KEY or SNIPEIT_API_KEY.strip() == "" or SNIPEIT_API_KEY.strip() == "YOUR_SNIPEIT_API_KEY":
        _critical_error(
            "SNIPEIT_API_KEY",
            "The API Bearer Token is missing or set to the default placeholder.\n\n"
            "Please configure 'SNIPEIT_API_KEY' with a valid API key from Snipe-IT (User Profile > Manage API Tokens)."
        )

    SNIPEIT_API_KEY = SNIPEIT_API_KEY.strip()
