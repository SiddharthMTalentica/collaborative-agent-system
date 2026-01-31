"""
Document processing for multi-format support
"""

import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
import PyPDF2
import pdfplumber
from docx import Document as DocxDocument
from pptx import Presentation
from PIL import Image
import pytesseract
from utils.logging_config import get_logger
from utils.exceptions import DocumentProcessingException

logger = get_logger(__name__)


class DocumentProcessor:
    """Process documents of various formats"""
    
    def __init__(self):
        self.supported_formats = {
            '.pdf': self._process_pdf,
            '.docx': self._process_docx,
            '.txt': self._process_txt,
            '.pptx': self._process_pptx,
            '.png': self._process_image,
            '.jpg': self._process_image,
            '.jpeg': self._process_image,
        }
    
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process a document and extract text
        
        Args:
            file_path: Path to the document
        
        Returns:
            Dictionary with extracted data
        """
        path = Path(file_path)
        
        if not path.exists():
            raise DocumentProcessingException(f"File not found: {file_path}")
        
        file_ext = path.suffix.lower()
        
        if file_ext not in self.supported_formats:
            raise DocumentProcessingException(
                f"Unsupported file format: {file_ext}. Supported: {list(self.supported_formats.keys())}"
            )
        
        try:
            # Calculate file hash
            file_hash = self._calculate_hash(file_path)
            
            # Extract text using appropriate handler
            text = self.supported_formats[file_ext](file_path)
            
            # Get file metadata
            file_size = path.stat().st_size
            
            result = {
                'filename': path.name,
                'file_type': file_ext.lstrip('.'),
                'file_size_bytes': file_size,
                'file_hash': file_hash,
                'text': text,
                'char_count': len(text),
                'word_count': len(text.split()),
            }
            
            logger.info(f"Processed document: {path.name} ({result['word_count']} words)")
            return result
            
        except Exception as e:
            logger.error(f"Error processing document {file_path}: {str(e)}")
            raise DocumentProcessingException(f"Failed to process document: {str(e)}")
    
    def _calculate_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file"""
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()
    
    def _process_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        text = ""
        
        try:
            # Try pdfplumber first (better for complex layouts)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            logger.warning(f"pdfplumber failed, trying PyPDF2: {str(e)}")
            
            # Fallback to PyPDF2
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            except Exception as e2:
                raise DocumentProcessingException(f"Failed to extract PDF text: {str(e2)}")
        
        return text.strip()
    
    def _process_docx(self, file_path: str) -> str:
        """Extract text from Word document"""
        try:
            doc = DocxDocument(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += "\n" + cell.text
            
            return text.strip()
        except Exception as e:
            raise DocumentProcessingException(f"Failed to extract Word document text: {str(e)}")
    
    def _process_txt(self, file_path: str) -> str:
        """Extract text from plain text file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read().strip()
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    return file.read().strip()
            except Exception as e:
                raise DocumentProcessingException(f"Failed to read text file: {str(e)}")
    
    def _process_pptx(self, file_path: str) -> str:
        """Extract text from PowerPoint presentation"""
        try:
            prs = Presentation(file_path)
            text = ""
            
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
            
            return text.strip()
        except Exception as e:
            raise DocumentProcessingException(f"Failed to extract PowerPoint text: {str(e)}")
    
    def _process_image(self, file_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            raise DocumentProcessingException(f"Failed to extract text from image: {str(e)}")
