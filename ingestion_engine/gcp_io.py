"""
Operaciones de I/O con Google Cloud Platform
"""

try:
    from google.cloud import storage, pubsub_v1, bigquery
except ImportError:
    # Fallback for when google-cloud libraries are not available
    storage = None
    pubsub_v1 = None
    bigquery = None

try:
    import orjson
except ImportError:
    import json as orjson
from typing import Any, Dict, List, Optional
import io
from datetime import datetime
import logging
import uuid
import base64
import hashlib


class MockGCSClient:
    """Mock GCS client for development"""
    
    def __init__(self):
        self._storage = {}
        self.logger = logging.getLogger(__name__)
    
    def bucket(self, bucket_name: str):
        return MockBucket(bucket_name, self._storage)


class MockBucket:
    """Mock GCS bucket"""
    
    def __init__(self, name: str, storage: dict):
        self.name = name
        self._storage = storage
    
    def blob(self, blob_name: str):
        return MockBlob(self.name, blob_name, self._storage)


class MockBlob:
    """Mock GCS blob"""
    
    def __init__(self, bucket_name: str, blob_name: str, storage: dict):
        self.bucket_name = bucket_name
        self.name = blob_name
        self._storage = storage
        self._key = f"{bucket_name}/{blob_name}"
        
        # Mock metadata
        self.size = None
        self.time_created = datetime.utcnow()
        self.updated = datetime.utcnow()
        self.content_type = None
        self.md5_hash = None
        self.etag = None
    
    def download_as_bytes(self) -> bytes:
        if self._key not in self._storage:
            raise Exception(f"Blob not found: {self._key}")
        return self._storage[self._key]['content']
    
    def upload_from_string(self, content: bytes, content_type: str = None):
        if isinstance(content, str):
            content = content.encode('utf-8')
        
        self._storage[self._key] = {
            'content': content,
            'content_type': content_type or 'application/octet-stream',
            'size': len(content),
            'created': datetime.utcnow(),
            'updated': datetime.utcnow()
        }
        
        # Update metadata
        self.size = len(content)
        self.content_type = content_type
        self.md5_hash = base64.b64encode(hashlib.md5(content).digest()).decode()
        self.etag = f'"{self.md5_hash}"'
    
    def exists(self) -> bool:
        return self._key in self._storage
    
    def reload(self):
        if self._key in self._storage:
            data = self._storage[self._key]
            self.size = data['size']
            self.time_created = data['created']
            self.updated = data['updated']
            self.content_type = data['content_type']
    
    def generate_signed_url(self, expiration, method='GET') -> str:
        # Return a mock signed URL
        return f"https://mock-signed-url.example.com/{self.bucket_name}/{self.name}?expires={expiration.isoformat()}"


class MockPubSubClient:
    """Mock Pub/Sub client"""
    
    def __init__(self):
        self._messages = []
        self.logger = logging.getLogger(__name__)
    
    def topic_path(self, project_id: str, topic: str) -> str:
        return f"projects/{project_id}/topics/{topic}"
    
    def publish(self, topic_path: str, message_data: bytes):
        message_id = str(uuid.uuid4())
        self._messages.append({
            'id': message_id,
            'topic': topic_path,
            'data': message_data,
            'published_at': datetime.utcnow()
        })
        
        self.logger.info(f"Mock: Published message {message_id} to {topic_path}")
        
        # Return a mock future-like object
        class MockFuture:
            def __init__(self, message_id):
                self._message_id = message_id
            def result(self):
                return self._message_id
        
        return MockFuture(message_id)


class MockBigQueryClient:
    """Mock BigQuery client"""
    
    def __init__(self):
        self._datasets = {}
        self.logger = logging.getLogger(__name__)
    
    def dataset(self, dataset_id: str):
        if dataset_id not in self._datasets:
            self._datasets[dataset_id] = {}
        return MockDataset(dataset_id, self._datasets[dataset_id])
    
    def get_table(self, table_ref):
        return table_ref
    
    def insert_rows_json(self, table, rows: List[Dict[str, Any]]):
        # Mock successful insertion
        table_id = getattr(table, 'table_id', 'unknown')
        dataset_id = getattr(table, 'dataset_id', 'unknown')
        
        self.logger.info(f"Mock: Inserted {len(rows)} rows into {dataset_id}.{table_id}")
        return []  # No errors


class MockDataset:
    """Mock BigQuery dataset"""
    
    def __init__(self, dataset_id: str, storage: dict):
        self.dataset_id = dataset_id
        self._storage = storage
    
    def table(self, table_id: str):
        return MockTable(self.dataset_id, table_id, self._storage)


class MockTable:
    """Mock BigQuery table"""
    
    def __init__(self, dataset_id: str, table_id: str, storage: dict):
        self.dataset_id = dataset_id
        self.table_id = table_id
        self._storage = storage


class GCPIOManager:
    """Manejador de operaciones I/O con GCP"""

    def __init__(self,
                 project_id: str,
                 storage_bucket: str = "pdt-documents",
                 pubsub_topic: str = "pdt-events",
                 use_mock: bool = False):
        self.project_id = project_id
        self.storage_bucket = storage_bucket
        self.pubsub_topic = pubsub_topic
        self.use_mock = use_mock
        self.logger = logging.getLogger(__name__)

        # Initialize clients with fallback to mock
        try:
            if use_mock or storage is None:
                self._init_mock_clients()
            else:
                self._init_real_clients()
        except Exception as e:
            self.logger.warning(f"Failed to initialize GCP clients: {e}. Falling back to mock clients.")
            self._init_mock_clients()

    def _init_real_clients(self):
        """Initialize real GCP clients"""
        self.storage_client = storage.Client(project=self.project_id)
        self.publisher = pubsub_v1.PublisherClient()
        self.bigquery_client = bigquery.Client(project=self.project_id)
        
        # URIs
        self.topic_path = self.publisher.topic_path(self.project_id, self.pubsub_topic)
        self.logger.info("Initialized real GCP clients")

    def _init_mock_clients(self):
        """Initialize mock clients for development"""
        self.storage_client = MockGCSClient()
        self.publisher = MockPubSubClient()
        self.bigquery_client = MockBigQueryClient()
        
        # URIs
        self.topic_path = self.publisher.topic_path(self.project_id, self.pubsub_topic)
        self.use_mock = True
        self.logger.info("Initialized mock GCP clients")

    def read_from_gcs(self, gcs_uri: str) -> bytes:
        """
        Lee archivo desde Google Cloud Storage

        Args:
            gcs_uri: URI del archivo (gs://bucket/path)

        Returns:
            Contenido del archivo como bytes
        """
        try:
            # Parsear URI
            if not gcs_uri.startswith('gs://'):
                raise ValueError(f"URI inválida: {gcs_uri}")

            parts = gcs_uri[5:].split('/', 1)  # Remover 'gs://'
            bucket_name = parts[0]
            blob_name = parts[1] if len(parts) > 1 else ""

            # Obtener bucket y blob
            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_name)

            # Leer contenido
            return blob.download_as_bytes()

        except Exception as e:
            raise Exception(f"Error leyendo desde GCS {gcs_uri}: {e}")

    def write_to_gcs(self, content: Any, gcs_uri: str, content_type: str = None) -> None:
        """
        Escribe contenido a Google Cloud Storage

        Args:
            content: Contenido a escribir (str, bytes, o dict)
            gcs_uri: URI de destino (gs://bucket/path)
            content_type: Tipo de contenido MIME
        """
        try:
            # Parsear URI
            parts = gcs_uri[5:].split('/', 1)
            bucket_name = parts[0]
            blob_name = parts[1]

            # Obtener bucket y blob
            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_name)

            # Preparar contenido
            if isinstance(content, dict):
                content_bytes = orjson.dumps(content)
                content_type = content_type or 'application/json'
            elif isinstance(content, str):
                content_bytes = content.encode('utf-8')
                content_type = content_type or 'text/plain'
            else:
                content_bytes = content

            # Escribir
            blob.upload_from_string(content_bytes, content_type=content_type)

        except Exception as e:
            raise Exception(f"Error escribiendo a GCS {gcs_uri}: {e}")

    def write_jsonl_to_gcs(self, jsonl_content: str, gcs_uri: str) -> None:
        """
        Escribe contenido JSONL a GCS

        Args:
            jsonl_content: Contenido en formato JSONL
            gcs_uri: URI de destino
        """
        self.write_to_gcs(jsonl_content, gcs_uri, 'application/x-jsonlines')

    def publish_event(self, topic: str, payload: Dict[str, Any]) -> str:
        """
        Publica evento a Pub/Sub

        Args:
            topic: Nombre del topic (sin ruta completa)
            payload: Payload del evento

        Returns:
            ID del mensaje publicado
        """
        try:
            # Crear ruta completa del topic si es necesario
            if not topic.startswith('projects/'):
                topic_path = self.publisher.topic_path(self.project_id, topic)
            else:
                topic_path = topic

            # Serializar payload
            message_data = orjson.dumps(payload)

            # Publicar
            future = self.publisher.publish(topic_path, message_data)
            message_id = future.result()

            return message_id

        except Exception as e:
            raise Exception(f"Error publicando evento: {e}")

    def insert_bigquery_row(self,
                           dataset_id: str,
                           table_id: str,
                           row: Dict[str, Any]) -> None:
        """
        Inserta fila en BigQuery

        Args:
            dataset_id: ID del dataset
            table_id: ID de la tabla
            row: Fila a insertar
        """
        try:
            table_ref = self.bigquery_client.dataset(dataset_id).table(table_id)
            table = self.bigquery_client.get_table(table_ref)

            # Insertar fila
            errors = self.bigquery_client.insert_rows_json(table, [row])

            if errors:
                raise Exception(f"Errores insertando en BigQuery: {errors}")

        except Exception as e:
            raise Exception(f"Error insertando en BigQuery: {e}")

    def batch_insert_bigquery(self,
                             dataset_id: str,
                             table_id: str,
                             rows: List[Dict[str, Any]]) -> None:
        """
        Inserta múltiples filas en BigQuery

        Args:
            dataset_id: ID del dataset
            table_id: ID de la tabla
            rows: Lista de filas a insertar
        """
        try:
            table_ref = self.bigquery_client.dataset(dataset_id).table(table_id)
            table = self.bigquery_client.get_table(table_ref)

            # Insertar en lotes de 1000
            batch_size = 1000
            for i in range(0, len(rows), batch_size):
                batch = rows[i:i + batch_size]
                errors = self.bigquery_client.insert_rows_json(table, batch)

                if errors:
                    raise Exception(f"Errores en lote {i//batch_size + 1}: {errors}")

        except Exception as e:
            raise Exception(f"Error insertando lote en BigQuery: {e}")

    def check_file_exists(self, gcs_uri: str) -> bool:
        """
        Verifica si un archivo existe en GCS

        Args:
            gcs_uri: URI del archivo

        Returns:
            True si existe, False si no
        """
        try:
            parts = gcs_uri[5:].split('/', 1)
            bucket_name = parts[0]
            blob_name = parts[1]

            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_name)

            return blob.exists()

        except Exception:
            return False

    def get_file_metadata(self, gcs_uri: str) -> Dict[str, Any]:
        """
        Obtiene metadatos de un archivo en GCS

        Args:
            gcs_uri: URI del archivo

        Returns:
            Diccionario con metadatos
        """
        try:
            parts = gcs_uri[5:].split('/', 1)
            bucket_name = parts[0]
            blob_name = parts[1]

            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_name)

            # Recargar para obtener metadatos actualizados
            blob.reload()

            return {
                'name': blob.name,
                'size': blob.size,
                'created': blob.time_created,
                'updated': blob.updated,
                'content_type': blob.content_type,
                'md5_hash': blob.md5_hash,
                'etag': blob.etag
            }

        except Exception as e:
            raise Exception(f"Error obteniendo metadatos: {e}")

    def create_signed_url(self, gcs_uri: str, expiration_hours: int = 1) -> str:
        """
        Crea URL firmada temporal para acceso a archivo

        Args:
            gcs_uri: URI del archivo
            expiration_hours: Horas de expiración

        Returns:
            URL firmada
        """
        try:
            from datetime import timedelta

            parts = gcs_uri[5:].split('/', 1)
            bucket_name = parts[0]
            blob_name = parts[1]

            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_name)

            url = blob.generate_signed_url(
                expiration=datetime.utcnow() + timedelta(hours=expiration_hours),
                method='GET'
            )

            return url

        except Exception as e:
            raise Exception(f"Error creando URL firmada: {e}")


def create_gcp_io_manager(
    project_id: str,
    storage_bucket: str = "pdt-documents",
    pubsub_topic: str = "pdt-events",
    settings=None
) -> GCPIOManager:
    """Factory function to create GCP IO Manager with proper mock handling"""
    from config.settings import get_settings
    
    if settings is None:
        settings = get_settings()
    
    # Determine if we should use mock based on settings
    use_mock = getattr(settings, 'mock_gcs_service', False) or settings.is_development()
    
    return GCPIOManager(
        project_id=project_id,
        storage_bucket=storage_bucket,
        pubsub_topic=pubsub_topic,
        use_mock=use_mock
    )


class EventPayloads:
    """Payloads estándar para eventos Pub/Sub"""

    @staticmethod
    def pdt_uploaded(gcs_uri: str,
                    file_size: int,
                    upload_timestamp: str = None) -> Dict[str, Any]:
        """Evento de carga de PDT"""
        return {
            'event_type': 'pdt.uploaded',
            'gcs_uri': gcs_uri,
            'file_size': file_size,
            'upload_timestamp': upload_timestamp or datetime.utcnow().isoformat(),
            'processing_requested': True
        }

    @staticmethod
    def pdt_ingested(pdt_id: str,
                    package_uri: str,
                    metadata_row_id: str,
                    processing_time_seconds: float = None) -> Dict[str, Any]:
        """Evento de ingesta completada"""
        return {
            'event_type': 'pdt.ingested',
            'pdt_id': pdt_id,
            'package_uri': package_uri,
            'metadata_row_id': metadata_row_id,
            'ingestion_timestamp': datetime.utcnow().isoformat(),
            'processing_time_seconds': processing_time_seconds,
            'ready_for_semantic_indexing': True
        }

    @staticmethod
    def processing_error(gcs_uri: str,
                        error_message: str,
                        error_type: str = "processing_error") -> Dict[str, Any]:
        """Evento de error de procesamiento"""
        return {
            'event_type': 'pdt.processing_error',
            'gcs_uri': gcs_uri,
            'error_type': error_type,
            'error_message': error_message,
            'error_timestamp': datetime.utcnow().isoformat(),
            'retry_suggested': error_type in ['temporary_error', 'timeout']
        }