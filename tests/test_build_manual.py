"""The staff manual build (plan 2026-12-05-staff-manual, Task 1)."""
import re
from io import BytesIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "core" / "templates" / "manual" / "manual.html"
CAPTURE = ROOT / "scripts" / "manual_shots.mjs"


def used_shots() -> set[str]:
    return set(re.findall(r'{%\s*shot\s+"([a-z0-9-]+)"', TEMPLATE.read_text()))


def jpeg() -> bytes:
    out = BytesIO()
    Image.new("RGB", (8, 6), (200, 210, 190)).save(out, "JPEG")
    return out.getvalue()


@pytest.fixture
def shots(tmp_path):
    folder = tmp_path / "shots"
    folder.mkdir()
    for name in used_shots():
        (folder / f"{name}.jpg").write_bytes(jpeg())
    return folder


def test_the_template_uses_shots():
    assert len(used_shots()) >= 2


def test_renders_with_every_shot_embedded(shots, tmp_path):
    out = tmp_path / "manual.html"
    call_command("build_manual", shots=str(shots), out=str(out))
    html = out.read_text()
    assert html.startswith("<!DOCTYPE html>") and "Using DNB Books" in html
    assert html.count('src="data:image/jpeg;base64,') == len(re.findall(r"{%\s*shot\s", TEMPLATE.read_text()))
    assert "Auto" in html and "Light" in html and "Dark" in html  # theme toggle


def test_a_missing_shot_stops_the_build_and_names_it(shots, tmp_path):
    gone = sorted(used_shots())[0]
    (shots / f"{gone}.jpg").unlink()
    with pytest.raises(CommandError, match=f"Missing screenshots: {gone}"):
        call_command("build_manual", shots=str(shots), out=str(tmp_path / "manual.html"))
    assert not (tmp_path / "manual.html").exists()


def test_writes_the_pdf(shots, tmp_path):
    pdf = tmp_path / "manual.pdf"
    call_command("build_manual", shots=str(shots), out=str(tmp_path / "manual.html"), pdf=str(pdf))
    assert pdf.read_bytes().startswith(b"%PDF")


def test_every_shot_the_text_uses_is_captured():
    captured = set(re.findall(r'name:\s*"([a-z0-9-]+)"', CAPTURE.read_text()))
    assert used_shots() <= captured, sorted(used_shots() - captured)


def test_the_stylesheet_is_inlined_from_static(shots, tmp_path):
    # Colors live in core/static/core/manual.css (templates hold no hex colors; see test_design).
    out = tmp_path / "manual.html"
    call_command("build_manual", shots=str(shots), out=str(out))
    css = (ROOT / "core" / "static" / "core" / "manual.css").read_text()
    assert "--accent" in css and css.strip() in out.read_text()
