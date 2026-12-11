"""Secure document intake: type sniffing, structural malware checks, optional ClamAV, text extraction."""
import io
import re
import socket
import struct
import zipfile
from dataclasses import dataclass

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.core.config import settings

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
ALLOWED = {PDF_MIME: ".pdf", DOCX_MIME: ".docx"}


class RejectedFile(ValueError):
    pass


@dataclass
class ScanResult:
    clean: bool
    engine: str
    detail: str


def sniff_mime(data: bytes, filename: str) -> str:
    """Determine type from magic bytes — never trust the client-declared content type."""
    if data.startswith(b"%PDF-"):
        return PDF_MIME
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = set(z.namelist())
                if "word/document.xml" in names and "[Content_Types].xml" in names:
                    return DOCX_MIME
        except zipfile.BadZipFile:
            pass
    raise RejectedFile("Only PDF and DOCX resumes are accepted")


def _structural_scan(data: bytes, mime: str) -> ScanResult:
    if mime == PDF_MIME:
        # Active content in a resume PDF is never legitimate.
        for marker in (rb"/JavaScript", rb"/JS\b", rb"/Launch", rb"/EmbeddedFile", rb"/RichMedia", rb"/XFA"):
            if re.search(marker, data):
                return ScanResult(False, "structural", f"PDF contains active content ({marker.decode(errors='ignore')})")
    if mime == DOCX_MIME:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            total = 0
            for info in z.infolist():
                total += info.file_size
                name = info.filename.lower()
                if name.endswith((".bin", "vbaproject.bin")) or "activex" in name or name.endswith(".exe"):
                    return ScanResult(False, "structural", f"DOCX contains macros/embedded binaries ({info.filename})")
                if info.compress_size and info.file_size / max(info.compress_size, 1) > 200:
                    return ScanResult(False, "structural", "DOCX compression ratio indicates a zip bomb")
            if total > 100 * 1024 * 1024:
                return ScanResult(False, "structural", "DOCX expands beyond 100MB")
    return ScanResult(True, "structural", "no active content found")


def _clamav_scan(data: bytes) -> ScanResult:
    host, _, port = settings.clamav_address.partition(":")
    with socket.create_connection((host, int(port or 3310)), timeout=30) as s:
        s.sendall(b"zINSTREAM\0")
        for i in range(0, len(data), 8192):
            chunk = data[i: i + 8192]
            s.sendall(struct.pack("!L", len(chunk)) + chunk)
        s.sendall(struct.pack("!L", 0))
        reply = s.recv(4096).decode(errors="ignore").strip("\0\n ")
    return ScanResult(reply.endswith("OK"), "clamav", reply)


def scan(data: bytes, mime: str) -> ScanResult:
    res = _structural_scan(data, mime)
    if not res.clean:
        return res
    if settings.clamav_address:
        return _clamav_scan(data)
    return res


def extract_text(data: bytes, mime: str) -> str:
    if mime == PDF_MIME:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise RejectedFile("Encrypted PDFs cannot be processed; please upload an unprotected copy")
        if len(reader.pages) > 15:
            raise RejectedFile("Resume PDF has more than 15 pages")
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text(extraction_mode="layout") or page.extract_text() or "")
        text = "\n".join(parts)
    else:
        doc = DocxDocument(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        text = "\n".join(parts)
    # Normalize layout-mode whitespace but keep line structure
    lines = [re.sub(r"[ \t\xa0]{2,}", "  ", ln).rstrip() for ln in text.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 80:
        raise RejectedFile(
            "Could not extract text from this file (it may be a scanned image). Please upload a text-based PDF or DOCX."
        )
    return text
