"""
Magari AiGENT Semantic Chunker

Splits documents into chunks for RAG retrieval.
300-600 tokens, 50-token overlap, never splits tables.
"""

import re
from dataclasses import dataclass
from typing import List, Optional

import structlog

from app.core.config import settings
from .document_parser import ParsedDocument, ParsedSection

logger = structlog.get_logger(__name__)


@dataclass
class Chunk:
    """A chunk of text ready for embedding."""
    content: str
    token_count: int
    chunk_index: int
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    is_table: bool = False
    table_data: Optional[dict] = None
    image_paths: Optional[List[str]] = None


class SemanticChunker:
    """Split documents into semantic chunks."""

    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
    ):
        self.chunk_size = chunk_size or settings.RAG_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.RAG_CHUNK_OVERLAP

    def chunk_document(self, parsed_doc: ParsedDocument) -> List[Chunk]:
        """Chunk a parsed document into pieces."""
        chunks = []
        chunk_index = 0

        for section in parsed_doc.sections:
            # Get image paths from section
            section_images = section.images if section.images else None

            # Never split tables
            if section.is_table:
                chunks.append(Chunk(
                    content=section.content,
                    token_count=self._estimate_tokens(section.content),
                    chunk_index=chunk_index,
                    page_number=section.page_number,
                    section_title=section.title,
                    is_table=True,
                    table_data=section.table_data,
                    image_paths=section_images,
                ))
                chunk_index += 1
                continue

            # Split text sections
            section_chunks = self._split_text(
                section.content,
                page_number=section.page_number,
                section_title=section.title,
                start_index=chunk_index,
                image_paths=section_images,
            )
            chunks.extend(section_chunks)
            chunk_index += len(section_chunks)

        # If no sections, chunk the full text
        if not chunks and parsed_doc.text:
            chunks = self._split_text(parsed_doc.text, start_index=0)

        logger.info("document_chunked", total_chunks=len(chunks))
        return chunks

    def _split_text(
        self,
        text: str,
        page_number: Optional[int] = None,
        section_title: Optional[str] = None,
        start_index: int = 0,
        image_paths: Optional[List[str]] = None,
    ) -> List[Chunk]:
        """Split text into overlapping chunks by paragraphs."""
        if not text.strip():
            return []

        # Split by paragraphs first
        paragraphs = re.split(r'\n\s*\n', text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        chunks = []
        current_text = ""
        current_tokens = 0

        for para in paragraphs:
            para_tokens = self._estimate_tokens(para)

            # If single paragraph exceeds chunk size, split by sentences
            if para_tokens > self.chunk_size:
                if current_text:
                    chunks.append(Chunk(
                        content=current_text.strip(),
                        token_count=current_tokens,
                        chunk_index=start_index + len(chunks),
                        page_number=page_number,
                        section_title=section_title,
                        image_paths=image_paths,
                    ))
                    current_text = ""
                    current_tokens = 0

                sentence_chunks = self._split_by_sentences(
                    para, page_number, section_title, start_index + len(chunks),
                    image_paths=image_paths,
                )
                chunks.extend(sentence_chunks)
                continue

            # Check if adding this paragraph exceeds chunk size
            if current_tokens + para_tokens > self.chunk_size and current_text:
                chunks.append(Chunk(
                    content=current_text.strip(),
                    token_count=current_tokens,
                    chunk_index=start_index + len(chunks),
                    page_number=page_number,
                    section_title=section_title,
                    image_paths=image_paths,
                ))

                # Overlap: keep last portion
                overlap_text = self._get_overlap(current_text)
                current_text = overlap_text + "\n\n" + para if overlap_text else para
                current_tokens = self._estimate_tokens(current_text)
            else:
                current_text = current_text + "\n\n" + para if current_text else para
                current_tokens += para_tokens

        # Don't forget the last chunk
        if current_text.strip():
            chunks.append(Chunk(
                content=current_text.strip(),
                token_count=self._estimate_tokens(current_text),
                chunk_index=start_index + len(chunks),
                page_number=page_number,
                section_title=section_title,
                image_paths=image_paths,
            ))

        return chunks

    def _split_by_sentences(
        self,
        text: str,
        page_number: Optional[int],
        section_title: Optional[str],
        start_index: int,
        image_paths: Optional[List[str]] = None,
    ) -> List[Chunk]:
        """Split text by sentences when paragraphs are too long."""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current_text = ""
        current_tokens = 0

        for sentence in sentences:
            sent_tokens = self._estimate_tokens(sentence)

            if current_tokens + sent_tokens > self.chunk_size and current_text:
                chunks.append(Chunk(
                    content=current_text.strip(),
                    token_count=current_tokens,
                    chunk_index=start_index + len(chunks),
                    page_number=page_number,
                    section_title=section_title,
                    image_paths=image_paths,
                ))
                current_text = sentence
                current_tokens = sent_tokens
            else:
                current_text = current_text + " " + sentence if current_text else sentence
                current_tokens += sent_tokens

        if current_text.strip():
            chunks.append(Chunk(
                content=current_text.strip(),
                token_count=self._estimate_tokens(current_text),
                chunk_index=start_index + len(chunks),
                page_number=page_number,
                section_title=section_title,
                image_paths=image_paths,
            ))

        return chunks

    def _get_overlap(self, text: str) -> str:
        """Get the overlap portion from the end of text."""
        words = text.split()
        overlap_words = int(self.chunk_overlap * 1.3)  # ~tokens to words ratio
        if len(words) > overlap_words:
            return " ".join(words[-overlap_words:])
        return ""

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Rough token estimation (~0.75 tokens per word)."""
        return int(len(text.split()) * 1.3)


semantic_chunker = SemanticChunker()
