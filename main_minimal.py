"""
Minimal Fallback Version of F.A.R.F.A.N PDT Ingestion System
Essential functionality without external dependencies for degraded operation
"""

import os
import json
import hashlib
import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path

# Configure basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import the optional decorator from our recovery system
try:
    from farfan.utils.recovery import optional, create_checkpoint
    RECOVERY_AVAILABLE = True
except ImportError:
    RECOVERY_AVAILABLE = False
    # Fallback optional decorator
    def optional(func=None, *, log_errors=True, default_return=None, critical=False):
        def decorator(f):
            def wrapper(*args, **kwargs):
                try:
                    return f(*args, **kwargs)
                except Exception as e:
                    if log_errors:
                        logger.warning(f"Non-critical function '{f.__name__}' failed: {str(e)}")
                    if critical:
                        raise e
                    return default_return
            return wrapper
        return decorator if func is None else decorator(func)


class MinimalPDTProcessor:
    """
    Minimal PDT processor with essential functionality only
    No external cloud dependencies, OCR, or advanced processing
    """
    
    def __init__(self, output_dir: str = "./minimal_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        logger.info(f"Minimal PDT Processor initialized. Output: {self.output_dir}")
    
    def process_document(self, file_path: str, document_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a document with minimal functionality
        
        Args:
            file_path: Path to the document file
            document_id: Optional document ID, generated if not provided
            
        Returns:
            Processing result dictionary
        """
        start_time = time.time()
        
        try:
            # Generate document ID if not provided
            if document_id is None:
                document_id = self._generate_document_id(file_path)
            
            # Validate file exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Document file not found: {file_path}")
            
            # Basic file info extraction
            file_info = self._extract_file_info(file_path)
            
            # Basic text extraction (file extension based)
            text_content = self._extract_text_minimal(file_path)
            
            # Basic metadata extraction
            metadata = self._extract_minimal_metadata(text_content, file_info)
            
            # Basic validation
            validation_result = self._validate_content_minimal(text_content)
            
            # Create output package
            package = {
                'document_id': document_id,
                'file_path': file_path,
                'processing_timestamp': datetime.now().isoformat(),
                'processing_time_seconds': time.time() - start_time,
                'file_info': file_info,
                'text_content': text_content,
                'metadata': metadata,
                'validation': validation_result,
                'processor_version': 'minimal-1.0',
                'degraded_mode': True
            }
            
            # Save package to local storage
            output_file = self.output_dir / f"{document_id}_package.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(package, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Document processed successfully: {document_id}")
            
            # Create checkpoint if recovery system is available
            if RECOVERY_AVAILABLE:
                create_checkpoint("minimal_processing")
            
            return {
                'status': 'success',
                'document_id': document_id,
                'output_file': str(output_file),
                'processing_time': time.time() - start_time,
                'degraded_mode': True
            }
            
        except Exception as e:
            logger.error(f"Failed to process document {file_path}: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time,
                'degraded_mode': True
            }
    
    def _generate_document_id(self, file_path: str) -> str:
        """Generate a unique document ID based on file path and timestamp"""
        file_name = os.path.basename(file_path)
        timestamp = str(int(time.time()))
        content = f"{file_name}_{timestamp}"
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def _extract_file_info(self, file_path: str) -> Dict[str, Any]:
        """Extract basic file information"""
        stat_info = os.stat(file_path)
        return {
            'file_name': os.path.basename(file_path),
            'file_size_bytes': stat_info.st_size,
            'file_size_mb': round(stat_info.st_size / (1024 * 1024), 2),
            'modified_time': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
            'file_extension': os.path.splitext(file_path)[1].lower()
        }
    
    @optional(log_errors=True, default_return="")
    def _extract_text_minimal(self, file_path: str) -> str:
        """
        Basic text extraction without external dependencies
        Only supports basic text files
        """
        file_extension = os.path.splitext(file_path)[1].lower()
        
        if file_extension in ['.txt', '.md', '.json', '.py', '.yaml', '.yml']:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        elif file_extension == '.pdf':
            logger.warning("PDF processing not available in minimal mode")
            return "[PDF content - processing not available in minimal mode]"
        else:
            logger.warning(f"Unsupported file type in minimal mode: {file_extension}")
            return f"[{file_extension} content - processing not available in minimal mode]"
    
    @optional(log_errors=True, default_return={})
    def _extract_minimal_metadata(self, text_content: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic metadata from text content"""
        metadata = {
            'character_count': len(text_content),
            'word_count': len(text_content.split()) if text_content else 0,
            'line_count': text_content.count('\n') + 1 if text_content else 0,
            'file_type': file_info['file_extension'],
            'extraction_method': 'minimal_text_reader'
        }
        
        # Basic content analysis
        if text_content:
            # Look for common PDT indicators
            pdt_indicators = [
                'plan de desarrollo', 'territorial', 'municipal',
                'departamental', 'diagnóstico', 'estratégico'
            ]
            
            found_indicators = []
            text_lower = text_content.lower()
            for indicator in pdt_indicators:
                if indicator in text_lower:
                    found_indicators.append(indicator)
            
            metadata['pdt_indicators'] = found_indicators
            metadata['likely_pdt'] = len(found_indicators) >= 2
        
        return metadata
    
    @optional(log_errors=True, default_return={'valid': True, 'issues': []})
    def _validate_content_minimal(self, text_content: str) -> Dict[str, Any]:
        """Basic content validation"""
        issues = []
        
        if not text_content or len(text_content.strip()) == 0:
            issues.append("Empty content")
        
        if len(text_content) < 100:
            issues.append("Content too short (less than 100 characters)")
        
        # Check for basic encoding issues
        try:
            text_content.encode('utf-8')
        except UnicodeEncodeError:
            issues.append("Text encoding issues detected")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'character_count': len(text_content),
            'validation_method': 'minimal_validator'
        }


class MinimalWebServer:
    """
    Minimal web interface for document processing
    Uses only standard library - no FastAPI or external dependencies
    """
    
    def __init__(self, processor: MinimalPDTProcessor, port: int = 8080):
        self.processor = processor
        self.port = port
    
    def start_server(self):
        """Start minimal HTTP server"""
        try:
            from http.server import HTTPServer, BaseHTTPRequestHandler
            import urllib.parse
            
            class MinimalRequestHandler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if self.path == '/health':
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.end_headers()
                        response = {'status': 'healthy', 'mode': 'minimal', 'timestamp': datetime.now().isoformat()}
                        self.wfile.write(json.dumps(response).encode())
                    elif self.path == '/':
                        self.send_response(200)
                        self.send_header('Content-type', 'text/html')
                        self.end_headers()
                        html = """
                        <html><body>
                        <h1>F.A.R.F.A.N Minimal Mode</h1>
                        <p>System running in degraded mode with essential functionality only.</p>
                        <p>Available endpoints:</p>
                        <ul>
                            <li>/health - Health check</li>
                            <li>/status - System status</li>
                        </ul>
                        </body></html>
                        """
                        self.wfile.write(html.encode())
                    elif self.path == '/status':
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.end_headers()
                        status = {
                            'mode': 'minimal',
                            'features_available': ['basic_text_processing', 'file_validation'],
                            'features_disabled': ['pdf_processing', 'ocr', 'cloud_storage', 'advanced_nlp'],
                            'timestamp': datetime.now().isoformat()
                        }
                        self.wfile.write(json.dumps(status, indent=2).encode())
                    else:
                        self.send_response(404)
                        self.end_headers()
                        self.wfile.write(b'Not Found')
                
                def log_message(self, format, *args):
                    logger.info(f"HTTP {format % args}")
            
            server = HTTPServer(('localhost', self.port), MinimalRequestHandler)
            logger.info(f"Minimal web server starting on http://localhost:{self.port}")
            server.serve_forever()
            
        except ImportError:
            logger.error("HTTP server not available")
        except Exception as e:
            logger.error(f"Failed to start web server: {e}")


def main():
    """Main entry point for minimal mode"""
    logger.info("Starting F.A.R.F.A.N in minimal mode")
    
    # Initialize processor
    processor = MinimalPDTProcessor()
    
    # Check if we should start web server
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == '--server':
        # Start web server
        server = MinimalWebServer(processor)
        try:
            server.start_server()
        except KeyboardInterrupt:
            logger.info("Minimal server stopped")
    else:
        # Command line processing
        if len(sys.argv) > 1:
            file_path = sys.argv[1]
            if os.path.exists(file_path):
                result = processor.process_document(file_path)
                print(json.dumps(result, indent=2))
            else:
                print(f"Error: File not found: {file_path}")
        else:
            print("F.A.R.F.A.N Minimal Mode")
            print("Usage:")
            print("  python main_minimal.py <file_path>  - Process a single file")
            print("  python main_minimal.py --server     - Start minimal web server")


if __name__ == "__main__":
    main()