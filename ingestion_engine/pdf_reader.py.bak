"""
Lector de PDF con extracción de texto y layout
"""

import fitz  # PyMuPDF
import pdfplumber
from typing import Iterator, Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from PIL import Image
import io
import logging

from .ocr import IntelligentOCRProcessor, needs_ocr

logger = logging.getLogger(__name__)


@dataclass
class TextSpan:
    """Span de texto con información de formato"""
    text: str
    font: str
    size: float
    bbox: Tuple[float, float, float, float]  # x0, y0, x1, y1
    page: int


@dataclass
class PageContent:
    """Contenido de una página del PDF"""
    page_num: int
    text: str
    spans: List[TextSpan]
    bbox: Tuple[float, float, float, float]
    image: Optional[Image.Image] = None


class PDFPageIterator:
    """Iterador para procesar páginas de PDF con OCR inteligente"""
    
    def __init__(self, file_path: str, enable_intelligent_ocr: bool = True):
        self.file_path = file_path
        self.doc = None
        self.plumber_pdf = None
        self.enable_intelligent_ocr = enable_intelligent_ocr
        self.ocr_processor = IntelligentOCRProcessor() if enable_intelligent_ocr else None
        
    def __enter__(self):
        self.doc = fitz.open(self.file_path)
        self.plumber_pdf = pdfplumber.open(self.file_path)
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.doc:
            self.doc.close()
        if self.plumber_pdf:
            self.plumber_pdf.close()
    
    def __iter__(self) -> Iterator[PageContent]:
        """Itera sobre todas las páginas del PDF"""
        for page_num in range(len(self.doc)):
            yield self._process_page(page_num)
    
    def get_page(self, page_num: int) -> PageContent:
        """Obtiene una página específica"""
        return self._process_page(page_num)
    
    def _process_page(self, page_num: int) -> PageContent:
        """Procesa una página individual con OCR inteligente si es necesario"""
        fitz_page = self.doc[page_num]
        plumber_page = self.plumber_pdf.pages[page_num]
        
        # Extraer texto básico
        text = fitz_page.get_text()
        
        # Extraer spans con formato
        spans = self._extract_text_layout(fitz_page, page_num)
        
        # Obtener bbox de la página
        bbox = fitz_page.rect
        
        # Generar imagen
        pix = fitz_page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x scale
        img_data = pix.tobytes("png")
        image = Image.open(io.BytesIO(img_data))
        
        # Determinar si necesita OCR y aplicar OCR inteligente si es necesario
        if self.enable_intelligent_ocr and needs_ocr(text):
            try:
                logger.debug(f"Page {page_num + 1} needs OCR, applying intelligent processing")
                # For individual page, we create a single-page list
                ocr_result = self.ocr_processor.process_document(
                    self.file_path, [image], 
                    additional_context={'page_number': page_num + 1, 'single_page': True}
                )
                
                if ocr_result['success'] and ocr_result['ocr_results']:
                    ocr_text = ocr_result['ocr_results'].get('1', '')
                    if ocr_text.strip():
                        text = ocr_text
                        logger.info(f"Enhanced page {page_num + 1} text with OCR")
            except Exception as e:
                logger.warning(f"OCR processing failed for page {page_num + 1}: {e}")
        
        return PageContent(
            page_num=page_num + 1,  # 1-indexed
            text=text,
            spans=spans,
            bbox=(bbox.x0, bbox.y0, bbox.x1, bbox.y1),
            image=image
        )
    
    def process_full_document_with_ocr(self) -> Dict[str, Any]:
        """Procesa todo el documento con OCR inteligente si es necesario"""
        if not self.enable_intelligent_ocr:
            return {'success': False, 'message': 'Intelligent OCR not enabled'}
        
        try:
            # Extract all page images
            page_images = []
            for page_num in range(len(self.doc)):
                fitz_page = self.doc[page_num]
                pix = fitz_page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                page_images.append(image)
            
            # Process with intelligent OCR
            return self.ocr_processor.process_document(
                self.file_path, page_images, 
                additional_context={'full_document': True}
            )
        
        except Exception as e:
            logger.error(f"Error in full document OCR processing: {e}")
            return {'success': False, 'error': str(e)}


def extract_text_layout(page: fitz.Page, page_num: int) -> List[TextSpan]:
    """Extrae layout de texto con información de formato"""
    spans = []
    
    blocks = page.get_text("dict")
    
    for block in blocks.get("blocks", []):
        if "lines" not in block:
            continue
            
        for line in block["lines"]:
            for span in line.get("spans", []):
                text_span = TextSpan(
                    text=span["text"],
                    font=span["font"],
                    size=span["size"],
                    bbox=(span["bbox"][0], span["bbox"][1], 
                         span["bbox"][2], span["bbox"][3]),
                    page=page_num + 1
                )
                spans.append(text_span)
    
    return spans


def _extract_text_layout(self, page: fitz.Page, page_num: int) -> List[TextSpan]:
    """Método helper para extraer layout"""
    return extract_text_layout(page, page_num)