"""
PDT Ingestion Engine

Sistema de ingesta de Planes de Desarrollo Territorial (PDT) que convierte
documentos PDF/DOCX/imagen a texto estructurado con conservación de jerarquías.
"""

__version__ = "1.0.0"

from .models import DocumentEnvelope, SectionBlock, TableArtifact

__all__ = ["DocumentEnvelope", "SectionBlock", "TableArtifact"]