"""
Database connection and data access layer for the dashboard.
"""

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import Dict, List, Optional, Any
import logging

# Import centralized configuration
# Import centralized configuration
try:
    from config_consolidated.settings import get_settings
    settings = get_settings()
except ImportError:
    # Fallback configuration if settings module is not available
    class MockSettings:
        class Database:
            url = "sqlite:///dashboard.db"
            echo = False
            pool_size = 5
            max_overflow = 10
            pool_timeout = 30
        database = Database()
    
    settings = MockSettings()
logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Handles database connections and data retrieval for dashboard components."""
    
    def __init__(self):
        """Initialize database connection."""
        self.database_url = settings.database.url
        self.engine = None
        self.Session = None
        self._connect()
    
    def _connect(self):
        """Establish database connection."""
        try:
            self.engine = create_engine(
                self.database_url,
                echo=settings.database.echo,
                pool_size=settings.database.pool_size,
                max_overflow=settings.database.max_overflow,
                pool_timeout=settings.database.pool_timeout
            )
            self.Session = sessionmaker(bind=self.engine)
            logger.info(f"Connected to database: {self.database_url}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def get_multi_criteria_scores(self, plan_ids: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Retrieve multi-criteria scores for plans.
        
        Args:
            plan_ids: Optional list of plan IDs to filter by
            
        Returns:
            DataFrame with columns: plan_id, criterion, score, weight, normalized_score
        """
        query = """
        SELECT 
            plan_id,
            criterion_name as criterion,
            score,
            weight,
            normalized_score,
            category
        FROM multi_criteria_scores
        """
        
        params = {}
        if plan_ids:
            query += " WHERE plan_id IN :plan_ids"
            params["plan_ids"] = tuple(plan_ids)
        
        query += " ORDER BY plan_id, criterion_name"
        
        try:
            df = pd.read_sql_query(query, self.database_url, params=params)
            return df
        except Exception as e:
            logger.error(f"Error retrieving multi-criteria scores: {e}")
            return pd.DataFrame()
    
    def get_plans_metadata(self) -> pd.DataFrame:
        """
        Retrieve plans metadata including basic information and status.
        
        Returns:
            DataFrame with plan metadata
        """
        query = """
        SELECT 
            plan_id,
            plan_name,
            description,
            created_date,
            modified_date,
            status,
            total_score,
            rank_position
        FROM plans_metadata
        ORDER BY rank_position ASC
        """
        
        try:
            df = pd.read_sql_query(query, self.database_url)
            return df
        except Exception as e:
            logger.error(f"Error retrieving plans metadata: {e}")
            return pd.DataFrame()
    
    def get_evidence_data(self, plan_ids: Optional[List[str]] = None, 
                         evidence_types: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Retrieve evidence data for visualization.
        
        Args:
            plan_ids: Optional list of plan IDs to filter by
            evidence_types: Optional list of evidence types to filter by
            
        Returns:
            DataFrame with evidence data
        """
        query = """
        SELECT 
            e.evidence_id,
            e.plan_id,
            e.evidence_type,
            e.source_type,
            e.confidence_level,
            e.relevance_score,
            e.created_date,
            e.summary,
            e.metadata,
            p.plan_name
        FROM evidence e
        JOIN plans_metadata p ON e.plan_id = p.plan_id
        WHERE 1=1
        """
        
        params = {}
        if plan_ids:
            query += " AND e.plan_id IN :plan_ids"
            params["plan_ids"] = tuple(plan_ids)
        
        if evidence_types:
            query += " AND e.evidence_type IN :evidence_types"
            params["evidence_types"] = tuple(evidence_types)
        
        query += " ORDER BY e.relevance_score DESC, e.created_date DESC"
        
        try:
            df = pd.read_sql_query(query, self.database_url, params=params)
            return df
        except Exception as e:
            logger.error(f"Error retrieving evidence data: {e}")
            return pd.DataFrame()
    
    def get_dimensional_filters(self) -> Dict[str, List[str]]:
        """
        Get available filter options for dimensional filtering.
        
        Returns:
            Dictionary with filter categories and their available values
        """
        filters = {}
        
        try:
            # Get available criteria
            criteria_query = "SELECT DISTINCT criterion_name FROM multi_criteria_scores ORDER BY criterion_name"
            criteria_df = pd.read_sql_query(criteria_query, self.database_url)
            filters["criteria"] = criteria_df["criterion_name"].tolist()
            
            # Get available categories
            category_query = "SELECT DISTINCT category FROM multi_criteria_scores WHERE category IS NOT NULL ORDER BY category"
            category_df = pd.read_sql_query(category_query, self.database_url)
            filters["categories"] = category_df["category"].tolist()
            
            # Get available evidence types
            evidence_query = "SELECT DISTINCT evidence_type FROM evidence ORDER BY evidence_type"
            evidence_df = pd.read_sql_query(evidence_query, self.database_url)
            filters["evidence_types"] = evidence_df["evidence_type"].tolist()
            
            # Get available source types
            source_query = "SELECT DISTINCT source_type FROM evidence ORDER BY source_type"
            source_df = pd.read_sql_query(source_query, self.database_url)
            filters["source_types"] = source_df["source_type"].tolist()
                
        except Exception as e:
            logger.error(f"Error retrieving dimensional filters: {e}")
            
        return filters
    
    def get_aggregated_scores(self, group_by: str = "category") -> pd.DataFrame:
        """
        Get aggregated scores for overview visualizations.
        
        Args:
            group_by: Field to group by ('category', 'criterion', etc.)
            
        Returns:
            DataFrame with aggregated scores
        """
        if group_by not in ["category", "criterion_name", "plan_id"]:
            group_by = "category"
        
        query = f"""
        SELECT 
            {group_by},
            AVG(normalized_score) as avg_score,
            COUNT(*) as count,
            MIN(normalized_score) as min_score,
            MAX(normalized_score) as max_score,
            STDDEV(normalized_score) as std_score
        FROM multi_criteria_scores
        WHERE {group_by} IS NOT NULL
        GROUP BY {group_by}
        ORDER BY avg_score DESC
        """
        
        try:
            df = pd.read_sql_query(query, self.database_url)
            return df
        except Exception as e:
            logger.error(f"Error retrieving aggregated scores: {e}")
            return pd.DataFrame()