import json
import subprocess
from pathlib import Path

import pytest
from jsonschema import Draft7Validator
from jsonschema.validators import validator_for


def test_installed_command_converts_profile(tmp_path, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada", "Last Name": "Lovelace"}])

    completed = subprocess.run(
        ["chainedout", str(profile)], check=True, capture_output=True, text=True
    )

    assert json.loads(completed.stdout)["basics"]["name"] == "Ada Lovelace"
    assert completed.stderr == ""


@pytest.mark.parametrize("schema_version", ["1.0.0", "1.11.0"])
def test_cli_json_conforms_to_json_resume_schema(tmp_path, write_csv, schema_version):
    examples = {
        "Profile.csv": {"First Name": "Ada", "Email Address": "ada@example.com"},
        "Positions.csv": {"Title": "Engineer", "Started On": "Jan 2020", "Location": "London"},
        "Education.csv": {"School Name": "Example University"},
        "Courses.csv": {"Name": "Logic"},
        "Skills.csv": {"Name": "Mathematics"},
        "Certifications.csv": {"Name": "Training", "Issue Date": "2021-05-06"},
        "Languages.csv": {"Name": "English"},
        "Projects.csv": {"Title": "Example Project", "URL": "https://[2001:db8::1]/project"},
        "Honors.csv": {"Title": "Example Award", "Issue Date": "2022"},
    }
    for filename, row in examples.items():
        write_csv(tmp_path, filename, [row])

    completed = subprocess.run(
        ["chainedout", str(tmp_path), "--strict"], check=True, capture_output=True, text=True
    )
    resume = json.loads(completed.stdout)

    schema_path = Path(__file__).parent / "fixtures" / f"json-resume-{schema_version}.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = validator_for(schema)
    validator.check_schema(schema)
    # The Draft 4 checker omits the date format used by the 1.0.0 schema.
    validator(schema, format_checker=Draft7Validator.FORMAT_CHECKER).validate(resume)
    assert resume["certificates"][0]["date"] == "2021-05-06"
    assert resume["projects"][0]["url"] == "https://[2001:db8::1]/project"
    assert set(resume) == {
        "basics",
        "work",
        "education",
        "skills",
        "certificates",
        "languages",
        "projects",
        "awards",
    }
