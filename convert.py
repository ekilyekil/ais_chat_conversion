# /// script
# dependencies = [
#   "aistudio-takeout",
#   "rich",
# ]
# ///

import subprocess
import sys
from pathlib import Path

# Try to import Rich for the UI; if it's not found, we use basic prints
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.status import Status
    console = Console()
except ImportError:
    # Fallback if Rich is still being stubborn
    class SimpleConsole:
        print = print
    console = SimpleConsole()

    # Define dummies to prevent NameError
    class Panel:
        @staticmethod
        def fit(text, **kwargs): return f"--- {text} ---"

    class Status:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): pass
        def __exit__(self, *args): pass

# 1. Define the base directory
BASE_DIR = Path(__file__).parent

# 2. Define subdirectories
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "outputs"

# 3. Ensure environment is ready
INPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def run_conversion():
    # Header
    title = "[bold blue]AI Studio Takeout Engine[/bold blue]"
    if hasattr(console, 'print'):
        console.print(Panel.fit(title, subtitle="Scalable Markdown Converter"))
    
    # Check if there are actually files to process
    json_files = list(INPUT_DIR.glob("*.json"))
    if not json_files:
        console.print(f"[yellow]Empty Queue:[/yellow] Place your 99 JSON files in {INPUT_DIR}")
        return

    console.print(f"🚀 [green]Detected {len(json_files)} files.[/green] Initialising bulk conversion...")

    # The 'Ingenious' part: We call the CLI tool directly.
    # aistudio-takeout is designed to process an entire directory at once.
    try:
        with Status("Processing high-speed conversion...", spinner="dots"):
            # Execute the CLI command: aistudio-takeout [input_dir] [output_dir]
            result = subprocess.run(
                ["aistudio-takeout", str(INPUT_DIR), str(OUTPUT_DIR)],
                capture_output=True,
                text=True,
                check=True
            )
        
        console.print("\n[bold green]Success![/bold green] All files processed.")
        console.print(f"📂 Files saved to: [cyan]{OUTPUT_DIR.absolute()}[/cyan]")

    except subprocess.CalledProcessError as e:
        console.print(f"[red]Error during conversion:[/red]\n{e.stderr}")
    except FileNotFoundError:
        console.print("[red]Critical Error:[/red] 'aistudio-takeout' command not found in your Path.")
        console.print("Try running: [bold]uv self update[/bold] or [bold]uv sync[/bold]")

if __name__ == "__main__":
    run_conversion()