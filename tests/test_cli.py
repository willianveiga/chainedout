import json

import pytest

from chained_out import __version__
from chained_out.cli import main


def test_writes_valid_json(tmp_path, capsys, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    output = tmp_path / "resume.json"
    assert main([str(profile), "--pretty", "-o", str(output)]) == 0
    assert json.loads(output.read_text())["basics"]["name"] == "Ada"
    assert capsys.readouterr().err == ""


def test_writes_pdf(tmp_path, capsys, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    output = tmp_path / "resume.pdf"
    assert main([str(profile), "--format", "pdf", "-o", str(output)]) == 0
    assert output.read_bytes().startswith(b"%PDF-")
    assert capsys.readouterr().err == ""


def test_requires_output_path_for_pdf(tmp_path, capsys, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    with pytest.raises(SystemExit, match="2"):
        main([str(profile), "--format", "pdf"])
    assert "PDF output requires --output PATH" in capsys.readouterr().err


def test_rejects_pretty_pdf_output(tmp_path, capsys, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    with pytest.raises(SystemExit, match="2"):
        main([str(profile), "--format", "pdf", "--pretty"])
    assert "--pretty can only be used with JSON output" in capsys.readouterr().err


def test_help_describes_formats_and_examples(capsys):
    with pytest.raises(SystemExit, match="0"):
        main(["--help"])
    help_text = capsys.readouterr().out
    assert "JSON Resume or PDF" in help_text
    assert "--format pdf -o resume.pdf" in help_text


def test_version_uses_package_version(capsys):
    with pytest.raises(SystemExit, match="0"):
        main(["--version"])

    assert capsys.readouterr().out == f"chainedout {__version__}\n"


def test_prints_json_to_stdout(tmp_path, capsys, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    assert main([str(profile)]) == 0
    assert json.loads(capsys.readouterr().out)["basics"]["name"] == "Ada"


def test_ignores_unrelated_directory_csvs(tmp_path, capsys, write_csv):
    write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    write_csv(tmp_path, "Connections.csv", [{"First Name": "Grace"}])
    assert main([str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["basics"]["name"] == "Ada"


def test_quiet_suppresses_warnings(tmp_path, capsys, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada"}])
    unsupported = write_csv(tmp_path, "Connections.csv", [{"First Name": "Grace"}])
    assert main([str(profile), str(unsupported), "--quiet"]) == 0
    assert capsys.readouterr().err == ""


def test_returns_error_for_missing_input(tmp_path, capsys):
    assert main([str(tmp_path / "missing")]) == 2
    assert "does not exist" in capsys.readouterr().err
