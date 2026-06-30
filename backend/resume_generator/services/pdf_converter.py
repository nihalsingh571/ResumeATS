"""
PDF Converter
=============
Converts DOCX to PDF using LibreOffice in headless mode.

Fallback: If LibreOffice is not found, returns None and notifies the user.

LibreOffice detection paths (Windows):
  - C:\\Program Files\\LibreOffice\\program\\soffice.exe
  - C:\\Program Files (x86)\\LibreOffice\\program\\soffice.exe
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import logging
import shutil

logger = logging.getLogger(__name__)

LIBREOFFICE_PATHS = [
    r'C:\Program Files\LibreOffice\program\soffice.exe',
    r'C:\Program Files (x86)\LibreOffice\program\soffice.exe',
    'soffice',   # If on PATH (Linux/Mac)
    'libreoffice',
]


def find_libreoffice() -> str | None:
    """Detect LibreOffice executable path."""
    for path in LIBREOFFICE_PATHS:
        if shutil.which(path) or os.path.isfile(path):
            return path
    return None


def docx_bytes_to_pdf(docx_bytes: bytes) -> bytes | None:
    """
    Convert DOCX bytes to PDF bytes using LibreOffice headless.

    Returns:
        PDF bytes if successful, None if LibreOffice not available.
    """
    libreoffice = find_libreoffice()
    if not libreoffice:
        logger.warning(
            "LibreOffice not found. PDF generation unavailable. "
            "Please install LibreOffice from https://www.libreoffice.org/download/"
        )
        return None

    with tempfile.TemporaryDirectory() as tmpdir:
        docx_path = os.path.join(tmpdir, 'resume.docx')
        pdf_path = os.path.join(tmpdir, 'resume.pdf')

        # Write DOCX to temp file
        with open(docx_path, 'wb') as f:
            f.write(docx_bytes)

        # Run LibreOffice conversion
        try:
            result = subprocess.run(
                [
                    libreoffice,
                    '--headless',
                    '--convert-to', 'pdf',
                    '--outdir', tmpdir,
                    docx_path
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                logger.error(f"LibreOffice conversion failed: {result.stderr}")
                return None

            if not os.path.exists(pdf_path):
                logger.error("LibreOffice ran but PDF was not created.")
                return None

            with open(pdf_path, 'rb') as f:
                return f.read()

        except subprocess.TimeoutExpired:
            logger.error("LibreOffice conversion timed out after 60s.")
            return None
        except Exception as exc:
            logger.error(f"PDF conversion error: {exc}")
            return None


def is_pdf_available() -> bool:
    """Check if PDF generation is possible."""
    return find_libreoffice() is not None


def get_pdf_unavailable_message() -> dict:
    """Return user-friendly message when LibreOffice is not installed."""
    return {
        'pdf_available': False,
        'message': 'LibreOffice is required for PDF generation.',
        'install_steps': [
            '1. Download LibreOffice from https://www.libreoffice.org/download/',
            '2. Install with default settings',
            '3. Restart this application — PDF generation will activate automatically',
        ],
        'alternative': 'Download the DOCX file and convert it to PDF using Word or Google Docs.'
    }
