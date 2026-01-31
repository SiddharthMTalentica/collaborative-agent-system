# Task 6.1: Test Data Generation

**Epic:** Testing & QA  
**Priority:** High  
**Estimated Time:** 2 days  
**Dependencies:** Task 1.1  

---

## Objective
Generate 100+ test documents across multiple formats (PDF, Word, TXT, PPTX, Images) with realistic support & incident content for testing the RAG pipeline and entire system.

---

## Tasks

### 6.1.1 Test Data Generator Script Setup
**Time:** 2 hours

**Create `scripts/generate_test_documents.py`:**
```python
"""
Generate test documents for agent system testing
Creates 100+ documents across multiple formats with realistic content
"""

import random
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict

# Document generation libraries
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from docx import Document
from docx.shared import Inches, Pt
from pptx import Presentation
from pptx.util import Inches as PptxInches
from PIL import Image, ImageDraw, ImageFont
from faker import Faker

# Initialize Faker for realistic content
fake = Faker()

class TestDocumentGenerator:
    """Generate test documents for agent system"""
    
    def __init__(self, output_dir: str = "test_data"):
        self.output_dir = Path(output_dir)
        self.setup_directories()
        
        # Content templates
        self.incident_types = [
            "Database Connection Timeout",
            "API Gateway Down",
            "Payment Service Failure",
            "Authentication Service Error",
            "Dashboard Not Loading",
            "High CPU Usage Alert",
            "Memory Leak Detected",
            "Network Connectivity Issues",
            "SSL Certificate Expiring",
            "Disk Space Critical"
        ]
        
        self.service_names = [
            "Payment Gateway",
            "User Authentication",
            "Order Management",
            "Inventory System",
            "Analytics Dashboard",
            "Notification Service",
            "Search Engine",
            "File Storage",
            "Email Service",
            "Cache Layer"
        ]
        
        self.error_codes = [
            "E5001", "E5002", "E5003", "E5004", "E5005",
            "DB001", "API500", "AUTH403", "NET404", "MEM999"
        ]
    
    def setup_directories(self) -> None:
        """Create output directories"""
        for subdir in ['pdfs', 'word', 'text', 'pptx', 'images']:
            (self.output_dir / subdir).mkdir(parents=True, exist_ok=True)
    
    def generate_all(self, counts: Dict[str, int] = None) -> None:
        """Generate all test documents"""
        if counts is None:
            counts = {
                'pdf': 30,
                'word': 25,
                'text': 20,
                'pptx': 15,
                'images': 10
            }
        
        print(f"🚀 Starting test document generation...")
        print(f"📁 Output directory: {self.output_dir}")
        print()
        
        # Generate each type
        print(f"📄 Generating {counts['pdf']} PDF documents...")
        self.generate_pdfs(counts['pdf'])
        
        print(f"📝 Generating {counts['word']} Word documents...")
        self.generate_word_docs(counts['word'])
        
        print(f"📋 Generating {counts['text']} Text documents...")
        self.generate_text_docs(counts['text'])
        
        print(f"📊 Generating {counts['pptx']} PowerPoint presentations...")
        self.generate_pptx_docs(counts['pptx'])
        
        print(f"🖼️  Generating {counts['images']} Image documents...")
        self.generate_images(counts['images'])
        
        total = sum(counts.values())
        print()
        print(f"✅ Generated {total} test documents successfully!")
        print(f"📂 Location: {self.output_dir.absolute()}")
    
    def generate_pdfs(self, count: int) -> None:
        """Generate PDF incident reports"""
        for i in range(count):
            filename = self.output_dir / 'pdfs' / f"incident_report_{i:03d}.pdf"
            c = canvas.Canvas(str(filename), pagesize=letter)
            
            # Document metadata
            incident_type = random.choice(self.incident_types)
            service = random.choice(self.service_names)
            error_code = random.choice(self.error_codes)
            severity = random.choice(['Low', 'Medium', 'High', 'Critical'])
            date = fake.date_between(start_date='-1y', end_date='today')
            
            # Generate 5-6 pages
            pages = random.randint(5, 6)
            
            for page_num in range(pages):
                # Header
                c.setFont("Helvetica-Bold", 16)
                c.drawString(1*inch, 10*inch, f"Incident Report #{i:03d}")
                
                c.setFont("Helvetica", 12)
                c.drawString(1*inch, 9.5*inch, f"Page {page_num + 1} of {pages}")
                
                if page_num == 0:
                    # First page - Summary
                    y_pos = 9*inch
                    c.setFont("Helvetica-Bold", 12)
                    c.drawString(1*inch, y_pos, "Incident Summary")
                    
                    y_pos -= 0.3*inch
                    c.setFont("Helvetica", 10)
                    c.drawString(1*inch, y_pos, f"Date: {date}")
                    y_pos -= 0.2*inch
                    c.drawString(1*inch, y_pos, f"Incident Type: {incident_type}")
                    y_pos -= 0.2*inch
                    c.drawString(1*inch, y_pos, f"Affected Service: {service}")
                    y_pos -= 0.2*inch
                    c.drawString(1*inch, y_pos, f"Severity: {severity}")
                    y_pos -= 0.2*inch
                    c.drawString(1*inch, y_pos, f"Error Code: {error_code}")
                    
                    y_pos -= 0.5*inch
                    c.setFont("Helvetica-Bold", 12)
                    c.drawString(1*inch, y_pos, "Description")
                    
                    y_pos -= 0.3*inch
                    c.setFont("Helvetica", 10)
                    
                    # Add paragraphs
                    for _ in range(5):
                        paragraph = fake.paragraph(nb_sentences=random.randint(3, 5))
                        words = paragraph.split()
                        line = ""
                        
                        for word in words:
                            if len(line + word) < 80:
                                line += word + " "
                            else:
                                c.drawString(1*inch, y_pos, line)
                                y_pos -= 0.15*inch
                                line = word + " "
                                if y_pos < 1*inch:
                                    break
                        
                        if line and y_pos > 1*inch:
                            c.drawString(1*inch, y_pos, line)
                            y_pos -= 0.25*inch
                
                elif page_num == pages - 1:
                    # Last page - Resolution
                    y_pos = 9*inch
                    c.setFont("Helvetica-Bold", 12)
                    c.drawString(1*inch, y_pos, "Resolution")
                    
                    y_pos -= 0.3*inch
                    c.setFont("Helvetica", 10)
                    
                    resolutions = [
                        f"Restarted {service} with --safe-mode flag",
                        f"Increased connection pool size from 10 to 50",
                        f"Applied hotfix patch version 2.3.1",
                        f"Scaled up service instances from 3 to 8",
                        f"Cleared cache and redeployed application",
                        f"Updated database indexes for better performance"
                    ]
                    
                    resolution = random.choice(resolutions)
                    c.drawString(1*inch, y_pos, resolution)
                    
                    y_pos -= 0.4*inch
                    c.setFont("Helvetica-Bold", 12)
                    c.drawString(1*inch, y_pos, "Outcome")
                    
                    y_pos -= 0.3*inch
                    c.setFont("Helvetica", 10)
                    c.drawString(1*inch, y_pos, "Incident resolved successfully")
                    y_pos -= 0.2*inch
                    c.drawString(1*inch, y_pos, f"Downtime: {random.randint(5, 120)} minutes")
                    
                else:
                    # Middle pages - Detailed logs
                    y_pos = 9*inch
                    c.setFont("Helvetica-Bold", 12)
                    c.drawString(1*inch, y_pos, f"Technical Details - Section {page_num}")
                    
                    y_pos -= 0.3*inch
                    c.setFont("Helvetica", 10)
                    
                    for _ in range(random.randint(15, 20)):
                        log_line = f"[{fake.time()}] {fake.sentence()}"
                        c.drawString(1*inch, y_pos, log_line[:90])
                        y_pos -= 0.15*inch
                        if y_pos < 1*inch:
                            break
                
                c.showPage()
            
            c.save()
    
    def generate_word_docs(self, count: int) -> None:
        """Generate Word troubleshooting guides"""
        for i in range(count):
            filename = self.output_dir / 'word' / f"guide_{i:03d}.docx"
            doc = Document()
            
            # Title
            service = random.choice(self.service_names)
            doc.add_heading(f'{service} Troubleshooting Guide', 0)
            
            # Add metadata
            doc.add_paragraph(f'Document ID: GUIDE-{i:03d}')
            doc.add_paragraph(f'Last Updated: {fake.date_this_year()}')
            doc.add_paragraph(f'Version: {random.randint(1,5)}.{random.randint(0,9)}')
            
            # Generate 8-12 sections
            sections = random.randint(8, 12)
            for section in range(sections):
                doc.add_heading(f'{section + 1}. {fake.catch_phrase()}', level=2)
                
                # Add paragraphs
                for _ in range(random.randint(3, 5)):
                    doc.add_paragraph(fake.paragraph(nb_sentences=random.randint(4, 7)))
                
                # Add table occasionally
                if random.random() > 0.6:
                    table = doc.add_table(rows=random.randint(3, 6), cols=3)
                    table.style = 'Light Grid Accent 1'
                    
                    # Header row
                    header_cells = table.rows[0].cells
                    header_cells[0].text = 'Parameter'
                    header_cells[1].text = 'Value'
                    header_cells[2].text = 'Description'
                    
                    # Data rows
                    for row in table.rows[1:]:
                        row.cells[0].text = fake.word().upper()
                        row.cells[1].text = str(random.randint(1, 100))
                        row.cells[2].text = fake.sentence()
                
                # Add code block occasionally
                if random.random() > 0.7:
                    code_block = doc.add_paragraph()
                    code_block.style = 'No Spacing'
                    code_block.add_run('$ ').bold = True
                    code_block.add_run(f'systemctl restart {service.lower().replace(" ", "-")}')
            
            doc.save(str(filename))
    
    def generate_text_docs(self, count: int) -> None:
        """Generate plain text runbooks"""
        for i in range(count):
            filename = self.output_dir / 'text' / f"runbook_{i:03d}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                service = random.choice(self.service_names)
                f.write(f"Runbook: {service} Operations\n")
                f.write(f"{'='*60}\n\n")
                f.write(f"Document ID: RB-{i:03d}\n")
                f.write(f"Author: {fake.name()}\n")
                f.write(f"Last Updated: {fake.date_this_year()}\n\n")
                
                sections = random.randint(5, 8)
                for section in range(sections):
                    f.write(f"\n## {fake.bs().title()}\n\n")
                    
                    paragraphs = random.randint(4, 6)
                    for _ in range(paragraphs):
                        f.write(fake.paragraph(nb_sentences=random.randint(4, 6)) + "\n\n")
                    
                    # Add command examples
                    if random.random() > 0.5:
                        f.write("Example commands:\n")
                        commands = [
                            f"docker ps -a | grep {service.lower()}",
                            f"kubectl get pods -l app={service.lower()}",
                            f"systemctl status {service.lower()}",
                            f"tail -f /var/log/{service.lower()}.log"
                        ]
                        f.write("```\n")
                        f.write(random.choice(commands) + "\n")
                        f.write("```\n\n")
    
    def generate_pptx_docs(self, count: int) -> None:
        """Generate PowerPoint presentations"""
        for i in range(count):
            filename = self.output_dir / 'pptx' / f"presentation_{i:03d}.pptx"
            prs = Presentation()
            prs.slide_width = PptxInches(10)
            prs.slide_height = PptxInches(7.5)
            
            # Title slide
            title_slide_layout = prs.slide_layouts[0]
            slide = prs.slides.add_slide(title_slide_layout)
            title = slide.shapes.title
            subtitle = slide.placeholders[1]
            
            service = random.choice(self.service_names)
            title.text = f"{service} System Overview"
            subtitle.text = f"Presentation {i:03d}\n{fake.date_this_year()}"
            
            # Content slides (10-15)
            for slide_num in range(random.randint(10, 15)):
                bullet_slide_layout = prs.slide_layouts[1]
                slide = prs.slides.add_slide(bullet_slide_layout)
                
                shapes = slide.shapes
                title_shape = shapes.title
                body_shape = shapes.placeholders[1]
                
                title_shape.text = f"Section {slide_num + 1}: {fake.catch_phrase()}"
                
                tf = body_shape.text_frame
                for _ in range(random.randint(3, 6)):
                    p = tf.add_paragraph()
                    p.text = fake.sentence()
                    p.level = 0
                    
                    if random.random() > 0.5:
                        for _ in range(random.randint(2, 3)):
                            p = tf.add_paragraph()
                            p.text = fake.sentence()
                            p.level = 1
            
            prs.save(str(filename))
    
    def generate_images(self, count: int) -> None:
        """Generate images with text (for OCR testing)"""
        for i in range(count):
            filename = self.output_dir / 'images' / f"diagram_{i:03d}.png"
            
            # Create image
            img = Image.new('RGB', (800, 600), color='white')
            draw = ImageDraw.Draw(img)
            
            try:
                font = ImageFont.truetype("arial.ttf", 20)
                title_font = ImageFont.truetype("arial.ttf", 30)
            except:
                font = ImageFont.load_default()
                title_font = ImageFont.load_default()
            
            # Title
            service = random.choice(self.service_names)
            draw.text((50, 30), f"{service} Architecture", fill='black', font=title_font)
            
            # Draw boxes and text
            y_pos = 100
            for _ in range(5):
                # Draw box
                draw.rectangle([50, y_pos, 350, y_pos + 60], outline='black', width=2)
                
                # Add text
                component = fake.catch_phrase()
                draw.text((60, y_pos + 20), component[:30], fill='black', font=font)
                
                y_pos += 90
            
            # Add some technical text
            y_pos = 100
            x_pos = 400
            draw.text((x_pos, y_pos), "Key Features:", fill='black', font=title_font)
            y_pos += 50
            
            for _ in range(5):
                feature = fake.bs()
                draw.text((x_pos, y_pos), f"• {feature[:25]}", fill='black', font=font)
                y_pos += 30
            
            img.save(filename)


def main():
    """Main function to generate all test documents"""
    generator = TestDocumentGenerator()
    
    # Generate default set: 100+ documents
    generator.generate_all({
        'pdf': 30,
        'word': 25,
        'text': 20,
        'pptx': 15,
        'images': 10
    })
    
    print("\n📊 Document Statistics:")
    print(f"   Total Documents: 100")
    print(f"   Total Storage: ~50-100 MB")
    print(f"   Average pages per document: 5-6")
    print("\n🎯 Ready for RAG pipeline testing!")


if __name__ == "__main__":
    main()
```

**Run the script:**
```bash
python scripts/generate_test_documents.py
```

**Acceptance Criteria:**
- [ ] 100+ documents generated
- [ ] PDF documents have 5-6 pages each
- [ ] Word documents contain tables
- [ ] Text files have realistic runbook content
- [ ] PowerPoint files have multiple slides
- [ ] Images contain text for OCR testing
- [ ] All files saved in correct directories

---

### 6.1.2 Document Indexing Script
**Time:** 4 hours

**Create `scripts/index_test_documents.py`:**
```python
"""
Index all test documents into the vector store
"""

import asyncio
from pathlib import Path
from typing import List
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from components.rag.document_processor import DocumentProcessor
from components.rag.chunking import ChunkingStrategy
from services.embedding_service import EmbeddingService
from database import SessionLocal
from database.models import Document as DocumentModel
from utils.logging_config import get_logger
import chromadb

logger = get_logger(__name__)

class DocumentIndexer:
    """Index documents into vector store"""
    
    def __init__(self):
        self.processor = DocumentProcessor()
        self.chunker = ChunkingStrategy()
        self.embedder = EmbeddingService()
        self.chroma_client = chromadb.HttpClient(host="localhost", port=8001)
        self.collection = self.chroma_client.get_or_create_collection(
            name="document_chunks",
            metadata={"hnsw:space": "cosine"}
        )
    
    async def index_all_documents(self, test_data_dir: str = "test_data"):
        """Index all documents in test_data directory"""
        test_data_path = Path(test_data_dir)
        
        # Find all supported documents
        documents = []
        for ext in ['.pdf', '.docx', '.txt', '.pptx', '.png', '.jpg']:
            documents.extend(list(test_data_path.rglob(f"*{ext}")))
        
        print(f"📁 Found {len(documents)} documents to index")
        
        indexed_count = 0
        failed_count = 0
        
        for doc_path in documents:
            try:
                await self.index_document(str(doc_path))
                indexed_count += 1
                print(f"✅ Indexed: {doc_path.name} ({indexed_count}/{len(documents)})")
            except Exception as e:
                failed_count += 1
                print(f"❌ Failed: {doc_path.name} - {str(e)}")
        
        print(f"\n📊 Indexing complete:")
        print(f"   ✅ Success: {indexed_count}")
        print(f"   ❌ Failed: {failed_count}")
    
    async def index_document(self, file_path: str):
        """Index a single document"""
        # Process document
        doc_data = self.processor.process_document(file_path)
        
        # Chunk text
        chunks = self.chunker.chunk_text(
            doc_data['text'],
            metadata={
                'filename': doc_data['filename'],
                'file_type': doc_data['file_type'],
                'file_hash': doc_data['file_hash']
            }
        )
        
        # Generate embeddings
        chunk_texts = [chunk['text'] for chunk in chunks]
        embeddings = self.embedder.generate_embeddings_batch(chunk_texts)
        
        # Store in vector database
        ids = [f"{doc_data['file_hash']}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                'document_id': doc_data['file_hash'],
                'document_title': doc_data['filename'],
                'chunk_index': chunk['chunk_index'],
                'total_chunks': chunk['total_chunks'],
                'file_type': doc_data['file_type']
            }
            for chunk in chunks
        ]
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunk_texts,
            metadatas=metadatas
        )
        
        # Store metadata in PostgreSQL
        db = SessionLocal()
        try:
            doc_record = DocumentModel(
                title=doc_data['filename'],
                filename=doc_data['filename'],
                file_type=doc_data['file_type'],
                file_size_bytes=doc_data['file_size_bytes'],
                file_hash=doc_data['file_hash'],
                status='indexed',
                total_chunks=len(chunks),
                uploaded_by='system'
            )
            db.add(doc_record)
            db.commit()
        finally:
            db.close()


async def main():
    """Main function"""
    indexer = DocumentIndexer()
    await indexer.index_all_documents()


if __name__ == "__main__":
    asyncio.run(main())
```

**Run indexing:**
```bash
python scripts/index_test_documents.py
```

**Acceptance Criteria:**
- [ ] All documents processed
- [ ] Text extracted from all formats
- [ ] Documents chunked with overlap
- [ ] Embeddings generated for all chunks
- [ ] Chunks stored in vector database
- [ ] Metadata stored in PostgreSQL

---

## Deliverables

1. ✅ 30 PDF documents (5-6 pages each)
2. ✅ 25 Word documents with tables
3. ✅ 20 Text runbooks
4. ✅ 15 PowerPoint presentations
5. ✅ 10 Images with text (OCR)
6. ✅ All documents indexed in vector store
7. ✅ Metadata stored in database

---

## Verification

```bash
# 1. Check generated documents
ls -lh test_data/pdfs/ | wc -l     # Should show 30
ls -lh test_data/word/ | wc -l     # Should show 25
ls -lh test_data/text/ | wc -l     # Should show 20
ls -lh test_data/pptx/ | wc -l     # Should show 15
ls -lh test_data/images/ | wc -l   # Should show 10

# 2. Check total storage
du -sh test_data/

# 3. Verify indexing
python -c "
import chromadb
client = chromadb.HttpClient(host='localhost', port=8001)
collection = client.get_collection('document_chunks')
print(f'Total chunks indexed: {collection.count()}')
"

# 4. Query PostgreSQL
psql -U user -d agentdb -c "SELECT COUNT(*) FROM documents WHERE status='indexed';"
```

---

## References

- **Document:** 05_Testing_QA_Strategy.md (Section 3)
- **Document:** 02_Technical_Architecture_Document.md (Section 5.1)
