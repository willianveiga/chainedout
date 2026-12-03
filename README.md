# ChainedOut

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-green)
[![CI](https://github.com/willianveiga/chainedout/actions/workflows/ci.yml/badge.svg)](https://github.com/willianveiga/chainedout/actions/workflows/ci.yml)

ChainedOut converts CSV files from a LinkedIn data export into a
[JSON Resume](https://jsonresume.org/schema/) document or a readable PDF. It runs entirely
locally and does not upload personal data.

## Features

- Converts profile, work, education, skills, certificates, languages, projects, courses, and
  honors data.
- Produces machine-readable JSON Resume output by default.
- Produces a formatted PDF when requested.
- Normalizes known LinkedIn column variants and categorized website values.
- Keeps warnings on standard error so JSON can be safely piped to other tools.

## Requirements

- Python 3.10 or newer

## Installation

Clone the repository and install it in an isolated environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

For development tools, install the `dev` extra instead:

```bash
python -m pip install -e '.[dev]'
```

## Usage

Convert an extracted LinkedIn export to JSON:

```bash
chainedout ~/Downloads/Basic_LinkedInDataExport -o resume.json
```

Without `-o`, JSON is written to standard output and can be piped to another command:

```bash
chainedout linkedin-export/ --pretty | jq '.work'
```

Individual CSV files are also accepted:

```bash
chainedout Profile.csv Positions.csv Education.csv --pretty
```

Create a PDF by selecting the PDF format and providing an output file:

```bash
chainedout linkedin-export/ --format pdf -o resume.pdf
```

PDF is binary, so `--output` is required for PDF export and PDF data is never printed to
standard output.

Warnings are written to standard error. Suppress them when necessary with `--quiet` or `-q`:

```bash
chainedout linkedin-export/ --quiet | jq '.work'
```

Use `--strict` to fail when conversion produces a warning:

```bash
chainedout linkedin-export/ --strict -o resume.json
```

Run `chainedout --help` to see every option and more examples.

## Supported files

ChainedOut recognizes `Profile.csv`, `Positions.csv`, `Education.csv`, `Skills.csv`,
`Certifications.csv`, `Languages.csv`, `Projects.csv`, `Courses.csv`, and `Honors.csv`.
Unrelated CSVs found inside an export directory are ignored.

LinkedIn occasionally changes column names. ChainedOut accepts several known variants and
reports recognized rows it cannot use. Categorized website values such as
`[PERSONAL:https://example.com]` are normalized to plain URLs.

## Privacy

Conversion happens locally. Export directories and generated `resume.json` files are excluded
by `.gitignore`, but always review `git status` before committing personal data.

## Limitations

- LinkedIn export formats can change, so new column variants may require converter updates.
- JSON Resume supports richer structures than every LinkedIn export provides.
- PDF output uses a simple built-in layout rather than a selectable theme system.

## Development

Run the same checks used by CI:

```bash
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pytest --cov=chained_out --cov-branch --cov-report=term-missing
python -m build
```

## License

ChainedOut is available under the [MIT License](LICENSE).
