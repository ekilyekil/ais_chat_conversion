# AI Studio Chat Conversion

A high-performance Python utility designed to bulk-convert Google AI Studio chat exports from JSON to readable Markdown format.

## Overview
This project automates the processing of `.json` files exported via Google Takeout or AI Studio, transforming them into structured `.md` files for easier reading, archiving, and searching.

## Tech Stack
* **Language:** Python 3.12+
* **Environment Manager:** [uv](https://github.com/astral-sh/uv)
* **Core Library:** `aistudio-takeout`
* **UI:** `rich` for terminal progress tracking

## Getting Started
1. Ensure you have `uv` installed on your system.
2. Place your raw JSON files in the `/input` directory.
3. Run the conversion script:
   ```powershell
   uv run convert.py