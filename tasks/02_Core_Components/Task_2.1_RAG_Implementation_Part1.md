# Task 2.1: RAG Component Implementation

**Epic:** Core Components  
**Priority:** Critical  
**Estimated Time:** 4-5 days  
**Dependencies:** Task 1.1, Task 1.2  

---

## Objective
Implement complete Retrieval-Augmented Generation (RAG) pipeline with multi-format document processing, chunking strategy, embedding generation, and vector search.

---

## Tasks

### 2.1.1 Document Processor
**Time:** 1 day

**Create `components/rag/document_processor.py`:**
```python
"""
Multi-format document processor for RAG pipeline
Supports: PDF, Word, Text, PPTX, Images (with OCR)
"""

from typing import Dict, List, Optional
from pathlib import Path
import hashlib
from datetime import datetime

# Document processing libraries
import PyPDF2
import pdfplumber
from docx import Document as DocxDocument
from pptx import Presentation
import pytesseract
from PIL import Image

from utils.logging_config import get_logger
from utils.exceptions import ValidationException

logger = get_logger(__name__)

class DocumentProcessor:
    """Process documents and extract text content"""
    
    SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt', '.pptx', '.png', '.jpg', '.jpeg']
    
    def __init__(self):
        self.logger = logger
    
    def process_document(self, file_path: str) -> Dict:
        """
        Process a document and extract text content
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dict containing extracted text and metadata
        """
        path = Path(file_path)
        
        if not path.exists():
            raise ValidationException(f"File not found: {file_path}")
        
        file_ext = path.suffix.lower()
        if file_ext not in self.SUPPORTED_FORMATS:
            raise ValidationException(
                f"Unsupported file format: {file_ext}. "
                f"Supported formats: {self.SUPPORTED_FORMATS}"
            )
        
        self.logger.info(f"Processing document: {path.name} ({file_ext})")
        
        # Extract text based on file type
        if file_ext == '.pdf':
            text = self._extract_pdf(file_path)
        elif file_ext == '.docx':
            text = self._extract_docx(file_path)
        elif file_ext == '.txt':
            text = self._extract_text(file_path)
        elif file_ext == '.pptx':
            text = self._extract_pptx(file_path)
        elif file_ext in ['.png', '.jpg', '.jpeg']:
            text = self._extract_image(file_path)
        else:
            raise ValidationException(f"Handler not implemented for {file_ext}")
        
        # Calculate file hash for deduplication
        file_hash = self._calculate_file_hash(file_path)
        
        # Get file metadata
        file_stats = path.stat()
        
        return {
            'text': text,
            'filename': path.name,
            'file_type': file_ext[1:],  # Remove leading dot
            'file_size_bytes': file_stats.st_size,
            'file_hash': file_hash,
            'word_count': len(text.split()),
            'char_count': len(text),
            'processed_at': datetime.utcnow().isoformat()
        }
    
    def _extract_pdf(self, file_path: str) -> str:
        """Extract text from PDF using pdfplumber (better for complex PDFs)"""
        text_parts = []
        
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"[Page {page_num}]\n{page_text}")
                    
                    # Extract text from images in PDF using OCR
                    for image in page.images:
                        try:
                            img = page.within_bbox(
                                (image['x0'], image['top'], image['x1'], image['bottom'])
                            ).to_image()
                            ocr_text = pytesseract.image_to_string(img.original)
                            if ocr_text.strip():
                                text_parts.append(f"[Image OCR on Page {page_num}]\n{ocr_text}")
                        except Exception as e:
                            self.logger.warning(f"OCR failed for image on page {page_num}: {e}")
        
        except Exception as e:
            # Fallback to PyPDF2 if pdfplumber fails
            self.logger.warning(f"pdfplumber failed, trying PyPDF2: {e}")
            return self._extract_pdf_pypdf2(file_path)
        
        return "\n\n".join(text_parts)
    
    def _extract_pdf_pypdf2(self, file_path: str) -> str:
        """Fallback PDF extraction using PyPDF2"""
        text_parts = []
        
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(f"[Page {page_num}]\n{page_text}")
        
        return "\n\n".join(text_parts)
    
    def _extract_docx(self, file_path: str) -> str:
        """Extract text from Word documents"""
        doc = DocxDocument(file_path)
        text_parts = []
        
        # Extract paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        
        # Extract tables
        for table in doc.tables:
            for row in table.rows:
                row_text = ' | '.join(cell.text for cell in row.cells)
                if row_text.strip():
                    text_parts.append(row_text)
        
        return "\n\n".join(text_parts)
    
    def _extract_text(self, file_path: str) -> str:
        """Extract text from plain text files"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            return file.read()
    
    def _extract_pptx(self, file_path: str) -> str:
        """Extract text from PowerPoint presentations"""
        prs = Presentation(file_path)
        text_parts = []
        
        for slide_num, slide in enumerate(prs.slides, 1):
            slide_text = []
            
            # Extract text from shapes
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text)
            
            if slide_text:
                text_parts.append(f"[Slide {slide_num}]\n" + "\n".join(slide_text))
        
        return "\n\n".join(text_parts)
    
    def _extract_image(self, file_path: str) -> str:
        """Extract text from images using OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text if text.strip() else "[No text detected in image]"
        except Exception as e:
            self.logger.error(f"OCR failed for {file_path}: {e}")
            return "[OCR extraction failed]"
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file for deduplication"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
```

**Acceptance Criteria:**
- [ ] PDF extraction works (with fallback)
- [ ] Word document extraction works
- [ ] Text file extraction works
- [ ] PowerPoint extraction works
- [ ] Image OCR extraction works
- [ ] File hash calculated for deduplication
- [ ] Metadata extracted correctly

---

### 2.1.2 Chunking Strategy
**Time:** 1 day

**Create `components/rag/chunking.py`:**
```python
"""
Text chunking with overlap for semantic continuity
"""

from typing import List, Dict
import re
from utils.config import settings
from utils.logging_config import get_logger

logger = get_logger(__name__)

class ChunkingStrategy:
    """Chunk text with configurable size and overlap"""
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        separator: str = "\n\n"
    ):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        self.separator = separator
        self.logger = logger
    
    def chunk_text(self, text: str, metadata: Dict = None) -> List[Dict]:
        """
        Chunk text with overlap
        
        Args:
            text: Input text to chunk
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of chunk dictionaries
        """
        if not text or not text.strip():
            return []
        
        # Split by separator first (paragraph boundaries)
        paragraphs = self._split_by_separator(text)
        
        # Create chunks respecting paragraph boundaries when possible
        chunks = self._create_chunks(paragraphs)
        
        # Add metadata to each chunk
        chunk_dicts = []
        for i, chunk_text in enumerate(chunks):
            chunk_dict = {
                'chunk_index': i,
                'total_chunks': len(chunks),
                'text': chunk_text,
                'char_count': len(chunk_text),
                'word_count': len(chunk_text.split()),
            }
            
            # Add document metadata if provided
            if metadata:
                chunk_dict.update(metadata)
            
            chunk_dicts.append(chunk_dict)
        
        self.logger.info(f"Created {len(chunk_dicts)} chunks from text")
        return chunk_dicts
    
    def _split_by_separator(self, text: str) -> List[str]:
        """Split text by separator (e.g., double newline for paragraphs)"""
        # Split by separator
        parts = text.split(self.separator)
        
        # Filter out empty parts and strip whitespace
        paragraphs = [p.strip() for p in parts if p.strip()]
        
        return paragraphs
    
    def _create_chunks(self, paragraphs: List[str]) -> List[str]:
        """Create chunks from paragraphs with overlap"""
        chunks = []
        current_chunk = []
        current_size = 0
        
        for paragraph in paragraphs:
            para_size = len(paragraph)
            
            # If adding this paragraph exceeds chunk size
            if current_size + para_size > self.chunk_size and current_chunk:
                # Finalize current chunk
                chunk_text = self.separator.join(current_chunk)
                chunks.append(chunk_text)
                
                # Create overlap by keeping last part of current chunk
                overlap_text = self._create_overlap(current_chunk)
                
                # Start new chunk with overlap
                current_chunk = [overlap_text] if overlap_text else []
                current_size = len(overlap_text) if overlap_text else 0
            
            # Add paragraph to current chunk
            current_chunk.append(paragraph)
            current_size += para_size
        
        # Add final chunk if not empty
        if current_chunk:
            chunk_text = self.separator.join(current_chunk)
            chunks.append(chunk_text)
        
        return chunks
    
    def _create_overlap(self, paragraphs: List[str]) -> str:
        """Create overlap text from end of previous chunk"""
        if not paragraphs:
            return ""
        
        # Take paragraphs from the end until we reach overlap size
        overlap_parts = []
        overlap_size = 0
        
        for para in reversed(paragraphs):
            if overlap_size + len(para) <= self.chunk_overlap:
                overlap_parts.insert(0, para)
                overlap_size += len(para)
            else:
                # Take partial paragraph if needed
                remaining = self.chunk_overlap - overlap_size
                if remaining > 0:
                    # Take last N characters from paragraph
                    partial = para[-remaining:]
                    overlap_parts.insert(0, partial)
                break
        
        return self.separator.join(overlap_parts)
    
    def chunk_by_tokens(self, text: str, metadata: Dict = None) -> List[Dict]:
        """
        Alternative: Chunk by token count (for LLM context windows)
        Uses simple word-based tokenization
        """
        words = text.split()
        chunks = []
        
        i = 0
        chunk_idx = 0
        
        while i < len(words):
            # Take chunk_size words
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            chunk_dict = {
                'chunk_index': chunk_idx,
                'text': chunk_text,
                'word_count': len(chunk_words),
                'char_count': len(chunk_text)
            }
            
            if metadata:
                chunk_dict.update(metadata)
            
            chunks.append(chunk_dict)
            
            # Move forward with overlap
            i += self.chunk_size - self.chunk_overlap
            chunk_idx += 1
        
        # Update total_chunks for all
        for chunk in chunks:
            chunk['total_chunks'] = len(chunks)
        
        return chunks
```

**Acceptance Criteria:**
- [ ] Chunking respects paragraph boundaries
- [ ] Overlap preserved between chunks
- [ ] Chunk size configurable
- [ ] Overlap size configurable
- [ ] Metadata attached to chunks
- [ ] Token-based chunking available as alternative

---

### 2.1.3 Embedding Service
**Time:** 1 day

**Create `services/embedding_service.py`:**
```python
"""
Embedding generation service using OpenAI
"""

from typing import List, Union
from openai import OpenAI
from utils.config import settings
from utils.logging_config import get_logger
from utils.exceptions import LLMException

logger = get_logger(__name__)

class EmbeddingService:
    """Generate embeddings using OpenAI API"""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.EMBEDDING_MODEL
        self.dimension = settings.EMBEDDING_DIMENSION
        self.logger = logger
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text
            
        Returns:
            List of float values representing the embedding
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            
            embedding = response.data[0].embedding
            
            # Verify dimension
            if len(embedding) != self.dimension:
                raise LLMException(
                    f"Embedding dimension mismatch: expected {self.dimension}, "
                    f"got {len(embedding)}"
                )
            
            return embedding
            
        except Exception as e:
            self.logger.error(f"Embedding generation failed: {str(e)}")
            raise LLMException(f"Failed to generate embedding: {str(e)}")
    
    def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 100
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches
        
        Args:
            texts: List of input texts
            batch_size: Number of texts to process per API call
            
        Returns:
            List of embeddings
        """
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                
                self.logger.info(
                    f"Generated embeddings for batch {i//batch_size + 1}, "
                    f"texts {i+1}-{min(i+batch_size, len(texts))}"
                )
                
            except Exception as e:
                self.logger.error(f"Batch embedding failed for batch {i//batch_size + 1}: {e}")
                raise LLMException(f"Batch embedding failed: {str(e)}")
        
        return all_embeddings
```

**Acceptance Criteria:**
- [ ] Single embedding generation works
- [ ] Batch embedding generation works
- [ ] Dimension verification implemented
- [ ] Error handling for API failures
- [ ] Logging for monitoring

---

(Continued in Task_2.1_RAG_Implementation_Part2.md due to length...)

**References:**
- Document: 02_Technical_Architecture_Document.md (Section 5.1)
- Document: 04_Database_Design.md (Section 4)
- Document: 01_System_Requirements_Specification.md (FR-3)
