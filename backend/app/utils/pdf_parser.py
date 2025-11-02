import pdfplumber
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class PDFParser:
    @staticmethod
    def extract_text(pdf_path: str) -> str:
        """Extract text from a PDF file"""
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"

            logger.info(f"Extracted {len(text)} characters from {Path(pdf_path).name}")
            return text.strip()

        except Exception as e:
            logger.error(f"Failed to parse PDF {pdf_path}: {e}")
            raise

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
        """Split text into overlapping chunks"""
        if not text:
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]

            # Try to break at sentence boundary
            if end < text_length:
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)

                if break_point > chunk_size * 0.5:  # Only break if we're past halfway
                    end = start + break_point + 1
                    chunk = text[start:end]

            chunks.append(chunk.strip())
            start = end - overlap if end < text_length else text_length

        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks
