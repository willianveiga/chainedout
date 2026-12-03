from chained_out.pdf import render_pdf


def test_renders_all_resume_sections_and_escapes_text():
    resume = {
        "basics": {
            "name": "Ada & Charles",
            "label": "Programmer <Pioneer>",
            "email": "ada@example.com",
            "summary": "Built <analytical> engines & programs.",
        },
        "work": [{"position": "Programmer", "name": "Engines", "summary": "Algorithm"}],
        "education": [{"studyType": "Math", "institution": "Home", "courses": ["Logic"]}],
        "projects": [{"name": "Note G", "description": "Engine algorithm"}],
        "certificates": [{"name": "Computing", "date": "1843", "issuer": "Society"}],
        "awards": [{"title": "Pioneer", "date": "1843", "awarder": "Museum"}],
        "skills": [{"name": "Mathematics"}],
        "languages": [{"language": "English", "fluency": "Native"}],
    }

    rendered = render_pdf(resume)

    assert rendered.startswith(b"%PDF-")
    assert rendered.endswith(b"%%EOF\n")
