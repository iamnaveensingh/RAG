import asyncio
import os
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
import logging
import hashlib

from app.config import get_settings
from app.services.qdrant_client import QdrantService

logger = logging.getLogger(__name__)


class PDFHandler(FileSystemEventHandler):
    def __init__(self, processor):
        self.processor = processor

    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.pdf'):
            logger.info(f"New PDF detected: {event.src_path}")
            asyncio.create_task(self.processor.process_pdf(event.src_path))


class DocumentProcessor:
    def __init__(self, qdrant_service: QdrantService):
        self.settings = get_settings()
        self.qdrant_service = qdrant_service
        self.observer = None
        self.processed_files = set()

        # Initialize LangChain text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )

    async def start(self):
        """Start monitoring the documents folder"""
        documents_path = Path(self.settings.documents_path)

        # Create directory if it doesn't exist
        documents_path.mkdir(parents=True, exist_ok=True)

        # Process existing PDFs
        await self.process_existing_pdfs(documents_path)

        # Start watching for new files
        event_handler = PDFHandler(self)
        self.observer = Observer()
        self.observer.schedule(event_handler, str(documents_path), recursive=False)
        self.observer.start()
        logger.info(f"Started watching directory: {documents_path}")

    async def stop(self):
        """Stop monitoring"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            logger.info("Stopped document processor")

    async def process_existing_pdfs(self, documents_path: Path):
        """Process all existing PDF files in the directory"""
        pdf_files = list(documents_path.glob("*.pdf"))

        if not pdf_files:
            logger.info("No existing PDF files found")
            return

        logger.info(f"Found {len(pdf_files)} existing PDF files")

        for pdf_file in pdf_files:
            try:
                await self.process_pdf(str(pdf_file))
            except Exception as e:
                logger.error(f"Error processing {pdf_file}: {e}")

    async def process_pdf(self, pdf_path: str):
        """Process a single PDF file using LangChain"""
        try:
            file_path = Path(pdf_path)
            filename = file_path.name

            # Check if already processed
            file_hash = self._get_file_hash(pdf_path)

            # Check if this file already exists in Qdrant
            if await self._is_file_already_processed(filename, file_hash):
                logger.info(f"File already processed (found in Qdrant): {filename}")
                self.processed_files.add(file_hash)
                return

            logger.info(f"Processing PDF: {filename}")

            # Load PDF using LangChain's PyPDFLoader
            loader = PyPDFLoader(pdf_path)
            documents = loader.load()

            if not documents:
                logger.warning(f"No content extracted from {filename}")
                return

            logger.info(f"Loaded {len(documents)} pages from {filename}")

            # Split documents into chunks using LangChain's text splitter
            chunks = self.text_splitter.split_documents(documents)

            if not chunks:
                logger.warning(f"No chunks created from {filename}")
                return

            logger.info(f"Split into {len(chunks)} chunks")

            # Prepare texts and metadata for vector store
            texts = [chunk.page_content for chunk in chunks]
            metadata = [
                {
                    "chunk_id": f"{file_hash}_{idx}",
                    "filename": filename,
                    "chunk_index": idx,
                    "total_chunks": len(chunks),
                    "page": chunk.metadata.get("page", 0),
                    "source": chunk.metadata.get("source", filename),
                }
                for idx, chunk in enumerate(chunks)
            ]

            # Store in Qdrant using LangChain
            await self.qdrant_service.add_documents(
                texts=texts,
                metadata=metadata
            )

            # Mark as processed
            self.processed_files.add(file_hash)
            logger.info(f"Successfully processed {filename}: {len(chunks)} chunks")

        except Exception as e:
            logger.error(f"Failed to process PDF {pdf_path}: {e}")
            raise

    async def _is_file_already_processed(self, filename: str, file_hash: str) -> bool:
        """Check if file is already processed by searching Qdrant"""
        try:
            # Search for any chunk with this filename and file hash
            from qdrant_client.models import Filter, FieldCondition, MatchValue

            scroll_result = self.qdrant_service.client.scroll(
                collection_name=self.qdrant_service.collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="metadata.filename",
                            match=MatchValue(value=filename)
                        ),
                        FieldCondition(
                            key="metadata.chunk_id",
                            match=MatchValue(value=f"{file_hash}_0")
                        )
                    ]
                ),
                limit=1
            )

            # If we found any records, the file is already processed
            return len(scroll_result[0]) > 0
        except Exception as e:
            logger.warning(f"Error checking if file is processed: {e}")
            return False

    @staticmethod
    def _get_file_hash(file_path: str) -> str:
        """Generate hash for a file"""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
