# Listo

A fast, keyboard-friendly todo app for the desktop, built entirely with Python's standard library — zero dependencies.

<!-- Add a screenshot at docs/screenshot.png, then uncomment:
![Listo screenshot](docs/screenshot.png)
-->

## Features

- **Multiple lists** — organize tasks into named lists in a collapsible sidebar
- **Task management** — add, complete, rename (double-click), and delete tasks
- **Progress at a glance** — each list header shows a `done/total` counter
- **Clear done** — one click to sweep completed tasks out of a list
- **Dark, custom UI** — hand-styled Tkinter interface with hover states and smooth scrolling
- **Persistent storage** — everything is saved to JSON after every change

## Requirements

- Python 3.8+ (Tkinter is included with the standard Python installer on Windows and macOS; on Debian/Ubuntu: `sudo apt install python3-tk`)

## Run it

```bash
python todo_app.py
```

Your lists are stored in `todo_lists.json` in your home directory (`~/todo_lists.json`).

### Building a standalone executable

A PyInstaller spec (`Listo.spec`) is included:

```bash
pip install pyinstaller
pyinstaller Listo.spec
```

## Usage

| Action | How |
|---|---|
| Create a list | `+` in the sidebar |
| Delete a list | `✕` next to its name in the sidebar |
| Add a task | Type in the bottom bar, press `Enter` |
| Complete a task | Click the checkbox or the task text |
| Rename a task | Double-click the task text |
| Delete a task | Hover the row, click `✕` |
| Remove completed tasks | `Clear done` in the list header |

## Tests

```bash
python -m unittest discover tests
```

## Project structure

```
todo_app.py            # the entire application (UI + persistence)
tests/test_todo_app.py # unit tests for the JSON persistence layer
Listo.spec             # PyInstaller build configuration
```

## Contact

For any questions, bugs, or issues related to this project, contact me at
azoxlevrai@gmail.com.