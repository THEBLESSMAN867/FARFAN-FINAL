"""Unit tests for the IndexManager class."""

import unittest
import numpy as np
import tempfile
import shutil
from unittest.mock import Mock, patch
from pathlib import Path

from farfan.core.nlp_engine import IndexManager


class TestIndexManager(unittest.TestCase):
    """Test cases for IndexManager class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.sample_chunks = [
            {
                "content": "Machine learning is a subset of artificial intelligence.",
                "document_id": "doc_1",
                "chunk_id": "chunk_1",
                "title": "ML Introduction",
                "metadata": {"category": "AI"}
            },
            {
                "content": "Natural language processing helps computers understand text.",
                "document_id": "doc_2",
                "chunk_id": "chunk_1",
                "title": "NLP Basics",
                "metadata": {"category": "NLP"}
            }
        ]
        self.sample_embeddings = np.random.rand(2, 768)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('nlp_engine.index_manager.Elasticsearch')
    @patch('nlp_engine.index_manager.faiss')
    def test_initialization(self, mock_faiss, mock_es):
        """Test IndexManager initialization."""
        mock_es.return_value.ping.return_value = True
        mock_faiss.IndexFlatIP.return_value = Mock()
        
        index_manager = IndexManager(
            elasticsearch_host="localhost:9200",
            faiss_index_path=self.temp_dir,
            vector_dimension=768
        )
        
        self.assertEqual(index_manager.vector_dimension, 768)
        self.assertEqual(index_manager.vector_weight, 0.6)
        self.assertEqual(index_manager.lexical_weight, 0.4)
        mock_es.assert_called_once()
        mock_faiss.IndexFlatIP.assert_called_once_with(768)
    
    def test_weight_validation(self):
        """Test weight validation."""
        with patch('nlp_engine.index_manager.Elasticsearch'), \
             patch('nlp_engine.index_manager.faiss'):
            with self.assertRaises(ValueError):
                IndexManager(
                    faiss_index_path=self.temp_dir,
                    vector_weight=0.7,
                    lexical_weight=0.4  # Should sum to 1.0
                )
    
    @patch('nlp_engine.index_manager.Elasticsearch')
    @patch('nlp_engine.index_manager.faiss')
    def test_build_indexes(self, mock_faiss, mock_es):
        """Test building indexes with sample data."""
        mock_es_instance = Mock()
        mock_es_instance.ping.return_value = True
        mock_es_instance.indices.exists.return_value = False
        mock_es.return_value = mock_es_instance
        
        mock_faiss_index = Mock()
        mock_faiss.IndexFlatIP.return_value = mock_faiss_index
        mock_faiss.write_index = Mock()
        
        index_manager = IndexManager(
            faiss_index_path=self.temp_dir,
            vector_dimension=768
        )
        
        with patch('elasticsearch.helpers.bulk'), \
             patch('builtins.open', unittest.mock.mock_open()):
            index_manager.build_indexes(self.sample_chunks, self.sample_embeddings)
        
        mock_faiss_index.add.assert_called_once()
        self.assertEqual(len(index_manager.document_metadata), 2)
        self.assertEqual(len(index_manager.id_to_index), 2)
    
    def test_search_weight_update(self):
        """Test updating search weights."""
        with patch('nlp_engine.index_manager.Elasticsearch'), \
             patch('nlp_engine.index_manager.faiss'):
            index_manager = IndexManager(faiss_index_path=self.temp_dir)
            
            index_manager.update_search_weights(0.8, 0.2)
            self.assertEqual(index_manager.vector_weight, 0.8)
            self.assertEqual(index_manager.lexical_weight, 0.2)
            
            with self.assertRaises(ValueError):
                index_manager.update_search_weights(0.8, 0.3)  # Doesn't sum to 1.0
    
    @patch('nlp_engine.index_manager.Elasticsearch')
    @patch('nlp_engine.index_manager.faiss')
    def test_get_index_stats(self, mock_faiss, mock_es):
        """Test getting index statistics."""
        mock_es_instance = Mock()
        mock_es_instance.ping.return_value = True
        mock_es_instance.indices.exists.return_value = True
        mock_es_instance.count.return_value = {'count': 5}
        mock_es.return_value = mock_es_instance
        
        mock_faiss_index = Mock()
        mock_faiss_index.ntotal = 10
        mock_faiss.IndexFlatIP.return_value = mock_faiss_index
        
        index_manager = IndexManager(faiss_index_path=self.temp_dir)
        stats = index_manager.get_index_stats()
        
        self.assertEqual(stats['faiss_total_vectors'], 10)
        self.assertEqual(stats['faiss_dimension'], 768)
        self.assertTrue(stats['elasticsearch_connected'])
        self.assertEqual(stats['elasticsearch_doc_count'], 5)
    
    @patch('nlp_engine.index_manager.Elasticsearch')
    @patch('nlp_engine.index_manager.faiss')
    def test_combine_search_results(self, mock_faiss, mock_es):
        """Test combining vector and lexical search results."""
        mock_es.return_value.ping.return_value = True
        mock_faiss.IndexFlatIP.return_value = Mock()
        
        index_manager = IndexManager(
            faiss_index_path=self.temp_dir,
            vector_weight=0.6,
            lexical_weight=0.4
        )
        
        vector_results = [
            {
                'document_id': 'doc_1',
                'content': 'test content 1',
                'vector_score': 0.9,
                'search_type': 'vector'
            }
        ]
        
        lexical_results = [
            {
                'document_id': 'doc_1',
                'content': 'test content 1',
                'lexical_score': 2.5,
                'search_type': 'lexical'
            },
            {
                'document_id': 'doc_2',
                'content': 'test content 2',
                'lexical_score': 1.8,
                'search_type': 'lexical'
            }
        ]
        
        combined = index_manager._combine_search_results(vector_results, lexical_results)
        
        self.assertEqual(len(combined), 2)
        self.assertEqual(combined[0]['search_type'], 'hybrid')  # doc_1 should be hybrid
        self.assertTrue(combined[0]['combined_score'] > 0)
        self.assertTrue(combined[1]['combined_score'] > 0)


if __name__ == '__main__':
    unittest.main()