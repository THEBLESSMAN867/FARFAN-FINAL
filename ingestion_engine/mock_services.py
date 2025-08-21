"""
Mock services for development and testing
"""

import logging
import uuid
import base64
import hashlib
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
try:
    import orjson
except ImportError:
    import json as orjson


logger = logging.getLogger(__name__)


class MockGCSService:
    """Mock Google Cloud Storage service for development"""
    
    def __init__(self):
        self._storage = {}
        logger.info("Initialized mock GCS service")
    
    def upload_file(self, bucket_name: str, blob_name: str, content: bytes, content_type: str = None) -> Dict[str, Any]:
        """Mock file upload"""
        key = f"{bucket_name}/{blob_name}"
        
        if isinstance(content, str):
            content = content.encode('utf-8')
        
        self._storage[key] = {
            'content': content,
            'content_type': content_type or 'application/octet-stream',
            'size': len(content),
            'created': datetime.utcnow(),
            'updated': datetime.utcnow(),
            'md5_hash': base64.b64encode(hashlib.md5(content).digest()).decode(),
            'etag': f'"{base64.b64encode(hashlib.md5(content).digest()).decode()}"'
        }
        
        logger.info(f"Mock: Uploaded file to {key} ({len(content)} bytes)")
        return self._storage[key]
    
    def download_file(self, bucket_name: str, blob_name: str) -> bytes:
        """Mock file download"""
        key = f"{bucket_name}/{blob_name}"
        
        if key not in self._storage:
            raise FileNotFoundError(f"File not found: {key}")
        
        logger.info(f"Mock: Downloaded file from {key}")
        return self._storage[key]['content']
    
    def file_exists(self, bucket_name: str, blob_name: str) -> bool:
        """Check if mock file exists"""
        key = f"{bucket_name}/{blob_name}"
        return key in self._storage
    
    def get_file_metadata(self, bucket_name: str, blob_name: str) -> Dict[str, Any]:
        """Get mock file metadata"""
        key = f"{bucket_name}/{blob_name}"
        
        if key not in self._storage:
            raise FileNotFoundError(f"File not found: {key}")
        
        data = self._storage[key]
        return {
            'name': blob_name,
            'bucket': bucket_name,
            'size': data['size'],
            'content_type': data['content_type'],
            'created': data['created'],
            'updated': data['updated'],
            'md5_hash': data['md5_hash'],
            'etag': data['etag']
        }
    
    def create_signed_url(self, bucket_name: str, blob_name: str, expiration_hours: int = 1) -> str:
        """Create mock signed URL"""
        expiration = datetime.utcnow() + timedelta(hours=expiration_hours)
        return f"https://mock-signed-url.example.com/{bucket_name}/{blob_name}?expires={expiration.isoformat()}"
    
    def list_files(self, bucket_name: str, prefix: str = "") -> List[str]:
        """List mock files in bucket"""
        files = []
        for key in self._storage:
            if key.startswith(f"{bucket_name}/{prefix}"):
                files.append(key[len(bucket_name)+1:])  # Remove bucket name and slash
        return files


class MockPubSubService:
    """Mock Pub/Sub service for development"""
    
    def __init__(self):
        self._messages = []
        logger.info("Initialized mock Pub/Sub service")
    
    def publish_message(self, topic: str, message_data: Dict[str, Any]) -> str:
        """Mock message publishing"""
        message_id = str(uuid.uuid4())
        
        message = {
            'id': message_id,
            'topic': topic,
            'data': message_data,
            'published_at': datetime.utcnow(),
            'attributes': {}
        }
        
        self._messages.append(message)
        logger.info(f"Mock: Published message {message_id} to topic {topic}")
        return message_id
    
    def get_messages(self, topic: str = None) -> List[Dict[str, Any]]:
        """Get published messages (for testing/debugging)"""
        if topic:
            return [msg for msg in self._messages if msg['topic'] == topic]
        return self._messages
    
    def clear_messages(self):
        """Clear all messages (for testing)"""
        self._messages.clear()


class MockBigQueryService:
    """Mock BigQuery service for development"""
    
    def __init__(self):
        self._datasets = {}
        logger.info("Initialized mock BigQuery service")
    
    def insert_rows(self, dataset_id: str, table_id: str, rows: List[Dict[str, Any]]) -> List[str]:
        """Mock row insertion"""
        if dataset_id not in self._datasets:
            self._datasets[dataset_id] = {}
        
        if table_id not in self._datasets[dataset_id]:
            self._datasets[dataset_id][table_id] = []
        
        # Add timestamp to each row
        for row in rows:
            row['_inserted_at'] = datetime.utcnow().isoformat()
        
        self._datasets[dataset_id][table_id].extend(rows)
        logger.info(f"Mock: Inserted {len(rows)} rows into {dataset_id}.{table_id}")
        
        return []  # No errors
    
    def query_table(self, dataset_id: str, table_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Mock table query (for testing/debugging)"""
        if dataset_id not in self._datasets or table_id not in self._datasets[dataset_id]:
            return []
        
        return self._datasets[dataset_id][table_id][:limit]
    
    def get_table_info(self, dataset_id: str, table_id: str) -> Dict[str, Any]:
        """Get mock table info"""
        if dataset_id not in self._datasets or table_id not in self._datasets[dataset_id]:
            return {'exists': False, 'row_count': 0}
        
        rows = self._datasets[dataset_id][table_id]
        return {
            'exists': True,
            'row_count': len(rows),
            'dataset_id': dataset_id,
            'table_id': table_id,
            'created_at': datetime.utcnow().isoformat()
        }


class MockCloudServices:
    """Aggregated mock cloud services"""
    
    def __init__(self):
        self.gcs = MockGCSService()
        self.pubsub = MockPubSubService()
        self.bigquery = MockBigQueryService()
        logger.info("Initialized all mock cloud services")
    
    def reset_all(self):
        """Reset all mock services (for testing)"""
        self.gcs._storage.clear()
        self.pubsub.clear_messages()
        self.bigquery._datasets.clear()
        logger.info("Reset all mock cloud services")


# Global mock services instance
_mock_services = None


def get_mock_services() -> MockCloudServices:
    """Get the global mock services instance"""
    global _mock_services
    if _mock_services is None:
        _mock_services = MockCloudServices()
    return _mock_services


# Utility functions for easier access
def get_mock_gcs() -> MockGCSService:
    """Get mock GCS service"""
    return get_mock_services().gcs


def get_mock_pubsub() -> MockPubSubService:
    """Get mock Pub/Sub service"""
    return get_mock_services().pubsub


def get_mock_bigquery() -> MockBigQueryService:
    """Get mock BigQuery service"""
    return get_mock_services().bigquery