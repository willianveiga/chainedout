import json
import subprocess


def test_installed_command_converts_profile(tmp_path, write_csv):
    profile = write_csv(tmp_path, "Profile.csv", [{"First Name": "Ada", "Last Name": "Lovelace"}])

    completed = subprocess.run(
        ["chainedout", str(profile)], check=True, capture_output=True, text=True
    )

    assert json.loads(completed.stdout)["basics"]["name"] == "Ada Lovelace"
    assert completed.stderr == ""
