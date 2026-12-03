import pytest

from chained_out.converter import convert


def test_converts_common_linkedin_files(tmp_path, write_csv):
    write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada", "Last Name": "Lovelace"}])
    write_csv(
        tmp_path,
        "Positions.csv",
        [{"Company Name": "Analytical Engines", "Title": "Programmer"}],
    )
    write_csv(
        tmp_path,
        "Education.csv",
        [{"School Name": "Home studies", "Field Of Study": "Mathematics"}],
    )
    write_csv(tmp_path, "Skills.csv", [{"Name": "Mathematics"}, {"Name": "Mathematics"}])
    write_csv(tmp_path, "Courses.csv", [{"Name": "Advanced Mathematics"}])

    resume = convert([tmp_path]).resume

    assert resume["basics"]["name"] == "Ada Lovelace"
    assert resume["work"][0]["name"] == "Analytical Engines"
    assert resume["education"][0]["courses"] == ["Advanced Mathematics"]
    assert resume["skills"] == [{"name": "Mathematics", "keywords": ["Mathematics"]}]


@pytest.mark.parametrize(
    ("exported", "expected"),
    [
        ("[PERSONAL:https://mysite.com]", "https://mysite.com"),
        ("https://mysite.com", "https://mysite.com"),
        ("[PERSONAL:https://mysite.com, COMPANY:https://company.example]", "https://mysite.com"),
    ],
)
def test_normalizes_linkedin_website(exported, expected, tmp_path, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"Websites": exported}])
    assert convert([profile]).resume["basics"]["url"] == expected


def test_converts_additional_linkedin_files(tmp_path, write_csv):
    write_csv(
        tmp_path,
        "Certifications.csv",
        [{"Name": "Programming", "Authority": "Royal Society"}],
    )
    write_csv(tmp_path, "Languages.csv", [{"Name": "English", "Proficiency": "Native"}])
    write_csv(tmp_path, "Projects.csv", [{"Title": "Note G"}])
    write_csv(tmp_path, "Honors.csv", [{"Title": "Pioneer"}])

    resume = convert([tmp_path]).resume

    assert resume["certificates"][0]["issuer"] == "Royal Society"
    assert resume["languages"] == [{"language": "English", "fluency": "Native"}]
    assert resume["projects"][0]["name"] == "Note G"
    assert resume["awards"][0]["title"] == "Pioneer"


def test_reports_unsupported_input(tmp_path, write_csv):
    write_csv(tmp_path, "Connections.csv", [{"First Name": "Grace"}])
    with pytest.raises(ValueError, match="No supported"):
        convert([tmp_path])


def test_strict_mode_rejects_conversion_warnings(tmp_path, write_csv):
    write_csv(tmp_path, "Positions.csv", [{"Company Name": "", "Title": ""}])
    with pytest.raises(ValueError, match="Strict conversion failed"):
        convert([tmp_path], strict=True)
