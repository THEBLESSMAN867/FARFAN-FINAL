"""
Data catalog functionality for managing datasets and metadata
"""

from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import json
from abc import ABC, abstractmethod


@dataclass
class DatasetMetadata:
    """Metadata for a dataset"""
    name: str
    description: str
    schema: Dict[str, Any]
    tags: Set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    source: Optional[str] = None
    format: Optional[str] = None
    size_bytes: Optional[int] = None
    row_count: Optional[int] = None
    quality_score: Optional[float] = None
    lineage: List[str] = field(default_factory=list)


@dataclass 
class CatalogEntry:
    """Entry in the data catalog"""
    id: str
    metadata: DatasetMetadata
    location: str
    access_permissions: Dict[str, List[str]] = field(default_factory=dict)
    usage_stats: Dict[str, Any] = field(default_factory=dict)


class CatalogStore(ABC):
    """Abstract interface for catalog storage"""
    
    @abstractmethod
    def save_entry(self, entry: CatalogEntry) -> None:
        """Save catalog entry"""
        pass
    
    @abstractmethod
    def load_entry(self, entry_id: str) -> Optional[CatalogEntry]:
        """Load catalog entry by ID"""
        pass
    
    @abstractmethod
    def list_entries(self, tags: Optional[Set[str]] = None) -> List[CatalogEntry]:
        """List catalog entries, optionally filtered by tags"""
        pass
    
    @abstractmethod
    def delete_entry(self, entry_id: str) -> bool:
        """Delete catalog entry"""
        pass


class FileCatalogStore(CatalogStore):
    """File-based catalog storage"""
    
    def __init__(self, catalog_dir: Path):
        self.catalog_dir = Path(catalog_dir)
        self.catalog_dir.mkdir(parents=True, exist_ok=True)
    
    def save_entry(self, entry: CatalogEntry) -> None:
        """Save catalog entry to file"""
        entry_file = self.catalog_dir / f"{entry.id}.json"
        entry_data = {
            "id": entry.id,
            "metadata": {
                "name": entry.metadata.name,
                "description": entry.metadata.description,
                "schema": entry.metadata.schema,
                "tags": list(entry.metadata.tags),
                "created_at": entry.metadata.created_at.isoformat(),
                "updated_at": entry.metadata.updated_at.isoformat(),
                "source": entry.metadata.source,
                "format": entry.metadata.format,
                "size_bytes": entry.metadata.size_bytes,
                "row_count": entry.metadata.row_count,
                "quality_score": entry.metadata.quality_score,
                "lineage": entry.metadata.lineage
            },
            "location": entry.location,
            "access_permissions": entry.access_permissions,
            "usage_stats": entry.usage_stats
        }
        
        with open(entry_file, 'w') as f:
            json.dump(entry_data, f, indent=2)
    
    def load_entry(self, entry_id: str) -> Optional[CatalogEntry]:
        """Load catalog entry from file"""
        entry_file = self.catalog_dir / f"{entry_id}.json"
        if not entry_file.exists():
            return None
        
        with open(entry_file, 'r') as f:
            entry_data = json.load(f)
        
        metadata_data = entry_data["metadata"]
        metadata = DatasetMetadata(
            name=metadata_data["name"],
            description=metadata_data["description"],
            schema=metadata_data["schema"],
            tags=set(metadata_data.get("tags", [])),
            created_at=datetime.fromisoformat(metadata_data["created_at"]),
            updated_at=datetime.fromisoformat(metadata_data["updated_at"]),
            source=metadata_data.get("source"),
            format=metadata_data.get("format"),
            size_bytes=metadata_data.get("size_bytes"),
            row_count=metadata_data.get("row_count"),
            quality_score=metadata_data.get("quality_score"),
            lineage=metadata_data.get("lineage", [])
        )
        
        return CatalogEntry(
            id=entry_data["id"],
            metadata=metadata,
            location=entry_data["location"],
            access_permissions=entry_data.get("access_permissions", {}),
            usage_stats=entry_data.get("usage_stats", {})
        )
    
    def list_entries(self, tags: Optional[Set[str]] = None) -> List[CatalogEntry]:
        """List all catalog entries, optionally filtered by tags"""
        entries = []
        for entry_file in self.catalog_dir.glob("*.json"):
            entry_id = entry_file.stem
            entry = self.load_entry(entry_id)
            if entry:
                if tags is None or tags.intersection(entry.metadata.tags):
                    entries.append(entry)
        return entries
    
    def delete_entry(self, entry_id: str) -> bool:
        """Delete catalog entry"""
        entry_file = self.catalog_dir / f"{entry_id}.json"
        if entry_file.exists():
            entry_file.unlink()
            return True
        return False


class DataCatalog:
    """Main data catalog management class"""
    
    def __init__(self, store: CatalogStore):
        self.store = store
    
    def register_dataset(self, 
                        dataset_id: str,
                        name: str,
                        description: str, 
                        location: str,
                        schema: Dict[str, Any],
                        **metadata_kwargs) -> CatalogEntry:
        """Register a new dataset in the catalog"""
        metadata = DatasetMetadata(
            name=name,
            description=description,
            schema=schema,
            **metadata_kwargs
        )
        
        entry = CatalogEntry(
            id=dataset_id,
            metadata=metadata,
            location=location
        )
        
        self.store.save_entry(entry)
        return entry
    
    def get_dataset(self, dataset_id: str) -> Optional[CatalogEntry]:
        """Get dataset by ID"""
        return self.store.load_entry(dataset_id)
    
    def list_datasets(self, tags: Optional[Set[str]] = None) -> List[CatalogEntry]:
        """List datasets, optionally filtered by tags"""
        return self.store.list_entries(tags)
    
    def update_metadata(self, dataset_id: str, **metadata_updates) -> bool:
        """Update dataset metadata"""
        entry = self.store.load_entry(dataset_id)
        if not entry:
            return False
        
        # Update metadata fields
        for key, value in metadata_updates.items():
            if hasattr(entry.metadata, key):
                setattr(entry.metadata, key, value)
        
        entry.metadata.updated_at = datetime.now()
        self.store.save_entry(entry)
        return True
    
    def add_tags(self, dataset_id: str, tags: Set[str]) -> bool:
        """Add tags to dataset"""
        entry = self.store.load_entry(dataset_id)
        if not entry:
            return False
        
        entry.metadata.tags.update(tags)
        entry.metadata.updated_at = datetime.now()
        self.store.save_entry(entry)
        return True
    
    def remove_tags(self, dataset_id: str, tags: Set[str]) -> bool:
        """Remove tags from dataset"""
        entry = self.store.load_entry(dataset_id)
        if not entry:
            return False
        
        entry.metadata.tags.difference_update(tags)
        entry.metadata.updated_at = datetime.now()
        self.store.save_entry(entry)
        return True
    
    def search_datasets(self, query: str) -> List[CatalogEntry]:
        """Search datasets by name or description"""
        query_lower = query.lower()
        all_entries = self.store.list_entries()
        
        matching_entries = []
        for entry in all_entries:
            if (query_lower in entry.metadata.name.lower() or 
                query_lower in entry.metadata.description.lower()):
                matching_entries.append(entry)
        
        return matching_entries
    
    def get_lineage(self, dataset_id: str) -> List[str]:
        """Get dataset lineage"""
        entry = self.store.load_entry(dataset_id)
        return entry.metadata.lineage if entry else []
    
    def remove_dataset(self, dataset_id: str) -> bool:
        """Remove dataset from catalog"""
        return self.store.delete_entry(dataset_id)


# Default catalog instance (uses file-based storage)
_default_catalog_store = FileCatalogStore(Path("./catalog_data"))
default_catalog = DataCatalog(_default_catalog_store)

__all__ = [
    "DatasetMetadata",
    "CatalogEntry",
    "CatalogStore", 
    "FileCatalogStore",
    "DataCatalog",
    "default_catalog"
]