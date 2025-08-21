"""
Lector de PDF con extracción de texto y layout
"""

import fitz  # PyMuPDF
import pdfplumber
from typing import Iterator, Dict, Any, List, Tuple
from dataclasses import dataclass
from PIL import Image
import io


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
    """Iterador para procesar páginas de PDF"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.doc = None
        self.plumber_pdf = None
        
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
        """Procesa una página individual"""
        fitz_page = self.doc[page_num]
        plumber_page = self.plumber_pdf.pages[page_num]
        
        # Extraer texto básico
        text = fitz_page.get_text()
        
        # Extraer spans con formato
        spans = self._extract_text_layout(fitz_page, page_num)
        
        # Obtener bbox de la página
        bbox = fitz_page.rect
        
        # Generar imagen si es necesaria (para OCR posterior)
        pix = fitz_page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x scale
        img_data = pix.tobytes("png")
        image = Image.open(io.BytesIO(img_data))
        
        return PageContent(
            page_num=page_num + 1,  # 1-indexed
            text=text,
            spans=spans,
            bbox=(bbox.x0, bbox.y0, bbox.x1, bbox.y1),
            image=image
        )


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