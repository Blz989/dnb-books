"""Put the staff manual's text (manual/manual.html) and its screenshots together into one HTML file and a PDF.
scripts/build_manual.sh makes the screenshots from a demo database and runs this."""
import base64
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.template.loader import get_template, render_to_string
from django.utils import timezone

TEMPLATE = "manual/manual.html"
CSS = Path(settings.BASE_DIR) / "core" / "static" / "core" / "manual.css"


def used_shots() -> list[str]:
    source = Path(get_template(TEMPLATE).origin.name).read_text()
    return sorted(set(re.findall(r'{%\s*shot\s+"([a-z0-9-]+)"', source)))


class Command(BaseCommand):
    help = "Build the staff manual: --shots DIR of NAME.jpg screenshots, --out FILE.html, optional --pdf FILE.pdf."

    def add_arguments(self, parser):
        parser.add_argument("--shots", required=True)
        parser.add_argument("--out", required=True)
        parser.add_argument("--pdf")

    def handle(self, *args, shots, out, pdf=None, **options):
        folder = Path(shots)
        names = used_shots()
        missing = [n for n in names if not (folder / f"{n}.jpg").is_file()]
        if missing:
            raise CommandError("Missing screenshots: " + ", ".join(missing))
        images = {n: "data:image/jpeg;base64," + base64.b64encode((folder / f"{n}.jpg").read_bytes()).decode()
                  for n in names}
        html = render_to_string(TEMPLATE, {"shots": images, "built": timezone.localdate(), "css": CSS.read_text()})
        Path(out).write_text(html)
        self.stdout.write(f"Wrote {out} ({len(names)} screenshots).")
        if pdf:
            from weasyprint import HTML

            HTML(string=html).write_pdf(pdf)
            self.stdout.write(f"Wrote {pdf}.")
