"""Convert LinkedIn data-export CSV files into JSON Resume data."""

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from email.errors import HeaderParseError
from email.headerregistry import Address
from pathlib import Path
from typing import Any, TypeAlias, cast
from urllib.parse import urlsplit

CsvRow: TypeAlias = dict[str, str]
Resume: TypeAlias = dict[str, Any]

SUPPORTED_FILES = {
    "profile",
    "positions",
    "education",
    "skills",
    "certifications",
    "languages",
    "projects",
    "courses",
    "honors",
}

LINKEDIN_WEBSITE_PATTERN = re.compile(
    r"(?:^|\[|,)\s*[^:,\]]+\s*:\s*((?:https?://|www\.)(?:\[[^\]]+\])?[^,\]]*)",
    re.IGNORECASE,
)
RESUME_DATE = re.compile(r"[12][0-9]{3}(?:-[0-9]{2}(?:-[0-9]{2})?)?")
WEB_URL = re.compile(
    r"https?://(?:[a-z0-9-]+(?:\.[a-z0-9-]+)*\.?|\[[0-9a-f:.]+\])(?::[0-9]+)?"
    r"(?:/(?:[a-z0-9._~!$&'()*+,;=:@/-]|%[0-9a-f]{2})*)?"
    r"(?:\?(?:[a-z0-9._~!$&'()*+,;=:@/?-]|%[0-9a-f]{2})*)?"
    r"(?:#(?:[a-z0-9._~!$&'()*+,;=:@/?-]|%[0-9a-f]{2})*)?",
    re.IGNORECASE | re.ASCII,
)


@dataclass
class ConversionResult:
    resume: Resume
    warnings: list[str] = field(default_factory=list)


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _first(row: CsvRow, *names: str) -> str:
    normalized = {key.strip().casefold(): _clean(value) for key, value in row.items() if key}
    for name in names:
        value = normalized.get(name.casefold(), "")
        if value:
            return value
    return ""


def _website(value: str) -> str:
    """Remove LinkedIn's website category wrapper, such as ``[PERSONAL:https://…]``."""
    match = LINKEDIN_WEBSITE_PATTERN.search(value)
    return match.group(1).strip() if match else value


def _resume_date(value: str) -> str:
    if value.casefold() in {"present", "current"}:
        return ""
    if RESUME_DATE.fullmatch(value):
        try:
            date.fromisoformat(value + {4: "-01-01", 7: "-01", 10: ""}[len(value)])
        except ValueError:
            return ""
        return value
    for pattern, precision in (
        ("%d %b %Y", 10),
        ("%d %B %Y", 10),
        ("%b %Y", 7),
        ("%B %Y", 7),
    ):
        try:
            normalized = datetime.strptime(value, pattern).date().isoformat()[:precision]
        except ValueError:
            continue
        return normalized if RESUME_DATE.fullmatch(normalized) else ""
    return ""


def _resume_url(value: str) -> str:
    if value.lower().startswith("www."):
        value = "https://" + value
    if not WEB_URL.fullmatch(value):
        return ""
    try:
        # urlsplit validates bracketed IP literals and checks the port on access.
        _ = urlsplit(value).port
    except ValueError:
        return ""
    return value


def _certificate_date(value: str) -> str:
    normalized = _resume_date(value)
    # JSON Resume 1.0.0 requires a full certificate date.
    return normalized if len(normalized) == 10 else ""


def _resume_email(value: str) -> str:
    try:
        address = Address(addr_spec=value)
    except (ValueError, HeaderParseError, IndexError):
        return ""
    return address.addr_spec if address.domain and value.isascii() else ""


def _normalize_schema_fields(section: str, entry: Resume, warnings: list[str]) -> None:
    for key, normalize in (
        ("startDate", _resume_date),
        ("endDate", _resume_date),
        ("date", _certificate_date if section == "certificates" else _resume_date),
        ("url", _resume_url),
        ("email", _resume_email),
    ):
        value = entry.get(key)
        if not value:
            continue
        entry[key] = normalize(value)
        if not entry[key] and not (key == "endDate" and value.casefold() in {"present", "current"}):
            warnings.append(f"Omitted invalid JSON Resume field: {section}.{key}.")


def _compact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: compacted
            for key, item in value.items()
            if (compacted := _compact(item)) not in ("", [], {}, None)
        }
    if isinstance(value, list):
        return [
            compacted for item in value if (compacted := _compact(item)) not in ("", [], {}, None)
        ]
    return value


def _read_csv(path: Path) -> list[CsvRow]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _file_kind(path: Path) -> str | None:
    kind = path.stem.strip().casefold()
    return kind if kind in SUPPORTED_FILES else None


def discover_csvs(inputs: Iterable[str | Path]) -> tuple[dict[str, list[Path]], list[str]]:
    found: dict[str, list[Path]] = {}
    warnings: list[str] = []
    for raw in inputs:
        path = Path(raw).expanduser()
        if not path.exists():
            raise FileNotFoundError(f"Input does not exist: {path}")
        is_directory = path.is_dir()
        candidates = sorted(path.glob("*.csv")) if is_directory else [path]
        for candidate in candidates:
            if candidate.suffix.casefold() != ".csv":
                warnings.append(f"Ignored non-CSV input: {candidate}")
                continue
            kind = _file_kind(candidate)
            if kind is None:
                if not is_directory:
                    warnings.append(f"Ignored unsupported CSV: {candidate.name}")
                continue
            found.setdefault(kind, []).append(candidate)
    return found, warnings


def _load_rows(files: dict[str, list[Path]]) -> dict[str, list[CsvRow]]:
    rows: dict[str, list[CsvRow]] = {}
    for kind, paths in files.items():
        rows[kind] = []
        for path in paths:
            try:
                rows[kind].extend(_read_csv(path))
            except (OSError, UnicodeError, csv.Error) as exc:
                raise ValueError(f"Could not read {path}: {exc}") from exc
    return rows


def _convert_profile(rows: list[CsvRow]) -> Resume:
    if not rows:
        return {}
    row = rows[0]
    first = _first(row, "First Name")
    last = _first(row, "Last Name")
    return cast(
        Resume,
        _compact(
            {
                "name": " ".join(part for part in (first, last) if part),
                "label": _first(row, "Headline"),
                "email": _first(row, "Email Address", "Email"),
                "phone": _first(row, "Phone Number", "Phone"),
                "url": _website(
                    _first(row, "Websites", "Website", "Profile URL", "Public Profile Url")
                ),
                "summary": _first(row, "Summary", "About"),
                "location": {
                    "address": _first(row, "Address"),
                    "city": _first(row, "Geo Location", "Location"),
                },
            },
        ),
    )


def _convert_positions(rows: list[CsvRow], warnings: list[str]) -> list[Resume]:
    work = []
    for row in rows:
        item = _compact(
            {
                "name": _first(row, "Company Name", "Company"),
                "position": _first(row, "Title", "Position"),
                "url": _first(row, "Company URL", "URL"),
                "startDate": _first(row, "Started On", "Start Date"),
                "endDate": _first(row, "Finished On", "End Date"),
                "summary": _first(row, "Description"),
                "location": _first(row, "Location"),
            }
        )
        if item.get("name") or item.get("position"):
            work.append(item)
        else:
            warnings.append("Skipped a Positions row without a company or title.")
    return work


def _convert_education(rows: list[CsvRow], warnings: list[str]) -> list[Resume]:
    education = []
    for row in rows:
        item = _compact(
            {
                "institution": _first(row, "School Name", "School"),
                "url": _first(row, "School URL", "URL"),
                "area": _first(row, "Field Of Study", "Field of Study"),
                "studyType": _first(row, "Degree Name", "Degree"),
                "startDate": _first(row, "Start Date", "Started On"),
                "endDate": _first(row, "End Date", "Finished On"),
                "score": _first(row, "Grade"),
            }
        )
        if item.get("institution"):
            education.append(item)
        else:
            warnings.append("Skipped an Education row without a school.")
    return education


def _convert_skills(rows: list[CsvRow]) -> list[Resume]:
    names = [_first(row, "Name", "Skill Name", "Skill") for row in rows]
    unique_names = dict.fromkeys(name for name in names if name)
    return [{"name": name, "keywords": [name]} for name in unique_names]


def _convert_certifications(rows: list[CsvRow]) -> list[Resume]:
    certificates = []
    for row in rows:
        item = _compact(
            {
                "name": _first(row, "Name", "Certification Name"),
                "date": _first(row, "Started On", "Issue Date"),
                "issuer": _first(row, "Authority", "Issuing Organization"),
                "url": _first(row, "Url", "URL"),
            }
        )
        if item.get("name"):
            certificates.append(item)
    return certificates


def _convert_languages(rows: list[CsvRow]) -> list[Resume]:
    languages = []
    for row in rows:
        item = _compact(
            {"language": _first(row, "Name", "Language"), "fluency": _first(row, "Proficiency")}
        )
        if item.get("language"):
            languages.append(item)
    return languages


def _convert_projects(rows: list[CsvRow]) -> list[Resume]:
    projects = []
    for row in rows:
        item = _compact(
            {
                "name": _first(row, "Title", "Name"),
                "description": _first(row, "Description"),
                "startDate": _first(row, "Started On", "Start Date"),
                "endDate": _first(row, "Finished On", "End Date"),
                "url": _first(row, "Url", "URL"),
            }
        )
        if item.get("name"):
            projects.append(item)
    return projects


def _convert_awards(rows: list[CsvRow]) -> list[Resume]:
    awards = []
    for row in rows:
        item = _compact(
            {
                "title": _first(row, "Title", "Name"),
                "date": _first(row, "Issued On", "Issue Date"),
                "awarder": _first(row, "Issuer"),
                "summary": _first(row, "Description"),
            }
        )
        if item.get("title"):
            awards.append(item)
    return awards


def _convert_courses(rows: list[CsvRow]) -> list[Resume]:
    names = [_first(row, "Name", "Course Name") for row in rows]
    return [{"studyType": "Course", "area": name} for name in dict.fromkeys(names) if name]


def convert(inputs: Iterable[str | Path], *, strict: bool = False) -> ConversionResult:
    files, warnings = discover_csvs(inputs)
    if not files:
        raise ValueError("No supported LinkedIn CSV files were found.")
    rows = _load_rows(files)

    resume: Resume = {
        "basics": _convert_profile(rows.get("profile", [])),
        "work": _convert_positions(rows.get("positions", []), warnings),
        "education": _convert_education(rows.get("education", []), warnings)
        + _convert_courses(rows.get("courses", [])),
        "skills": _convert_skills(rows.get("skills", [])),
        "certificates": _convert_certifications(rows.get("certifications", [])),
        "languages": _convert_languages(rows.get("languages", [])),
        "projects": _convert_projects(rows.get("projects", [])),
        "awards": _convert_awards(rows.get("honors", [])),
    }
    for section, entries in resume.items():
        for entry in entries if isinstance(entries, list) else [entries]:
            _normalize_schema_fields(section, entry, warnings)
    if strict and warnings:
        raise ValueError("Strict conversion failed: " + " ".join(warnings))
    return ConversionResult(resume=_compact(resume), warnings=warnings)
