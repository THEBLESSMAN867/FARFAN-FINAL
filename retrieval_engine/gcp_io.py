"""
I/O con Google Cloud Platform para almacenamiento y gestión de índices.
"""

import os
import tempfile
import json
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
from google.cloud import storage
from google.cloud import bigquery
from google.cloud import pubsub_v1
import pickle

logger = logging.getLogger(__name__)


class GCPIndexIO:
    """Gestión de I/O de índices con Google Cloud Platform."""
    
    def __init__(self, 
                 project_id: str,
                 storage_bucket: str,
                 bigquery_dataset: str = "retrieval_metadata",
                 pubsub_topic: str = "pdt-ingested"):
        """
        Inicializa cliente GCP.
        
        Args:
            project_id: ID del proyecto GCP
            storage_bucket: Bucket para almacenar índices
            bigquery_dataset: Dataset de BigQuery para metadatos
            pubsub_topic: Tópico Pub/Sub para eventos
        """
        self.project_id = project_id
        self.storage_bucket = storage_bucket
        self.bigquery_dataset = bigquery_dataset
        self.pubsub_topic = pubsub_topic
        
        # Inicializar clientes GCP
        self.storage_client = storage.Client(project=project_id)
        self.bq_client = bigquery.Client(project=project_id)
        self.pubsub_publisher = pubsub_v1.PublisherClient()
        self.pubsub_subscriber = pubsub_v1.SubscriberClient()
        
        # Configurar bucket y dataset
        self._ensure_bucket_exists()
        self._ensure_bigquery_setup()
        
        logger.info(f"GCPIndexIO inicializado para proyecto {project_id}")
    
    def store_index_gcs(self, local_path: str, gcs_path: str) -> bool:
        """
        Almacena índice local en Google Cloud Storage.
        
        Args:
            local_path: Ruta local del índice (sin extensión)
            gcs_path: Ruta en GCS (sin extensión)
            
        Returns:
            True si se almacenó exitosamente
        """
        try:
            bucket = self.storage_client.bucket(self.storage_bucket)
            
            # Subir archivo FAISS
            faiss_file = f"{local_path}.faiss"
            if os.path.exists(faiss_file):
                blob = bucket.blob(f"{gcs_path}.faiss")
                blob.upload_from_filename(faiss_file)
                logger.info(f"Índice FAISS subido a gs://{self.storage_bucket}/{gcs_path}.faiss")
            
            # Subir metadatos
            metadata_file = f"{local_path}.metadata.pkl"
            if os.path.exists(metadata_file):
                blob = bucket.blob(f"{gcs_path}.metadata.pkl")
                blob.upload_from_filename(metadata_file)
                logger.info(f"Metadatos subidos a gs://{self.storage_bucket}/{gcs_path}.metadata.pkl")
            
            # Subir directorio Whoosh si existe
            whoosh_dir = f"{local_path}_whoosh"
            if os.path.isdir(whoosh_dir):
                self._upload_directory(whoosh_dir, f"{gcs_path}_whoosh")
            
            return True
            
        except Exception as e:
            logger.error(f"Error almacenando índice en GCS: {e}")
            return False
    
    def load_index_gcs(self, gcs_path: str, local_path: str) -> bool:
        """
        Carga índice desde Google Cloud Storage.
        
        Args:
            gcs_path: Ruta en GCS (sin extensión)
            local_path: Ruta local destino (sin extensión)
            
        Returns:
            True si se cargó exitosamente
        """
        try:
            bucket = self.storage_client.bucket(self.storage_bucket)
            
            # Crear directorio local si no existe
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # Descargar archivo FAISS
            faiss_blob = bucket.blob(f"{gcs_path}.faiss")
            if faiss_blob.exists():
                faiss_blob.download_to_filename(f"{local_path}.faiss")
                logger.info(f"Índice FAISS descargado desde GCS")
            
            # Descargar metadatos
            metadata_blob = bucket.blob(f"{gcs_path}.metadata.pkl")
            if metadata_blob.exists():
                metadata_blob.download_to_filename(f"{local_path}.metadata.pkl")
                logger.info(f"Metadatos descargados desde GCS")
            
            # Descargar directorio Whoosh
            whoosh_prefix = f"{gcs_path}_whoosh/"
            whoosh_local_dir = f"{local_path}_whoosh"
            self._download_directory(whoosh_prefix, whoosh_local_dir)
            
            return True
            
        except Exception as e:
            logger.error(f"Error cargando índice desde GCS: {e}")
            return False
    
    def save_embedding_metadata_bq(self, metadata: Dict[str, Any]) -> bool:
        """
        Guarda metadatos de embeddings en BigQuery.
        
        Args:
            metadata: Diccionario con metadatos
            
        Returns:
            True si se guardó exitosamente
        """
        try:
            table_id = f"{self.project_id}.{self.bigquery_dataset}.retrieval_metadata"
            
            # Preparar fila para inserción
            row = {
                "chunk_id": metadata["chunk_id"],
                "embedding_uri": metadata.get("embedding_uri", ""),
                "lexical_index_id": metadata.get("lexical_index_id", ""),
                "last_updated": datetime.now().isoformat(),
                "quality_score": metadata.get("quality_score", 0.0),
                "pdt_id": metadata.get("pdt_id", ""),
                "seccion": metadata.get("seccion", ""),
                "pagina_inicio": metadata.get("pagina_inicio", 0),
                "pagina_fin": metadata.get("pagina_fin", 0)
            }
            
            # Insertar en BigQuery
            errors = self.bq_client.insert_rows_json(table_id, [row])
            
            if errors:
                logger.error(f"Errores insertando en BigQuery: {errors}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error guardando metadatos en BigQuery: {e}")
            return False
    
    def query_embedding_metadata_bq(self, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Consulta metadatos de embeddings en BigQuery.
        
        Args:
            filters: Filtros para la consulta
            
        Returns:
            Lista de filas que cumplen los filtros
        """
        try:
            # Construir query SQL
            base_query = f"""
            SELECT * FROM `{self.project_id}.{self.bigquery_dataset}.retrieval_metadata`
            WHERE 1=1
            """
            
            params = []
            if "pdt_id" in filters:
                base_query += " AND pdt_id = @pdt_id"
                params.append(bigquery.ScalarQueryParameter("pdt_id", "STRING", filters["pdt_id"]))
            
            if "seccion" in filters:
                base_query += " AND seccion = @seccion"
                params.append(bigquery.ScalarQueryParameter("seccion", "STRING", filters["seccion"]))
            
            if "min_quality_score" in filters:
                base_query += " AND quality_score >= @min_quality_score"
                params.append(bigquery.ScalarQueryParameter("min_quality_score", "FLOAT", filters["min_quality_score"]))
            
            # Configurar job
            job_config = bigquery.QueryJobConfig(query_parameters=params)
            
            # Ejecutar query
            query_job = self.bq_client.query(base_query, job_config=job_config)
            results = query_job.result()
            
            # Convertir resultados
            rows = []
            for row in results:
                rows.append(dict(row))
            
            return rows
            
        except Exception as e:
            logger.error(f"Error consultando BigQuery: {e}")
            return []
    
    def publish_index_event(self, event_type: str, data: Dict[str, Any]) -> bool:
        """
        Publica evento de índice en Pub/Sub.
        
        Args:
            event_type: Tipo de evento ("index.created", "index.updated", etc.)
            data: Datos del evento
            
        Returns:
            True si se publicó exitosamente
        """
        try:
            topic_path = self.pubsub_publisher.topic_path(self.project_id, self.pubsub_topic)
            
            # Preparar mensaje
            message_data = {
                "event_type": event_type,
                "timestamp": datetime.now().isoformat(),
                "data": data
            }
            
            # Publicar mensaje
            message_bytes = json.dumps(message_data).encode("utf-8")
            future = self.pubsub_publisher.publish(topic_path, message_bytes)
            
            # Esperar confirmación
            message_id = future.result()
            logger.info(f"Evento publicado en Pub/Sub: {message_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error publicando evento en Pub/Sub: {e}")
            return False
    
    def subscribe_to_ingestion_events(self, callback_function) -> str:
        """
        Suscribe a eventos de ingesta para sincronización automática.
        
        Args:
            callback_function: Función callback para procesar eventos
            
        Returns:
            ID de la suscripción
        """
        try:
            subscription_name = f"{self.pubsub_topic}-retrieval-sync"
            subscription_path = self.pubsub_subscriber.subscription_path(
                self.project_id, subscription_name
            )
            
            # Configurar suscripción
            flow_control = pubsub_v1.types.FlowControl(max_messages=10)
            
            # Iniciar suscripción
            streaming_pull_future = self.pubsub_subscriber.subscribe(
                subscription_path, callback_function, flow_control=flow_control
            )
            
            logger.info(f"Suscripción activa: {subscription_name}")
            return subscription_name
            
        except Exception as e:
            logger.error(f"Error configurando suscripción Pub/Sub: {e}")
            return ""
    
    def backup_indices(self, backup_name: str) -> bool:
        """
        Crea backup de todos los índices.
        
        Args:
            backup_name: Nombre del backup
            
        Returns:
            True si se creó exitosamente
        """
        try:
            backup_path = f"backups/{backup_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Backup de metadatos en BigQuery
            backup_query = f"""
            CREATE TABLE `{self.project_id}.{self.bigquery_dataset}.backup_{backup_name}` AS
            SELECT * FROM `{self.project_id}.{self.bigquery_dataset}.retrieval_metadata`
            """
            
            query_job = self.bq_client.query(backup_query)
            query_job.result()
            
            # Backup de índices en GCS (copiar archivos existentes)
            bucket = self.storage_client.bucket(self.storage_bucket)
            
            # Listar y copiar archivos de índices
            blobs = bucket.list_blobs(prefix="indices/")
            for blob in blobs:
                backup_blob_name = f"{backup_path}/{blob.name}"
                bucket.copy_blob(blob, bucket, backup_blob_name)
            
            logger.info(f"Backup creado: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creando backup: {e}")
            return False
    
    def _upload_directory(self, local_dir: str, gcs_prefix: str) -> None:
        """Sube directorio completo a GCS."""
        bucket = self.storage_client.bucket(self.storage_bucket)
        
        for root, dirs, files in os.walk(local_dir):
            for file in files:
                local_file_path = os.path.join(root, file)
                relative_path = os.path.relpath(local_file_path, local_dir)
                gcs_file_path = f"{gcs_prefix}/{relative_path}"
                
                blob = bucket.blob(gcs_file_path)
                blob.upload_from_filename(local_file_path)
    
    def _download_directory(self, gcs_prefix: str, local_dir: str) -> None:
        """Descarga directorio completo desde GCS."""
        bucket = self.storage_client.bucket(self.storage_bucket)
        blobs = bucket.list_blobs(prefix=gcs_prefix)
        
        for blob in blobs:
            relative_path = blob.name[len(gcs_prefix):]
            local_file_path = os.path.join(local_dir, relative_path)
            
            # Crear directorio si no existe
            os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
            
            blob.download_to_filename(local_file_path)
    
    def _ensure_bucket_exists(self) -> None:
        """Asegura que el bucket de almacenamiento existe."""
        try:
            bucket = self.storage_client.bucket(self.storage_bucket)
            if not bucket.exists():
                bucket = self.storage_client.create_bucket(self.storage_bucket)
                logger.info(f"Bucket creado: {self.storage_bucket}")
        except Exception as e:
            logger.warning(f"Error verificando bucket: {e}")
    
    def _ensure_bigquery_setup(self) -> None:
        """Configura dataset y tabla de BigQuery si no existen."""
        try:
            # Crear dataset si no existe
            dataset_id = f"{self.project_id}.{self.bigquery_dataset}"
            
            try:
                self.bq_client.get_dataset(dataset_id)
            except Exception as e:
                from ingestion_engine.exception_telemetry import log_structured_exception
                log_structured_exception(
                    type(e), e, e.__traceback__,
                    context={
                        "dataset_id": dataset_id,
                        "project_id": self.project_id,
                        "operation": "get_dataset"
                    },
                    component="gcp_io",
                    operation="get_or_create_dataset"
                )
                dataset = bigquery.Dataset(dataset_id)
                dataset.location = "US"
                self.bq_client.create_dataset(dataset, timeout=30)
                logger.info(f"Dataset creado: {dataset_id}")
            
            # Crear tabla si no existe
            table_id = f"{dataset_id}.retrieval_metadata"
            
            schema = [
                bigquery.SchemaField("chunk_id", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("embedding_uri", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("lexical_index_id", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("last_updated", "TIMESTAMP", mode="REQUIRED"),
                bigquery.SchemaField("quality_score", "FLOAT", mode="NULLABLE"),
                bigquery.SchemaField("pdt_id", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("seccion", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("pagina_inicio", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("pagina_fin", "INTEGER", mode="NULLABLE"),
            ]
            
            try:
                self.bq_client.get_table(table_id)
            except Exception as e:
                from ingestion_engine.exception_telemetry import log_structured_exception
                log_structured_exception(
                    type(e), e, e.__traceback__,
                    context={
                        "table_id": table_id,
                        "dataset_id": dataset_id,
                        "schema_fields": len(schema)
                    },
                    component="gcp_io",
                    operation="get_or_create_table"
                )
                table = bigquery.Table(table_id, schema=schema)
                self.bq_client.create_table(table)
                logger.info(f"Tabla creada: {table_id}")
                
        except Exception as e:
            logger.warning(f"Error configurando BigQuery: {e}")
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Retorna estadísticas de almacenamiento.
        
        Returns:
            Diccionario con estadísticas
        """
        try:
            bucket = self.storage_client.bucket(self.storage_bucket)
            
            # Contar archivos y tamaño
            total_size = 0
            file_count = 0
            
            for blob in bucket.list_blobs():
                total_size += blob.size or 0
                file_count += 1
            
            return {
                "bucket_name": self.storage_bucket,
                "total_files": file_count,
                "total_size_mb": total_size / (1024*1024),
                "bigquery_dataset": self.bigquery_dataset
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            return {}