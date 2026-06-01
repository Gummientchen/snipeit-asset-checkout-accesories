# Snipe-IT Accessory Checkout Utility

A Python terminal application with a beautiful Text User Interface (TUI) that allows quick, continuous checkouts of accessory assets to a main asset. It is fully compatible with hardware barcode scanners (like Honeywell keyboard-emulating scanners) and focuses the user input dynamically to ensure rapid operations.

## Architecture & Sub-Modules

The application is structured into the following sub-modules:
1. **`config.py`**: Loads variables from `.env` and validates credentials and domain formats.
2. **`api.py`**: Interacts with the Snipe-IT REST API (GET hardware details, search by serial, checkout, and checkin/undo) and implements clean custom exception handling.
3. **`tui.py`**: Handles screen formatting, drawing panels (Main Asset context, Accessory tally table, shortcut helper, status notifications), and console layout.
4. **`app.py`**: Orchestrates the state machine and loops for scans and commands.

---

## Getting Started

### Prerequisites

- **Python 3.10+**
- **[uv](https://github.com/astral-sh/uv)** (a fast Python package installer and resolver)

### Installation

1. Clone or navigate to the repository directory.
2. Create the virtual environment and install the dependencies:
   ```bash
   uv sync
   ```
   *Alternatively, if running via `uv` scripts:*
   ```bash
   uv pip install -e .
   ```

### Configuration

1. Copy `.env.example` to a new file named `.env`:
   ```bash
   copy .env.example .env
   ```
2. Open `.env` and enter your Snipe-IT domain and API credentials:
   - `SNIPEIT_URL`: The URL to your Snipe-IT server (e.g. `https://assets.yourcompany.com`).
   - `SNIPEIT_API_KEY`: Your Snipe-IT personal API access key.

---

## How to Use

Run the application:
```bash
uv run python app.py
```

Alternatively, on Windows, you can simply run the batch launcher:
```cmd
run_checkout.bat
```
This script will automatically check for and install `uv` (if missing), verify or initialize your `.env` configuration file, sync virtual environment dependencies, and launch the application.

### The Scanning Workflow

1. **Scan Main Asset**: The TUI will show a yellow layout asking for a **Main Asset**. 
   - Scan a barcode or type either the physical **Serial Number** OR copy/paste a **Snipe-IT hardware URL** (e.g., `https://snipeit.example.com/hardware/102`).
   - The app resolves the asset. If successful, it loads the asset into the active **Context Panel** and transitions to green.
2. **Scan Accessories**: With the main asset active, scan your accessory assets.
   - Scan their Serial Numbers or URLs one by one.
   - As each accessory is successfully checked out, it is appended to the **Checked Out Accessories** tally table on the right side of the screen.
3. **Finish / Next Job**: When done checking out accessories to the current main asset, press **Enter** (or type `c`) at the input prompt. This clears the main asset context and returns to step 1.

### Special Input Commands

Type these short commands at the accessory scan prompt:
- **`d` (Delete/Undo)**: Checks the last successfully checked-out accessory in this session back in (via `POST /api/v1/hardware/{id}/checkin`) and removes it from the list.
- **`r` (Retry)**: Retries the checkout process for the last scanned accessory. Use this if a lookup failed due to temporary network issues.
- **`c` (Continue)**: Clears the current Main Asset context and returns to the Main Asset prompt (same as pressing Enter on an empty line).

---

## Error Handling & Resilience

If an error occurs (such as a network timeout, asset not found, or checkout rejection due to the asset status not being "Deployable"):
1. The error message will show up in a clear **red status panel** with tips on how to proceed.
2. The active **Main Asset context is preserved** and remains loaded.
3. The prompt stays focused at the bottom. You can immediately scan the next accessory or fix the issue and type `r` to retry checking out the failed asset.
