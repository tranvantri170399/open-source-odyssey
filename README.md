# Open Source Odyssey

A zero-dependency Python command-line **"Choose Your Own Adventure"** game built for **Global Hack Week: Open Source Week** (*Use GitHub Copilot to Build a Simple Application*).

## Features

- **Branching Open-Source Storyline**: Navigate issue triage, debugging race conditions, pull request reviews, merge conflicts, and v1.0.0 release prep.
- **4 Distinct Endings**: *Maintainer Hero*, *Silent Debugger*, *Docs Champion*, and *Merge Conflict Mayhem*.
- **Stats & Inventory Gates**: Track `Reputation`, `Energy`, and earned items (`Test Log`, `Repro Script`, `Regression Suite`, `Contributor Badge`) that unlock special actions.
- **Save & Resume**: Save progress atomically to JSON (`[s]`) and resume later with `--load`.
- **Scripted Demo Mode**: Replay deterministic routes cleanly with `--scripted`.

## Requirements

- Python 3.10+ (standard library only, no third-party dependencies required)

## Quick Start

```bash
python3 -m open_source_odyssey
```

### CLI Options

```bash
# Disable ANSI colors
python3 -m open_source_odyssey --no-color

# Run a deterministic demo path to completion
python3 -m open_source_odyssey --scripted 1,1,1

# Save to a custom file and resume later
python3 -m open_source_odyssey --save-file my_run.json
python3 -m open_source_odyssey --load my_run.json
```

During interactive play:
- `1-N`: select a choice
- `s`: save current progress
- `r`: restart adventure
- `q`: quit

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Project Structure

```text
open-source-odyssey/
├── open_source_odyssey/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── engine.py
│   ├── models.py
│   └── story.py
├── tests/
│   └── test_odyssey.py
├── LICENSE
├── pyproject.toml
└── README.md
```

## License

MIT
