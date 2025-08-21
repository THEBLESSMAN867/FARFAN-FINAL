"""
Data export utilities for dashboard reports and visualizations.
"""

import pandas as pd
import json
import io
import base64
from typing import Dict, List, Optional, Any
import plotly.graph_objects as go
import plotly.io as pio
from datetime import datetime
from dashboard.data.connection import DatabaseConnection


class DashboardExporter:
    """Handles exporting dashboard data and visualizations."""
    
    def __init__(self):
        """Initialize the exporter."""
        self.db = DatabaseConnection()
    
    def export_scores_to_excel(self, plan_ids: Optional[List[str]] = None) -> bytes:
        """
        Export multi-criteria scores to Excel format.
        
        Args:
            plan_ids: Optional list of plan IDs to filter by
            
        Returns:
            Excel file as bytes
        """
        # Get data
        scores_df = self.db.get_multi_criteria_scores(plan_ids)
        plans_df = self.db.get_plans_metadata()
        
        # Create Excel writer
        output = io.BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Main scores sheet
            scores_df.to_excel(writer, sheet_name='Multi-Criteria Scores', index=False)
            
            # Plans metadata sheet
            plans_df.to_excel(writer, sheet_name='Plans Metadata', index=False)
            
            # Summary statistics sheet
            summary_stats = self._generate_summary_stats(scores_df)
            summary_df = pd.DataFrame.from_dict(summary_stats, orient='index')
            summary_df.to_excel(writer, sheet_name='Summary Statistics')
            
            # Pivot table for easy analysis
            if not scores_df.empty:
                pivot_df = scores_df.pivot_table(
                    index='plan_id', 
                    columns='criterion', 
                    values='normalized_score',
                    aggfunc='mean'
                )
                pivot_df.to_excel(writer, sheet_name='Scores Matrix')
        
        output.seek(0)
        return output.read()
    
    def export_evidence_to_csv(self, filters: Optional[Dict[str, Any]] = None) -> str:
        """
        Export evidence data to CSV format.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            CSV data as string
        """
        evidence_df = self.db.get_evidence_data()
        
        # Apply filters if provided
        if filters:
            evidence_df = self._apply_export_filters(evidence_df, filters)
        
        # Add quality score
        if not evidence_df.empty:
            evidence_df['quality_score'] = (
                evidence_df['confidence_level'] + evidence_df['relevance_score']
            ) / 2
        
        return evidence_df.to_csv(index=False)
    
    def export_visualization_as_image(self, figure: go.Figure, format: str = 'png', 
                                    width: int = 1200, height: int = 800) -> bytes:
        """
        Export Plotly figure as image.
        
        Args:
            figure: Plotly figure to export
            format: Image format ('png', 'jpg', 'svg', 'pdf')
            width: Image width in pixels
            height: Image height in pixels
            
        Returns:
            Image data as bytes
        """
        return pio.to_image(
            figure, 
            format=format, 
            width=width, 
            height=height,
            engine='orca'
        )
    
    def create_dashboard_report(self, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create comprehensive dashboard report.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            Dictionary containing report data and metadata
        """
        # Get data
        scores_df = self.db.get_multi_criteria_scores()
        plans_df = self.db.get_plans_metadata()
        evidence_df = self.db.get_evidence_data()
        
        # Apply filters
        if filters:
            scores_df = self._apply_export_filters(scores_df, filters)
            evidence_df = self._apply_export_filters(evidence_df, filters)
        
        # Generate report sections
        report = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'filters_applied': filters or {},
                'total_plans': len(plans_df),
                'filtered_plans': scores_df['plan_id'].nunique() if not scores_df.empty else 0,
                'total_evidence_items': len(evidence_df)
            },
            'executive_summary': self._create_executive_summary(scores_df, plans_df, evidence_df),
            'performance_analysis': self._create_performance_analysis(scores_df),
            'evidence_analysis': self._create_evidence_analysis(evidence_df),
            'recommendations': self._generate_recommendations(scores_df, plans_df)
        }
        
        return report
    
    def _apply_export_filters(self, df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
        """Apply filters to DataFrame for export."""
        filtered_df = df.copy()
        
        for filter_name, filter_value in filters.items():
            if filter_value and len(filter_value) > 0:
                if filter_name == 'plan_ids' and 'plan_id' in filtered_df.columns:
                    filtered_df = filtered_df[filtered_df['plan_id'].isin(filter_value)]
                elif filter_name == 'criteria' and 'criterion' in filtered_df.columns:
                    filtered_df = filtered_df[filtered_df['criterion'].isin(filter_value)]
                elif filter_name == 'evidence_types' and 'evidence_type' in filtered_df.columns:
                    filtered_df = filtered_df[filtered_df['evidence_type'].isin(filter_value)]
        
        return filtered_df
    
    def _generate_summary_stats(self, df: pd.DataFrame) -> Dict[str, float]:
        """Generate summary statistics for scores DataFrame."""
        if df.empty:
            return {}
        
        stats = {
            'total_plans': df['plan_id'].nunique(),
            'total_criteria': df['criterion'].nunique(),
            'avg_score': df['normalized_score'].mean(),
            'std_score': df['normalized_score'].std(),
            'min_score': df['normalized_score'].min(),
            'max_score': df['normalized_score'].max(),
            'median_score': df['normalized_score'].median()
        }
        
        return stats
    
    def _create_executive_summary(self, scores_df: pd.DataFrame, 
                                plans_df: pd.DataFrame, 
                                evidence_df: pd.DataFrame) -> Dict[str, Any]:
        """Create executive summary section."""
        summary = {
            'key_findings': [],
            'top_performing_plans': [],
            'critical_insights': []
        }
        
        if not scores_df.empty:
            # Top performing plans
            plan_scores = scores_df.groupby('plan_id')['normalized_score'].mean().sort_values(ascending=False).head(5)
            summary['top_performing_plans'] = [
                {'plan_id': plan_id, 'avg_score': score}
                for plan_id, score in plan_scores.items()
            ]
            
            # Key findings
            avg_score = scores_df['normalized_score'].mean()
            score_std = scores_df['normalized_score'].std()
            
            summary['key_findings'].append(f"Average performance score across all plans: {avg_score:.3f}")
            summary['key_findings'].append(f"Performance variability (std dev): {score_std:.3f}")
            
            if score_std > 0.2:
                summary['critical_insights'].append("High variability in performance suggests significant differences between plans")
            
            if avg_score < 0.5:
                summary['critical_insights'].append("Overall performance scores are below average, indicating potential areas for improvement")
        
        if not evidence_df.empty:
            avg_quality = ((evidence_df['confidence_level'] + evidence_df['relevance_score']) / 2).mean()
            summary['key_findings'].append(f"Average evidence quality score: {avg_quality:.3f}")
        
        return summary
    
    def _create_performance_analysis(self, scores_df: pd.DataFrame) -> Dict[str, Any]:
        """Create detailed performance analysis section."""
        analysis = {
            'criteria_performance': {},
            'plan_rankings': [],
            'performance_gaps': []
        }
        
        if not scores_df.empty:
            # Criteria performance
            criteria_stats = scores_df.groupby('criterion')['normalized_score'].agg(['mean', 'std', 'count']).to_dict('index')
            analysis['criteria_performance'] = criteria_stats
            
            # Plan rankings
            plan_avg_scores = scores_df.groupby('plan_id')['normalized_score'].mean().sort_values(ascending=False)
            analysis['plan_rankings'] = [
                {'plan_id': plan_id, 'average_score': score, 'rank': i+1}
                for i, (plan_id, score) in enumerate(plan_avg_scores.items())
            ]
            
            # Performance gaps
            top_score = plan_avg_scores.iloc[0]
            bottom_score = plan_avg_scores.iloc[-1]
            gap = top_score - bottom_score
            
            analysis['performance_gaps'] = [{
                'top_performer': plan_avg_scores.index[0],
                'top_score': top_score,
                'bottom_performer': plan_avg_scores.index[-1],
                'bottom_score': bottom_score,
                'performance_gap': gap
            }]
        
        return analysis
    
    def _create_evidence_analysis(self, evidence_df: pd.DataFrame) -> Dict[str, Any]:
        """Create evidence analysis section."""
        analysis = {
            'evidence_summary': {},
            'quality_metrics': {},
            'source_analysis': {}
        }
        
        if not evidence_df.empty:
            # Evidence summary
            analysis['evidence_summary'] = {
                'total_evidence_items': len(evidence_df),
                'evidence_types': evidence_df['evidence_type'].value_counts().to_dict(),
                'source_types': evidence_df['source_type'].value_counts().to_dict()
            }
            
            # Quality metrics
            analysis['quality_metrics'] = {
                'avg_confidence': evidence_df['confidence_level'].mean(),
                'avg_relevance': evidence_df['relevance_score'].mean(),
                'high_quality_items': len(evidence_df[
                    (evidence_df['confidence_level'] > 0.8) & 
                    (evidence_df['relevance_score'] > 0.8)
                ])
            }
            
            # Source analysis
            source_quality = evidence_df.groupby('source_type').agg({
                'confidence_level': 'mean',
                'relevance_score': 'mean'
            }).to_dict('index')
            analysis['source_analysis'] = source_quality
        
        return analysis
    
    def _generate_recommendations(self, scores_df: pd.DataFrame, 
                                plans_df: pd.DataFrame) -> List[str]:
        """Generate actionable recommendations based on analysis."""
        recommendations = []
        
        if not scores_df.empty:
            # Check for low-performing criteria
            criteria_avg = scores_df.groupby('criterion')['normalized_score'].mean()
            low_performing = criteria_avg[criteria_avg < 0.4]
            
            if not low_performing.empty:
                recommendations.append(
                    f"Focus improvement efforts on criteria with low performance: {', '.join(low_performing.index.tolist())}"
                )
            
            # Check for high variability
            criteria_std = scores_df.groupby('criterion')['normalized_score'].std()
            high_variability = criteria_std[criteria_std > 0.3]
            
            if not high_variability.empty:
                recommendations.append(
                    f"Investigate high variability in criteria: {', '.join(high_variability.index.tolist())}"
                )
            
            # Identify improvement opportunities
            plan_scores = scores_df.groupby('plan_id')['normalized_score'].mean()
            underperforming_plans = plan_scores[plan_scores < plan_scores.median()]
            
            if len(underperforming_plans) > 0:
                recommendations.append(
                    f"Consider targeted improvements for {len(underperforming_plans)} plans performing below median"
                )
        
        if not recommendations:
            recommendations.append("Overall performance appears satisfactory. Continue monitoring key metrics.")
        
        return recommendations