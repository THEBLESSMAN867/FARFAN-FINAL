"""
Shim module exposing FastAPI app and processor for tests and runtime.
This re-exports the application from farfan_v2.main so imports like
`from main import app` work as expected in tests and production.
"""

from farfan_v2.main import app, processor, settings  # noqa: F401
