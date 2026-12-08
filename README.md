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
git clone https://github.com/willianveiga/chainedout.git
cd chainedout
python -m venv .venv
source .venv/bin/activate
python -m pip install .
```

On Windows, activate the environment with `.venv\Scripts\activate` instead. For development,
install the project in editable mode with the `dev` extra:

```bash
python -m pip install -e '.[dev]'
```

## Usage

JSON Resume is the default output format. Convert an extracted LinkedIn export to a JSON file:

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

Warnings are written to standard error. Suppress them when necessary with `--quiet` or `-q`.
The option works with both output formats:

```bash
chainedout linkedin-export/ --quiet | jq '.work'
chainedout linkedin-export/ --format pdf --quiet -o resume.pdf
```

Use `--strict` to fail when conversion produces a warning. It also works with JSON and PDF:

```bash
chainedout linkedin-export/ --strict -o resume.json
chainedout linkedin-export/ --format pdf --strict -o resume.pdf
```

Run `chainedout --help` to see every option and more examples.

## Supported files

ChainedOut recognizes `Profile.csv`, `Positions.csv`, `Education.csv`, `Skills.csv`,
`Certifications.csv`, `Languages.csv`, `Projects.csv`, `Courses.csv`, and `Honors.csv`.
Unrelated CSVs found inside an export directory are ignored.
Standalone courses become individual JSON Resume education entries with `studyType` set to
`Course`.

LinkedIn occasionally changes column names. ChainedOut accepts several known variants and
reports recognized rows it cannot use. Categorized website values such as
`[PERSONAL:https://example.com]` are normalized to plain URLs.
Recognized dates are converted to JSON Resume's year, year-month, or full date format.
Certificate dates require a full date for JSON Resume 1.0.0 compatibility.
Ongoing positions have no end date. Invalid dates, unusable email addresses, and URLs
that cannot be represented as absolute HTTP(S) links are omitted with a warning.

The test suite validates JSON output generated from synthetic LinkedIn exports against
the official JSON Resume schemas for versions **1.11.0** and **1.0.0**.

## Privacy

Conversion happens locally, and both JSON and PDF outputs can contain personal data. The
conventional output names `resume.json` and `resume.pdf`, along with common LinkedIn export
directory names, are excluded by `.gitignore`.

Custom output names are not ignored automatically. Always run `git status` and review every
staged file before committing.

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
