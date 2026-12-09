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
    assert resume["education"] == [
        {"institution": "Home studies", "area": "Mathematics"},
        {"studyType": "Course", "area": "Advanced Mathematics"},
    ]
    assert resume["skills"] == [{"name": "Mathematics", "keywords": ["Mathematics"]}]


def test_converts_standalone_courses_without_education(tmp_path, write_csv):
    courses = write_csv(
        tmp_path,
        "Courses.csv",
        [{"Course Name": name} for name in ("Logic", "Calculus", "Logic", "")],
    )

    result = convert([courses], strict=True)

    assert result.resume["education"] == [
        {"studyType": "Course", "area": "Logic"},
        {"studyType": "Course", "area": "Calculus"},
    ]
    assert result.warnings == []


@pytest.mark.parametrize(
    ("exported", "expected"),
    [
        ("[PERSONAL:https://mysite.com]", "https://mysite.com"),
        ("https://mysite.com", "https://mysite.com"),
        ("https://example.com./cv", "https://example.com./cv"),
        ("https://example.com:65535/cv", "https://example.com:65535/cv"),
        ("https://user@example.com/cv", "https://user@example.com/cv"),
        ("https://%65xample.com/cv", "https://%65xample.com/cv"),
        ("http://[v1.fe]/cv", "http://[v1.fe]/cv"),
        ("[PERSONAL:https://[2001:db8::1]/cv]", "https://[2001:db8::1]/cv"),
        (
            "[PERSONAL:https://user@[2001:db8::1]:8443/cv, COMPANY:https://company.example]",
            "https://user@[2001:db8::1]:8443/cv",
        ),
        ("[PERSONAL:https://mysite.com, COMPANY:https://company.example]", "https://mysite.com"),
    ],
)
def test_normalizes_linkedin_website(exported, expected, tmp_path, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"Websites": exported}])
    assert convert([profile], strict=True).resume["basics"]["url"] == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com:65536/cv",
        "https://example.com/%zz",
        "https:///cv",
        "ftp://example.com/cv",
    ],
)
def test_omits_invalid_or_unsupported_web_url(tmp_path, write_csv, url):
    profile = write_csv(tmp_path, "Profile.csv", [{"Websites": url}])

    result = convert([profile])

    assert "url" not in result.resume.get("basics", {})
    assert result.warnings == ["Omitted invalid JSON Resume field: basics.url."]
    with pytest.raises(ValueError, match=r"basics\.url"):
        convert([profile], strict=True)


def test_normalizes_json_resume_fields(tmp_path, write_csv):
    write_csv(
        tmp_path, "Profile.csv", [{"Email Address": "invalid", "Websites": "www.example.com"}]
    )
    write_csv(
        tmp_path,
        "Positions.csv",
        [{"Title": "Engineer", "Started On": "Jan 2020", "Finished On": "Present"}],
    )
    write_csv(
        tmp_path,
        "Certifications.csv",
        [{"Name": "Training", "Issue Date": "2021-02-30", "URL": "/relative"}],
    )

    result = convert([tmp_path])

    assert result.resume == {
        "basics": {"url": "https://www.example.com"},
        "work": [{"position": "Engineer", "startDate": "2020-01"}],
        "certificates": [{"name": "Training"}],
    }
    assert result.warnings == [
        "Omitted invalid JSON Resume field: basics.email.",
        "Omitted invalid JSON Resume field: certificates.date.",
        "Omitted invalid JSON Resume field: certificates.url.",
    ]
    with pytest.raises(ValueError, match="Strict conversion failed"):
        convert([tmp_path], strict=True)


@pytest.mark.parametrize("partial_date", ["2021", "May 2021"])
def test_omits_partial_certificate_dates(tmp_path, write_csv, partial_date):
    certificates = write_csv(
        tmp_path, "Certifications.csv", [{"Name": "Training", "Issue Date": partial_date}]
    )

    result = convert([certificates])

    assert result.resume["certificates"] == [{"name": "Training"}]
    assert result.warnings == ["Omitted invalid JSON Resume field: certificates.date."]
    with pytest.raises(ValueError, match=r"certificates\.date"):
        convert([certificates], strict=True)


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
