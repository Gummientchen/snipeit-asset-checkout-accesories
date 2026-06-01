# app.py
import sys
from datetime import datetime
import config  # Triggers config loading and validation
import api
import tui

def process_checkout(identifier, main_asset_id):
    """
    Looks up an accessory by serial/URL and checks it out to the main asset.
    Returns:
        dict: The checked-out accessory details.
    Raises:
        api.SnipeITError: Custom errors mapping to API/network problems.
    """
    # 1. Resolve ID from URL or Serial
    accessory_id = api.parse_asset_id_from_url(identifier)
    
    if accessory_id:
        # It's a Snipe-IT URL
        accessory = api.get_asset_by_id(accessory_id)
    else:
        # Treat as Serial number
        accessory = api.get_asset_by_serial(identifier)
    
    # 2. Checkout resolved accessory to Main Asset
    api.checkout_accessory(accessory['id'], main_asset_id)
    
    # 3. Add timestamp to the dictionary for UI display
    accessory['_checkout_time'] = datetime.now().strftime("%H:%M:%S")
    return accessory

def main():
    # Validate Snipe-IT connection details
    config.validate_config()
    
    # Program state
    active_main_asset = None
    checked_out_accessories = []
    last_scanned_identifier = None
    
    status_message = None
    status_type = "info"

    # Greet user and start main loop
    while True:
        try:
            # 1. Draw UI dashboard with the current state
            tui.render_dashboard(
                main_asset=active_main_asset,
                accessories=checked_out_accessories,
                status_msg=status_message,
                status_type=status_type,
                last_scanned=last_scanned_identifier
            )
            
            # Clear status message for next draw, so actions don't repeat-notify
            status_message = None

            # 2. Get input based on context
            if not active_main_asset:
                # Main Asset scan loop
                prompt_text = "[bold yellow]Scan Main[/] (exit=quit): "
                user_input = tui.console.input(prompt_text).strip()
                
                # Check for exit command
                if user_input.lower() in ('exit', 'quit', 'q'):
                    tui.clear_screen()
                    tui.console.print("[bold green]Application closed. Goodbye![/bold green]")
                    sys.exit(0)
                
                if not user_input:
                    continue
                
                try:
                    # Resolve Main Asset ID
                    main_id = api.parse_asset_id_from_url(user_input)
                    if main_id:
                        main_asset = api.get_asset_by_id(main_id)
                    else:
                        main_asset = api.get_asset_by_serial(user_input)
                    
                    # Successfully loaded Main Asset context
                    active_main_asset = main_asset
                    checked_out_accessories = []
                    last_scanned_identifier = None
                    status_message = f"SUCCESS: Loaded Main Asset context: '{main_asset.get('name')}' (Tag: {main_asset.get('asset_tag')})"
                    status_type = "success"
                    
                except api.AssetNotFoundError as e:
                    status_message = f"Main Asset Not Found:\n{e.message}\n\n[bold white]How to proceed:[/bold white] Double-check the barcode/serial and scan again."
                    status_type = "error"
                except api.SnipeITAuthError as e:
                    status_message = f"Authentication/Permission Denied:\n{e.message}\n\n[bold white]How to proceed:[/bold white] Verify your SNIPEIT_API_KEY in '.env'."
                    status_type = "error"
                except api.SnipeITError as e:
                    status_message = f"API Error: {e.message}\n{e.details}\n\n[bold white]How to proceed:[/bold white] Check Snipe-IT server status and retry."
                    status_type = "error"
                except Exception as e:
                    status_message = f"An unexpected error occurred: {str(e)}"
                    status_type = "error"

            else:
                # Accessory Scan / Action Loop
                prompt_text = "[bold cyan]Scan Acc[/] (c=next, d=undo, r=retry): "
                user_input = tui.console.input(prompt_text).strip()
                
                # Command: Continue / Next Main Asset (c or empty input)
                if not user_input or user_input.lower() == 'c':
                    active_main_asset = None
                    checked_out_accessories = []
                    last_scanned_identifier = None
                    status_message = "Main Asset context cleared. Ready to scan next Main Asset."
                    status_type = "info"
                    continue
                
                # Command: Exit
                if user_input.lower() in ('exit', 'quit'):
                    tui.clear_screen()
                    tui.console.print("[bold green]Application closed. Goodbye![/bold green]")
                    sys.exit(0)
                
                # Command: Undo/Delete last checked out accessory
                elif user_input.lower() == 'd':
                    if not checked_out_accessories:
                        status_message = "Undo Failed: No checked out accessories in this session tally."
                        status_type = "error"
                    else:
                        last_acc = checked_out_accessories[-1]
                        try:
                            # Try checking it back in
                            api.checkin_accessory(last_acc['id'])
                            # Remove from table
                            checked_out_accessories.pop()
                            status_message = f"SUCCESS: Checked in / removed accessory '{last_acc.get('name')}' (Tag: {last_acc.get('asset_tag')})."
                            status_type = "success"
                        except api.SnipeITError as e:
                            status_message = f"Undo Failed:\n{e.message}\n{e.details}\n\n[bold white]How to proceed:[/bold white] The accessory could not be checked back in. Check its status in Snipe-IT."
                            status_type = "error"
                    continue
                
                # Command: Retry last lookup/checkout
                elif user_input.lower() == 'r':
                    if not last_scanned_identifier:
                        status_message = "Retry Failed: No accessory scanned in this session yet."
                        status_type = "error"
                        continue
                    else:
                        # Set user_input to the last scanned identifier to retry
                        user_input = last_scanned_identifier
                        status_message = f"Retrying checkout for: {user_input}..."
                        status_type = "info"
                
                # Treat as normal accessory scan (serial or URL)
                last_scanned_identifier = user_input
                
                try:
                    # Perform checkout
                    accessory = process_checkout(user_input, active_main_asset['id'])
                    
                    # Successfully checked out
                    checked_out_accessories.append(accessory)
                    status_message = f"SUCCESS: Checked out accessory '{accessory.get('name')}' (Tag: {accessory.get('asset_tag')}) to Main Asset '{active_main_asset.get('name')}'."
                    status_type = "success"
                    
                except api.AssetNotFoundError as e:
                    status_message = f"Accessory Asset Not Found:\n{e.message}\n\n[bold white]How to proceed:[/bold white] Verify the scanned barcode or try entering it manually."
                    status_type = "error"
                except api.SnipeITValidationError as e:
                    status_message = f"Checkout Rejected by Snipe-IT:\n{e.message}\n\n[bold white]How to proceed:[/bold white] Check if the asset is already checked out, or if its status category is set to 'Deployable'."
                    status_type = "error"
                except api.SnipeITError as e:
                    status_message = f"API Checkout Error:\n{e.message}\n{e.details}\n\n[bold white]How to proceed:[/bold white] Check API logs or retry using the 'r' command."
                    status_type = "error"
                except Exception as e:
                    status_message = f"An unexpected error occurred: {str(e)}"
                    status_type = "error"

        except KeyboardInterrupt:
            tui.clear_screen()
            tui.console.print("\n[bold yellow]Keyboard Interrupt. Exiting checkout utility...[/bold yellow]")
            sys.exit(0)
        except Exception as e:
            # Catch top-level loop crashes to keep the program alive
            status_message = f"CRITICAL LOOP ERROR: {str(e)}"
            status_type = "error"

if __name__ == "__main__":
    main()
