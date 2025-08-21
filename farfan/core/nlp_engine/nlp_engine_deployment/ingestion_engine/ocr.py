"""
Motor de OCR con preprocesamiento OpenCV
"""

import cv2
import numpy as np
import pytesseract
from PIL import Image
from typing import Optional
import re


def needs_ocr(page_text: str, min_text_threshold: int = 50) -> bool:
    """
    Determina si una página necesita OCR basado en heurística de cobertura de texto
    
    Args:
        page_text: Texto extraído directamente del PDF
        min_text_threshold: Mínimo de caracteres para considerar que no necesita OCR
    
    Returns:
        True si necesita OCR, False si el texto directo es suficiente
    """
    if not page_text or len(page_text.strip()) < min_text_threshold:
        return True
    
    # Verificar si el texto tiene caracteres extraños (indicador de mal parsing)
    weird_chars = len(re.findall(r'[^\w\s\-.,;:()\[\]{}"]', page_text))
    total_chars = len(page_text)
    
    if total_chars > 0 and weird_chars / total_chars > 0.3:
        return True
        
    return False


def preprocess_image(image: Image.Image) -> np.ndarray:
    """
    Preprocesa imagen para mejorar OCR
    
    Args:
        image: Imagen PIL
    
    Returns:
        Imagen numpy array preprocesada
    """
    # Convertir a numpy array
    img_array = np.array(image)
    
    # Convertir a escala de grises si es necesario
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array
    
    # Deskew (corrección de inclinación)
    coords = np.column_stack(np.where(gray > 0))
    if len(coords) > 0:
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
            
        if abs(angle) > 0.5:  # Solo corregir si hay inclinación significativa
            (h, w) = gray.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            gray = cv2.warpAffine(gray, M, (w, h), 
                                 flags=cv2.INTER_CUBIC, 
                                 borderMode=cv2.BORDER_REPLICATE)
    
    # Binarización adaptativa
    binary = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )
    
    # Denoising
    denoised = cv2.medianBlur(binary, 3)
    
    return denoised


def run_ocr(image: Image.Image, lang: str = "spa") -> str:
    """
    Ejecuta OCR en una imagen preprocesada
    
    Args:
        image: Imagen PIL
        lang: Idioma para Tesseract
    
    Returns:
        Texto extraído por OCR
    """
    try:
        # Preprocesar imagen
        preprocessed = preprocess_image(image)
        
        # Configurar Tesseract
        config = f'--oem 3 --psm 1 -l {lang}'
        
        # Ejecutar OCR
        text = pytesseract.image_to_string(preprocessed, config=config)
        
        # Limpieza básica
        text = text.strip()
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # Reducir saltos múltiples
        
        return text
        
    except Exception as e:
        print(f"Error en OCR: {e}")
        return ""


def get_ocr_confidence(image: Image.Image, lang: str = "spa") -> float:
    """
    Obtiene score de confianza del OCR
    
    Args:
        image: Imagen PIL
        lang: Idioma para Tesseract
    
    Returns:
        Score de confianza (0.0 a 1.0)
    """
    try:
        preprocessed = preprocess_image(image)
        config = f'--oem 3 --psm 1 -l {lang}'
        
        # Obtener datos detallados de OCR
        data = pytesseract.image_to_data(preprocessed, config=config, output_type=pytesseract.Output.DICT)
        
        confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
        
        if not confidences:
            return 0.0
            
        return sum(confidences) / (len(confidences) * 100.0)
        
    except Exception as e:
        print(f"Error obteniendo confianza OCR: {e}")
        return 0.0