"""Local document storage and lightweight text extraction for onboarding."""

import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg"}


def extract_preview(content: bytes, extension: str) -> str:
    """Extract a short text preview where the format supports it."""
    if extension == ".pdf":
        try:
            import pymupdf

            with pymupdf.open(stream=content, filetype="pdf") as document:
                return "\n".join(page.get_text() for page in document)[:5000].strip()
        except Exception:
            return "Le fichier PDF est enregistré; son texte n’a pas pu être lu en mode démo."
    if extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                root = ElementTree.fromstring(archive.read("word/document.xml"))
            text_nodes = [node.text or "" for node in root.iter() if node.tag.endswith("}t")]
            return " ".join(text_nodes)[:5000].strip()
        except Exception:
            return "Le document Word est enregistré; son texte n’a pas pu être lu en mode démo."
    if extension in {".png", ".jpg", ".jpeg"}:
        return "Image reçue; lecture visuelle simulée par le fournisseur de démonstration."
    return "Document Word enregistré; aperçu texte indisponible pour ce format."


def parse_schedule_preview(text: str) -> list[dict[str, object]]:
    """Parse simple weekday/time rows from extracted timetable text."""
    weekday_names = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6}
    time_pattern = r"(?P<start>\d{1,2}[:h]\d{2})\s*(?:-|–|à|au)\s*(?P<end>\d{1,2}[:h]\d{2})"
    rows = []
    for line in text.splitlines():
        lowered = line.casefold()
        day = next((name for name in weekday_names if name in lowered), None)
        match = re.search(time_pattern, line, flags=re.IGNORECASE)
        if not day or not match:
            continue
        start = match.group("start").replace("h", ":").replace("H", ":")
        end = match.group("end").replace("h", ":").replace("H", ":")
        if len(start) == 4:
            start = f"0{start}"
        if len(end) == 4:
            end = f"0{end}"
        if end <= start:
            continue
        before = line[:match.start()].strip(" :-–")
        after = line[match.end():].strip(" :-–")
        title = before if before and day not in before.casefold() else after
        title = title or "Cours"
        rows.append({"weekday": weekday_names[day], "title": title[:100], "start": start, "end": end, "type": "school"})
    return rows
