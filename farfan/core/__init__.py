"""
Core package for FARFAN. Aggregates core subpackages and exposes new unified modules.
"""

# Re-export common core subpackages so imports like `from farfan.core import auth` work
from . import auth as auth  # noqa: F401
from . import ingestion_engine as ingestion_engine  # noqa: F401
from . import nlp_engine as nlp_engine  # noqa: F401
from . import retrieval_engine as retrieval_engine  # noqa: F401
from . import semantic_reranking as semantic_reranking  # noqa: F401

# New/normalized modules (may be created during reorganization)
try:
    from . import mapping as mapping  # noqa: F401
    from . import validation as validation  # noqa: F401
    from . import catalog as catalog  # noqa: F401
    from . import predictive_system as predictive_system  # noqa: F401
except Exception:
    # In case these are not yet present, importing the package still succeeds
    pass

# Optional causal detection package (shim created by reorganization)
try:
    from . import causal_detection as causal_detection  # noqa: F401
except Exception:
    pass

__all__ = [
    "auth",
    "ingestion_engine",
    "nlp_engine",
    "retrieval_engine",
    "semantic_reranking",
    "mapping",
    "validation",
    "catalog",
    "predictive_system",
    "causal_detection",
]
