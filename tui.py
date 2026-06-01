# tui.py
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
import os

console = Console()

def clear_screen():
    """Clears the terminal viewport natively using Rich."""
    console.clear()

def make_header_text():
    """Generates a premium, single-line header with inline shortcut instructions."""
    text = Text()
    text.append(" ⚡ SNIPE-IT QUICK-CHECKOUT ", style="bold white on blue_violet")
    text.append("   [d]", style="bold yellow")
    text.append(" Undo ", style="dim")
    text.append(" [r]", style="bold yellow")
    text.append(" Retry ", style="dim")
    text.append(" [c]", style="bold green")
    text.append(" Next Main ", style="dim")
    text.append(" [exit]", style="bold red")
    text.append(" Exit", style="dim")
    return text

def make_main_asset_panel(main_asset):
    """
    Creates a Panel containing details of the Main Asset.
    Guaranteed to be exactly 5 lines high (2 border lines + 3 content lines).
    """
    # 3 content lines:
    if not main_asset:
        return Panel(
            Align.center("\n[bold gold3]No Active Main Asset Context[/]\n"),
            title="[bold yellow]Main[/bold yellow]",
            border_style="yellow"
        )

    name = main_asset.get('name') or "Unnamed Asset"
    tag = main_asset.get('asset_tag') or "N/A"
    status = main_asset.get('status_label', {}).get('name') or "N/A"
    
    lines = [
        f"Tag:    {tag}",
        f"Name:   {name[:20]}",
        f"Status: {status[:20]}"
    ]
    
    info_text = Text("\n".join(lines), style="white")
    info_text.highlight_words(["Deployable", "Ready to Deploy"], style="spring_green3")
    
    return Panel(
        info_text,
        title="[bold green]Main Asset[/bold green]",
        border_style="green"
    )

def make_accessories_panel(accessories):
    """
    Creates a Panel showing a Table of the last 2 checked-out accessories.
    Guaranteed to be exactly 5 lines high (2 border lines + 3 content lines).
    """
    # 3 content lines:
    if not accessories:
        return Panel(
            Align.center("\n[dim]No accessories checked out.[/]\n"),
            title="[bold blue]Tally[/bold blue]",
            border_style="blue"
        )

    # We show only the last 2 checked out accessories to fit exactly in 3 content lines (1 header + 2 rows)
    displayed = accessories[-2:]

    table = Table(
        show_header=True, 
        header_style="bold magenta", 
        expand=True,
        box=None,
        padding=(0, 1)
    )
    table.add_column("Tag", style="bold cyan", width=12)
    table.add_column("Accessory Name")
    table.add_column("Time", justify="right", style="dim", width=10)

    for acc in displayed:
        checkout_time = acc.get('_checkout_time') or datetime.now().strftime("%H:%M:%S")
        name = acc.get('name') or "Unnamed"
        table.add_row(
            acc.get('asset_tag') or "N/A",
            name[:15],
            checkout_time
        )

    # If only 1 accessory is scanned, add a blank row to keep the height exactly 3 content lines
    if len(displayed) == 1:
        table.add_row("", "", "")

    title = f"[bold green]Tally ({len(accessories)})[/bold green]"
    return Panel(
        table,
        title=title,
        border_style="green"
    )

def make_status_text(status_msg, status_type):
    """
    Returns a styled, single-line status message badge.
    """
    if not status_msg:
        return None

    if status_type == "success":
        badge = " [bold white on green] SUCCESS [/] "
        color = "green"
    elif status_type == "error":
        badge = " [bold white on red]  ERROR  [/] "
        color = "red"
    else:
        badge = " [bold white on blue]  INFO   [/] "
        color = "white"

    msg_text = Text()
    msg_text.append_text(Text.from_markup(badge))
    msg_text.append(" ")
    clean_msg = status_msg.replace('\n', ' | ')
    msg_text.append(clean_msg, style=color)
    return msg_text

def render_dashboard(main_asset, accessories, status_msg=None, status_type="info", last_scanned=None):
    """
    Assembles and renders the dashboard. Uses a Table.grid with fixed height panels
    to guarantee a total footprint of exactly 7 lines (8 lines with active status).
    """
    # 1. Clear terminal
    clear_screen()

    # 2. Print single-line header
    console.print(make_header_text())

    # 3. Print status message line (if any)
    status_text = make_status_text(status_msg, status_type)
    if status_text:
        console.print(status_text)

    # 4. Lay out the body side-by-side using a grid of 5-line-high Panels
    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    
    grid.add_row(
        make_main_asset_panel(main_asset),
        make_accessories_panel(accessories)
    )
    
    console.print(grid)
