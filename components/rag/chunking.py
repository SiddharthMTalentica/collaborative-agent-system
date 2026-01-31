"""
Text chunking strategies for RAG
"""

from typing import List, Dict, Any, Optional
import tiktoken
from config import settings
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ChunkingStrategy:
    """Chunk text into overlapping segments"""
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        encoding_name: str = "cl100k_base"
    ):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        self.encoding = tiktoken.get_encoding(encoding_name)
        
        logger.info(f"Initialized chunking strategy: size={self.chunk_size}, overlap={self.chunk_overlap}")
    
    def chunk_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Chunk text into overlapping segments
        
        Args:
            text: Input text to chunk
            metadata: Optional metadata to attach to each chunk
        
        Returns:
            List of chunk dictionaries
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for chunking")
            return []
        
        # Split into paragraphs first (better semantic boundaries)
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_chunk_tokens = []
        current_chunk_text = []
        
        for para in paragraphs:
            para_tokens = self.encoding.encode(para)
            
            # If single paragraph exceeds chunk size, split it
            if len(para_tokens) > self.chunk_size:
                # Save current chunk if it exists
                if current_chunk_tokens:
                    chunks.append(self._create_chunk(current_chunk_text, current_chunk_tokens, metadata))
                    current_chunk_tokens = []
                    current_chunk_text = []
                
                # Split large paragraph
                sub_chunks = self._split_large_paragraph(para, para_tokens)
                chunks.extend(sub_chunks)
                continue
            
            # Check if adding this paragraph exceeds chunk size
            if len(current_chunk_tokens) + len(para_tokens) > self.chunk_size:
                # Save current chunk
                chunks.append(self._create_chunk(current_chunk_text, current_chunk_tokens, metadata))
                
                # Start new chunk with overlap
                overlap_tokens = current_chunk_tokens[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                overlap_text = self.encoding.decode(overlap_tokens) if overlap_tokens else ""
                
                current_chunk_tokens = overlap_tokens + para_tokens
                current_chunk_text = [overlap_text, para] if overlap_text else [para]
            else:
                # Add to current chunk
                current_chunk_tokens.extend(para_tokens)
                current_chunk_text.append(para)
        
        # Add final chunk
        if current_chunk_tokens:
            chunks.append(self._create_chunk(current_chunk_text, current_chunk_tokens, metadata))
        
        # Add chunk metadata
        for i, chunk in enumerate(chunks):
            chunk['chunk_index'] = i
            chunk['total_chunks'] = len(chunks)
        
        logger.info(f"Created {len(chunks)} chunks from {len(text)} characters")
        return chunks
    
    def _create_chunk(
        self,
        text_parts: List[str],
        tokens: List[int],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a chunk dictionary"""
        chunk_text = "\n\n".join(text_parts)
        
        chunk = {
            'text': chunk_text,
            'token_count': len(tokens),
            'char_count': len(chunk_text),
        }
        
        if metadata:
            chunk['metadata'] = metadata
        
        return chunk
    
    def _split_large_paragraph(
        self,
        paragraph: str,
        tokens: List[int]
    ) -> List[Dict[str, Any]]:
        """Split a paragraph that's larger than chunk size"""
        chunks = []
        sentences = self._split_into_sentences(paragraph)
        
        current_chunk_tokens = []
        current_chunk_sentences = []
        
        for sentence in sentences:
            sentence_tokens = self.encoding.encode(sentence)
            
            if len(current_chunk_tokens) + len(sentence_tokens) > self.chunk_size:
                if current_chunk_tokens:
                    chunks.append(self._create_chunk(current_chunk_sentences, current_chunk_tokens, None))
                    
                    # Start new chunk with overlap
                    overlap_tokens = current_chunk_tokens[-self.chunk_overlap:]
                    overlap_text = self.encoding.decode(overlap_tokens)
                    
                    current_chunk_tokens = overlap_tokens + sentence_tokens
                    current_chunk_sentences = [overlap_text, sentence]
                else:
                    # Single sentence is too large, force split by tokens
                    token_chunks = [
                        sentence_tokens[i:i + self.chunk_size]
                        for i in range(0, len(sentence_tokens), self.chunk_size - self.chunk_overlap)
                    ]
                    for token_chunk in token_chunks:
                        text = self.encoding.decode(token_chunk)
                        chunks.append(self._create_chunk([text], token_chunk, None))
                    current_chunk_tokens = []
                    current_chunk_sentences = []
            else:
                current_chunk_tokens.extend(sentence_tokens)
                current_chunk_sentences.append(sentence)
        
        if current_chunk_tokens:
            chunks.append(self._create_chunk(current_chunk_sentences, current_chunk_tokens, None))
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        import re
        # Simple sentence splitting (can be improved with proper NLP)
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
