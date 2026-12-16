from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build import release_packager
from build.versioning import parse_version


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("1.2.3", (1, 2, 3, 0)),
        ("1.2.3.4", (1, 2, 3, 4)),
        ("1.2.3-rc.1", (1, 2, 3, 0)),
        ("1.2.3-beta.2+build.5", (1, 2, 3, 0)),
    ],
)
def test_parse_version_supports_semver_and_prerelease(version, expected):
    assert parse_version(version) == expected


@pytest.mark.parametrize("version", ["1.2", "1.2.3.4.5", "one.two.three"])
def test_parse_version_rejects_invalid_versions(version):
    with pytest.raises(ValueError):
        parse_version(version)


def test_release_archives_include_gui_executable(tmp_path, monkeypatch):
    monkeypatch.setattr(release_packager, "REPO_ROOT", tmp_path)

    for name in (
        *release_packager.RELEASE_STANDALONE_ASSETS,
        "AceManager.exe",
        "AceManagerGUI.exe",
        "ListaAceStream.exe",
        "Fix.exe",
    ):
        (tmp_path / name).write_bytes(b"test executable")

    config_path = tmp_path / "config.ini"
    config_path.write_text("lista = test\n", encoding="ascii")
    monkeypatch.setattr(release_packager, "ensure_config_ini", lambda: config_path)

    release_packager.package_release("1.2.3-rc.1")

    with zipfile.ZipFile(tmp_path / release_packager.ACE_MANAGER_ZIP_ASSET) as archive:
        assert "AceManagerGUI.exe" in archive.namelist()

    with zipfile.ZipFile(tmp_path / release_packager.GUI_ZIP_ASSET) as archive:
        assert "AceManagerGUI.exe" in archive.namelist()
