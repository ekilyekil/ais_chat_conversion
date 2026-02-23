# /// script
# dependencies = [
#   "aistudio-takeout",
#   "rich",
# ]
# ///

import subprocess
import sys
import os
import shutil
import json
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
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def update(self, *args, **kwargs): pass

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
    # We iterate through files to ensure all are processed.
    # Since the tool requires a directory, we use a temporary staging folder.
    TEMP_DIR = BASE_DIR / "temp_staging"
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    # Prepare environment with UTF-8 encoding to prevent Unicode errors in subprocess
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    # Track files that don't generate new output (likely collisions)
    issues = []

    try:
        with Status("Processing high-speed conversion...", spinner="dots") as status:
            for i, json_file in enumerate(json_files, 1):
                status.update(f"Converting {i}/{len(json_files)}: [bold]{json_file.name}[/bold]")
                
                # Stage the file into the temp directory
                staged_file = TEMP_DIR / json_file.name
                shutil.copy2(json_file, staged_file)

                # Snapshot output directory to detect if a new file is created
                pre_files = set(OUTPUT_DIR.glob("*"))

                try:
                    # Execute the CLI command on the staging directory
                    result = subprocess.run(
                        ["aistudio-takeout", str(TEMP_DIR), str(OUTPUT_DIR)],
                        capture_output=True,
                        text=True,
                        check=True,
                        encoding="utf-8",
                        env=env
                    )
                    
                    # Check if file count increased
                    if len(set(OUTPUT_DIR.glob("*"))) <= len(pre_files):
                        # The tool skipped this file (likely a System Prompt template).
                        # Attempt manual extraction.
                        recovered = False
                        data = {}
                        try:
                            with open(json_file, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                            
                            # Helper to extract text from various structures (recursive)
                            def get_text(obj):
                                if obj is None: return None
                                if isinstance(obj, str): return obj
                                if isinstance(obj, list):
                                    return "\n".join([t for t in (get_text(i) for i in obj) if t])
                                if isinstance(obj, dict):
                                    if 'text' in obj: return obj['text']
                                    if 'parts' in obj: return get_text(obj['parts'])
                                return None

                            # Look for content in priority order based on your file keys
                            content = None
                            if isinstance(data, dict):
                                # 1. System Instructions (common in your logs)
                                if 'systemInstruction' in data:
                                    content = get_text(data['systemInstruction'])
                                
                                # 2. Chunked Prompt (User prompt template - common in your logs)
                                if not content and 'chunkedPrompt' in data:
                                    content = get_text(data['chunkedPrompt'])

                                # 3. Imagen Prompt (Found in file 0082)
                                if not content and 'imagenPrompt' in data:
                                    content = get_text(data['imagenPrompt'])
                                    if not content: # Fallback if structure is unique
                                        content = json.dumps(data['imagenPrompt'], indent=2)
                            
                            if content:
                                # Sanitize if content is not a simple string
                                if not isinstance(content, str):
                                    content = json.dumps(content, indent=2)
                                
                                # Create Markdown file manually
                                out_path = OUTPUT_DIR / f"{json_file.stem}.md"
                                title = data.get('title', json_file.stem) if isinstance(data, dict) else json_file.stem
                                
                                with open(out_path, 'w', encoding='utf-8') as f:
                                    f.write(f"# {title}\n\n**Type:** System Prompt / Template\n\n## Content\n\n{content}")
                                
                                recovered = True
                                if hasattr(console, 'print'):
                                    console.print(f"  [green]✓ Recovered:[/green] Extracted system prompt manually.")

                        except Exception:
                            pass # Fall through to error logging if recovery fails

                        if not recovered:
                            # Capture tool output to diagnose why it skipped the file
                            log = result.stdout.strip() or result.stderr.strip() or "No output"
                            # Debug: Show keys to help identify the correct field
                            keys_found = list(data.keys()) if isinstance(data, dict) else "Not a dict"
                            issues.append(f"{json_file.name} (No new file)\n      [dim]Tool said: {log}[/dim]\n      [red]Keys found: {keys_found}[/red]")

                except subprocess.CalledProcessError as e:
                    issues.append(f"{json_file.name} (Error: {e.stderr.strip()})")

                finally:
                    # Clean up the staged file for the next iteration
                    if staged_file.exists():
                        staged_file.unlink()
        
        console.print("\n[bold green]Processing Complete![/bold green]")
        
        if issues:
            console.print(f"[yellow]Warning:[/yellow] {len(issues)} files did not result in new output:")
            for issue in issues:
                console.print(f"  - {issue}")
        else:
            console.print("All files processed successfully.")

        console.print(f"📂 Files saved to: [cyan]{OUTPUT_DIR.absolute()}[/cyan]")
        
        # Clean up temp directory
        if TEMP_DIR.exists():
            TEMP_DIR.rmdir()

    except FileNotFoundError:
        console.print("[red]Critical Error:[/red] 'aistudio-takeout' command not found in your Path.")
        console.print("Try running: [bold]uv self update[/bold] or [bold]uv sync[/bold]")

if __name__ == "__main__":
    run_conversion()