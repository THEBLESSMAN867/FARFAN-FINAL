# dashboard/utils/data_processing.py
import asyncio
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import hashlib
import json
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN, HDBSCAN
from sklearn.manifold import TSNE
import umap
from prophet import Prophet
from scipy import stats
import networkx as nx
from concurrent.futures import ThreadPoolExecutor
import dask.dataframe as dd
import redis
from collections import deque, defaultdict
import websocket
import threading
import logging

logger = logging.getLogger(__name__)

@dataclass
class ProcessingConfig:
    """Configuración para el procesador de datos"""
    cache_ttl: int = 300
    max_buffer_size: int = 10000
    anomaly_threshold: float = 0.1
    clustering_min_samples: int = 5
    parallelization_threshold: int = 1000
    websocket_url: str = "ws://localhost:8000/ws"

class OLAPCube:
    """Cubo OLAP virtual para agregaciones multidimensionales"""
    
    def __init__(self, data: pd.DataFrame):
        self.data = data
        self.dimensions = {}
        self.measures = {}
        self._build_cube()
    
    def _build_cube(self):
        """Construye las estructuras del cubo OLAP"""
        for col in self.data.columns:
            if self.data[col].dtype in ['object', 'category']:
                self.dimensions[col] = self.data[col].unique()
            elif np.issubdtype(self.data[col].dtype, np.number):
                self.measures[col] = {
                    'sum': self.data[col].sum(),
                    'avg': self.data[col].mean(),
                    'count': self.data[col].count(),
                    'min': self.data[col].min(),
                    'max': self.data[col].max()
                }
    
    def drill_down(self, dimension: str, value: Any) -> 'OLAPCube':
        """Drill down en una dimensión específica"""
        filtered_data = self.data[self.data[dimension] == value]
        return OLAPCube(filtered_data)
    
    def roll_up(self, dimensions: List[str]) -> pd.DataFrame:
        """Agrupa por las dimensiones especificadas"""
        if not dimensions:
            return self.data
        
        numeric_cols = self.data.select_dtypes(include=[np.number]).columns
        return self.data.groupby(dimensions)[numeric_cols].agg(['sum', 'mean', 'count'])

class StreamingAggregator:
    """Agregador streaming para datos en tiempo real"""
    
    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self.buffer = deque(maxlen=window_size)
        self.aggregations = defaultdict(lambda: defaultdict(float))
        self.watermark = None
    
    def add_event(self, event: Dict[str, Any]):
        """Añade un evento al buffer"""
        event['timestamp'] = pd.Timestamp(event.get('timestamp', datetime.now()))
        self.buffer.append(event)
        self._update_watermark()
        self._compute_aggregations()
    
    def _update_watermark(self):
        """Actualiza el watermark para manejar eventos tardíos"""
        if self.buffer:
            timestamps = [e['timestamp'] for e in self.buffer]
            self.watermark = max(timestamps) - timedelta(seconds=30)  # 30s tolerance
    
    def _compute_aggregations(self):
        """Computa agregaciones en ventana deslizante"""
        current_window = [e for e in self.buffer 
                         if e['timestamp'] >= self.watermark] if self.watermark else list(self.buffer)
        
        if not current_window:
            return
        
        df = pd.DataFrame(current_window)
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            self.aggregations[col].update({
                'sum': df[col].sum(),
                'mean': df[col].mean(),
                'count': len(df),
                'std': df[col].std()
            })

class CacheManager:
    """Gestor de caché inteligente con invalidación por eventos"""
    
    def __init__(self, redis_client=None):
        self.redis_client = redis_client or redis.Redis()
        self.local_cache = {}
        self.cache_stats = defaultdict(int)
        self.event_subscriptions = defaultdict(set)
    
    def get(self, key: str) -> Optional[Any]:
        """Obtiene un valor del caché"""
        self.cache_stats['gets'] += 1
        
        # Intenta caché local primero
        if key in self.local_cache:
            self.cache_stats['local_hits'] += 1
            return self.local_cache[key]
        
        # Luego Redis
        try:
            value = self.redis_client.get(key)
            if value:
                self.cache_stats['redis_hits'] += 1
                deserialized = json.loads(value)
                self.local_cache[key] = deserialized
                return deserialized
        except Exception as e:
            logger.error(f"Redis error: {e}")
        
        self.cache_stats['misses'] += 1
        return None
    
    def set(self, key: str, value: Any, ttl: int = 300, events: List[str] = None):
        """Establece un valor en el caché"""
        serialized = json.dumps(value, default=str)
        
        # Caché local
        self.local_cache[key] = value
        
        # Redis con TTL
        try:
            self.redis_client.setex(key, ttl, serialized)
        except Exception as e:
            logger.error(f"Redis error: {e}")
        
        # Registra suscripciones a eventos
        if events:
            for event in events:
                self.event_subscriptions[event].add(key)
    
    def invalidate_by_event(self, event: str):
        """Invalida caché basado en eventos"""
        keys_to_invalidate = self.event_subscriptions.get(event, set())
        
        for key in keys_to_invalidate:
            self.local_cache.pop(key, None)
            try:
                self.redis_client.delete(key)
            except Exception as e:
                logger.error(f"Redis error: {e}")
        
        # Limpia suscripciones
        self.event_subscriptions[event].clear()

class AdvancedDataProcessor:
    """Procesador avanzado de datos con todas las capacidades requeridas"""
    
    def __init__(self, config: ProcessingConfig):
        self.config = config
        self.cache = CacheManager()
        self.streaming_agg = StreamingAggregator()
        self.anomaly_detector = IsolationForest(contamination=config.anomaly_threshold)
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.ws_client = None
        self._setup_websocket()
    
    def _setup_websocket(self):
        """Configura conexión WebSocket para datos real-time"""
        def on_message(ws, message):
            try:
                event = json.loads(message)
                self.streaming_agg.add_event(event)
                
                # Invalida caché relacionado
                if 'event_type' in event:
                    self.cache.invalidate_by_event(event['event_type'])
                    
            except Exception as e:
                logger.error(f"WebSocket message error: {e}")
        
        def on_error(ws, error):
            logger.error(f"WebSocket error: {error}")
        
        def run_ws():
            try:
                self.ws_client = websocket.WebSocketApp(
                    self.config.websocket_url,
                    on_message=on_message,
                    on_error=on_error
                )
                self.ws_client.run_forever()
            except Exception as e:
                logger.error(f"WebSocket connection error: {e}")
        
        threading.Thread(target=run_ws, daemon=True).start()
    
    def create_olap_cube(self, data: pd.DataFrame) -> OLAPCube:
        """Crea un cubo OLAP para análisis multidimensional"""
        cache_key = f"olap_cube_{self._hash_dataframe(data)}"
        
        cached = self.cache.get(cache_key)
        if cached:
            return OLAPCube(pd.DataFrame(cached))
        
        cube = OLAPCube(data)
        self.cache.set(cache_key, data.to_dict(), events=['data_update'])
        
        return cube
    
    def detect_anomalies(self, data: pd.DataFrame, columns: List[str] = None) -> pd.Series:
        """Detecta anomalías usando Isolation Forest"""
        cache_key = f"anomalies_{self._hash_dataframe(data)}_{hash(tuple(columns or []))}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return pd.Series(cached)
        
        if columns is None:
            columns = data.select_dtypes(include=[np.number]).columns.tolist()
        
        if not columns or data.empty:
            return pd.Series([], dtype=bool)
        
        features = data[columns].fillna(0)
        anomalies = self.anomaly_detector.fit_predict(features) == -1
        
        self.cache.set(cache_key, anomalies.tolist(), events=['model_update'])
        
        return pd.Series(anomalies, index=data.index)
    
    def cluster_evidences(self, data: pd.DataFrame, 
                         features: List[str],
                         algorithm: str = 'hdbscan') -> pd.Series:
        """Clustering dinámico de evidencias"""
        cache_key = f"clusters_{algorithm}_{self._hash_dataframe(data)}_{hash(tuple(features))}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return pd.Series(cached)
        
        if data.empty or not features:
            return pd.Series([], dtype=int)
        
        X = data[features].fillna(0)
        
        if algorithm.lower() == 'hdbscan':
            clusterer = HDBSCAN(min_cluster_size=self.config.clustering_min_samples)
        else:
            clusterer = DBSCAN(min_samples=self.config.clustering_min_samples)
        
        clusters = clusterer.fit_predict(X)
        
        self.cache.set(cache_key, clusters.tolist(), events=['clustering_update'])
        
        return pd.Series(clusters, index=data.index)
    
    def forecast_scores(self, data: pd.DataFrame, 
                       date_col: str, 
                       value_col: str,
                       periods: int = 30) -> pd.DataFrame:
        """Análisis de series temporales con Prophet"""
        cache_key = f"forecast_{date_col}_{value_col}_{periods}_{self._hash_dataframe(data)}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return pd.DataFrame(cached)
        
        if data.empty or date_col not in data.columns or value_col not in data.columns:
            return pd.DataFrame()
        
        # Prepara datos para Prophet
        prophet_data = data[[date_col, value_col]].copy()
        prophet_data.columns = ['ds', 'y']
        prophet_data = prophet_data.dropna()
        
        if len(prophet_data) < 10:  # Mínimo para Prophet
            return pd.DataFrame()
        
        try:
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=True
            )
            model.fit(prophet_data)
            
            future = model.make_future_dataframe(periods=periods)
            forecast = model.predict(future)
            
            result = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(periods)
            
            self.cache.set(cache_key, result.to_dict(), ttl=3600, events=['forecast_update'])
            
            return result
            
        except Exception as e:
            logger.error(f"Prophet forecasting error: {e}")
            return pd.DataFrame()
    
    def reduce_dimensions(self, data: pd.DataFrame, 
                         features: List[str],
                         method: str = 'umap',
                         n_components: int = 2) -> pd.DataFrame:
        """Reducción dimensional para visualización"""
        cache_key = f"dimred_{method}_{n_components}_{self._hash_dataframe(data)}_{hash(tuple(features))}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return pd.DataFrame(cached)
        
        if data.empty or not features:
            return pd.DataFrame()
        
        X = data[features].fillna(0)
        
        if method.lower() == 'umap':
            reducer = umap.UMAP(n_components=n_components, random_state=42)
        else:  # t-SNE
            reducer = TSNE(n_components=n_components, random_state=42)
        
        try:
            reduced = reducer.fit_transform(X)
            
            result = pd.DataFrame(
                reduced,
                columns=[f'{method.upper()}_{i+1}' for i in range(n_components)],
                index=data.index
            )
            
            self.cache.set(cache_key, result.to_dict(), events=['dimred_update'])
            
            return result
            
        except Exception as e:
            logger.error(f"Dimension reduction error: {e}")
            return pd.DataFrame()
    
    def compute_correlations(self, data: pd.DataFrame, method: str = 'pearson') -> pd.DataFrame:
        """Calcula correlaciones y análisis de causalidad"""
        cache_key = f"correlations_{method}_{self._hash_dataframe(data)}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return pd.DataFrame(cached)
        
        numeric_data = data.select_dtypes(include=[np.number])
        
        if numeric_data.empty:
            return pd.DataFrame()
        
        try:
            if method == 'partial':
                # Correlaciones parciales
                from sklearn.covariance import GraphicalLassoCV
                model = GraphicalLassoCV()
                model.fit(numeric_data.fillna(0))
                corr_matrix = pd.DataFrame(
                    -model.precision_,
                    index=numeric_data.columns,
                    columns=numeric_data.columns
                )
            else:
                corr_matrix = numeric_data.corr(method=method)
            
            self.cache.set(cache_key, corr_matrix.to_dict(), events=['correlation_update'])
            
            return corr_matrix
            
        except Exception as e:
            logger.error(f"Correlation computation error: {e}")
            return pd.DataFrame()
    
    def sliding_window_metrics(self, data: pd.DataFrame,
                              date_col: str,
                              value_cols: List[str],
                              window_size: str = '7D') -> pd.DataFrame:
        """Métricas con ventanas deslizantes temporales"""
        cache_key = f"sliding_{window_size}_{date_col}_{hash(tuple(value_cols))}_{self._hash_dataframe(data)}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return pd.DataFrame(cached)
        
        if data.empty or date_col not in data.columns:
            return pd.DataFrame()
        
        try:
            data_sorted = data.sort_values(date_col)
            data_sorted.set_index(date_col, inplace=True)
            
            results = {}
            
            for col in value_cols:
                if col in data_sorted.columns:
                    rolling = data_sorted[col].rolling(window_size)
                    results[f'{col}_mean'] = rolling.mean()
                    results[f'{col}_std'] = rolling.std()
                    results[f'{col}_min'] = rolling.min()
                    results[f'{col}_max'] = rolling.max()
            
            result_df = pd.DataFrame(results)
            
            self.cache.set(cache_key, result_df.to_dict(), events=['metrics_update'])
            
            return result_df
            
        except Exception as e:
            logger.error(f"Sliding window metrics error: {e}")
            return pd.DataFrame()
    
    def process_incremental(self, new_data: pd.DataFrame, 
                           existing_results: Dict[str, Any]) -> Dict[str, Any]:
        """Procesamiento incremental que solo recalcula lo necesario"""
        if new_data.empty:
            return existing_results
        
        # Detecta qué métricas necesitan recálculo
        metrics_to_update = self._detect_stale_metrics(new_data, existing_results)
        
        updated_results = existing_results.copy()
        
        for metric in metrics_to_update:
            if metric == 'anomalies':
                updated_results['anomalies'] = self.detect_anomalies(new_data)
            elif metric == 'clusters':
                updated_results['clusters'] = self.cluster_evidences(
                    new_data, 
                    new_data.select_dtypes(include=[np.number]).columns.tolist()
                )
            # Añadir más métricas según necesidad
        
        return updated_results
    
    def _detect_stale_metrics(self, new_data: pd.DataFrame, 
                            existing_results: Dict[str, Any]) -> List[str]:
        """Detecta qué métricas necesitan actualización"""
        stale_metrics = []
        
        # Lógica simple: si hay nuevos datos, recalcular anomalías y clusters
        if not new_data.empty:
            stale_metrics.extend(['anomalies', 'clusters'])
        
        return stale_metrics
    
    def _hash_dataframe(self, df: pd.DataFrame) -> str:
        """Genera hash único para un DataFrame"""
        return hashlib.md5(
            pd.util.hash_pandas_object(df, index=True).values
        ).hexdigest()

# dashboard/components/evidence_viz.py
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, callback, Input, Output, State
import dash_cytoscape as cyto
import networkx as nx
from typing import Dict, List, Any
import pandas as pd
import numpy as np

class EvidenceVisualizer:
    """Visualizador avanzado de evidencias"""
    
    def __init__(self):
        self.color_schemes = {
            'default': px.colors.qualitative.Plotly,
            'severity': ['#2ecc71', '#f39c12', '#e74c3c'],
            'confidence': px.colors.sequential.Viridis
        }
    
    def create_knowledge_graph(self, evidences: pd.DataFrame,
                              relationships: pd.DataFrame) -> dcc.Graph:
        """Crea un grafo de conocimiento interactivo"""
        
        # Construye el grafo con NetworkX
        G = nx.Graph()
        
        # Añade nodos (evidencias)
        for _, evidence in evidences.iterrows():
            G.add_node(
                evidence['id'],
                label=evidence.get('title', ''),
                type='evidence',
                score=evidence.get('score', 0),
                category=evidence.get('category', 'unknown')
            )
        
        # Añade aristas (relaciones)
        for _, rel in relationships.iterrows():
            G.add_edge(
                rel['source'],
                rel['target'],
                weight=rel.get('strength', 1),
                type=rel.get('type', 'related')
            )
        
        # Calcula layout
        pos = nx.spring_layout(G, k=1, iterations=50)
        
        # Prepara elementos para Cytoscape
        elements = []
        
        # Nodos
        for node_id, data in G.nodes(data=True):
            elements.append({
                'data': {
                    'id': node_id,
                    'label': data.get('label', node_id),
                    'score': data.get('score', 0),
                    'category': data.get('category', 'unknown')
                },
                'position': {
                    'x': pos[node_id][0] * 300,
                    'y': pos[node_id][1] * 300
                }
            })
        
        # Aristas
        for source, target, data in G.edges(data=True):
            elements.append({
                'data': {
                    'source': source,
                    'target': target,
                    'weight': data.get('weight', 1),
                    'type': data.get('type', 'related')
                }
            })
        
        # Componente Cytoscape
        return cyto.Cytoscape(
            id='knowledge-graph',
            elements=elements,
            style={'width': '100%', 'height': '600px'},
            stylesheet=[
                {
                    'selector': 'node',
                    'style': {
                        'content': 'data(label)',
                        'text-valign': 'center',
                        'color': 'white',
                        'text-outline-width': 2,
                        'text-outline-color': 'black',
                        'background-color': 'mapData(score, 0, 1, blue, red)',
                        'width': 'mapData(score, 0, 1, 20, 60)',
                        'height': 'mapData(score, 0, 1, 20, 60)'
                    }
                },
                {
                    'selector': 'edge',
                    'style': {
                        'width': 'mapData(weight, 0, 1, 1, 6)',
                        'line-color': '#666',
                        'target-arrow-color': '#666',
                        'target-arrow-shape': 'triangle'
                    }
                }
            ],
            layout={'name': 'preset'}
        )
    
    def create_temporal_heatmap(self, data: pd.DataFrame,
                               date_col: str = 'date',
                               category_col: str = 'category',
                               value_col: str = 'score') -> dcc.Graph:
        """Crea heatmap temporal de actividad"""
        
        if data.empty:
            return dcc.Graph(figure=go.Figure())
        
        # Prepara datos para heatmap
        pivot_data = data.pivot_table(
            index=category_col,
            columns=data[date_col].dt.date,
            values=value_col,
            aggfunc='mean',
            fill_value=0
        )
        
        fig = go.Figure(data=go.Heatmap(
            z=pivot_data.values,
            x=pivot_data.columns,
            y=pivot_data.index,
            colorscale='Viridis',
            showscale=True,
            hoverongaps=False
        ))
        
        fig.update_layout(
            title='Actividad Temporal de Evidencias',
            xaxis_title='Fecha',
            yaxis_title='Categoría',
            height=400
        )
        
        return dcc.Graph(figure=fig, id='temporal-heatmap')
    
    def create_sankey_flow(self, flow_data: pd.DataFrame) -> dcc.Graph:
        """Crea diagrama Sankey para flujo de evidencias"""
        
        # Prepara datos para Sankey
        sources = flow_data['source'].unique()
        targets = flow_data['target'].unique()
        all_nodes = list(set(list(sources) + list(targets)))
        
        node_dict = {node: i for i, node in enumerate(all_nodes)}
        
        fig = go.Figure(data=[go.Sankey(
            node=dict(
                pad=15,
                thickness=20,
                line=dict(color="black", width=0.5),
                label=all_nodes,
                color="blue"
            ),
            link=dict(
                source=[node_dict[src] for src in flow_data['source']],
                target=[node_dict[tgt] for tgt in flow_data['target']],
                value=flow_data['value'].tolist()
            )
        )])
        
        fig.update_layout(
            title_text="Flujo de Evidencias",
            font_size=10,
            height=500
        )
        
        return dcc.Graph(figure=fig, id='sankey-flow')
    
    def create_treemap(self, data: pd.DataFrame,
                      path_cols: List[str],
                      value_col: str = 'count') -> dcc.Graph:
        """Crea treemap jerárquico"""
        
        fig = px.treemap(
            data,
            path=path_cols,
            values=value_col,
            color=value_col,
            color_continuous_scale='RdYlBu',
            title='Distribución Jerárquica de Evidencias'
        )
        
        fig.update_layout(height=500)
        
        return dcc.Graph(figure=fig, id='evidence-treemap')
    
    def create_brushing_linked_charts(self, data: pd.DataFrame) -> html.Div:
        """Crea visualizaciones con brushing & linking"""
        
        # Scatter plot principal
        scatter_fig = px.scatter(
            data,
            x='confidence',
            y='relevance',
            color='category',
            size='importance',
            hover_data=['title'],
            title='Confianza vs Relevancia'
        )
        
        # Histograma de scores
        hist_fig = px.histogram(
            data,
            x='score',
            nbins=20,
            title='Distribución de Scores'
        )
        
        return html.Div([
            dcc.Graph(figure=scatter_fig, id='scatter-plot'),
            dcc.Graph(figure=hist_fig, id='score-histogram')
        ])

# dashboard/components/score_display.py
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from dash import dcc, html
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional

class ScoreDisplayComponents:
    """Componentes avanzados para mostrar puntuaciones"""
    
    def create_gauge_chart(self, value: float, 
                          title: str = "Score",
                          min_val: float = 0,
                          max_val: float = 100,
                          thresholds: Dict[str, float] = None) -> dcc.Graph:
        """Gauge chart radial con zonas de color"""
        
        if thresholds is None:
            thresholds = {'red': 30, 'yellow': 70, 'green': 100}
        
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=value,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': title},
            delta={'reference': (min_val + max_val) / 2},
            gauge={
                'axis': {'range': [min_val, max_val]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [min_val, thresholds['red']], 'color': "lightgray"},
                    {'range': [thresholds['red'], thresholds['yellow']], 'color': "gray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': thresholds['green']
                }
            }
        ))
        
        fig.update_layout(height=300)
        
        return dcc.Graph(figure=fig)
    
    def create_bullet_chart(self, actual: float,
                           target: float,
                           historical: float,
                           title: str = "Métrica") -> dcc.Graph:
        """Bullet chart comparativo"""
        
        fig = go.Figure()
        
        # Barra de rendimiento actual
        fig.add_trace(go.Bar(
            y=[title],
            x=[actual],
            orientation='h',
            marker=dict(color='steelblue'),
            name='Actual'
        ))
        
        # Línea de objetivo
        fig.add_shape(
            type="line",
            x0=target, y0=-0.4, x1=target, y1=0.4,
            line=dict(color="red", width=3),
        )
        
        # Marca histórica
        fig.add_shape(
            type="line",
            x0=historical, y0=-0.3, x1=historical, y1=0.3,
            line=dict(color="orange", width=2, dash="dash"),
        )
        
        fig.update_layout(
            title=f"{title}: {actual} (Target: {target})",
            xaxis_title="Valor",
            showlegend=False,
            height=200
        )
        
        return dcc.Graph(figure=fig)
    
    def create_sparklines(self, data: pd.DataFrame,
                         value_col: str = 'value',
                         date_col: str = 'date') -> dcc.Graph:
        """Sparklines embebidas"""
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data[date_col],
            y=data[value_col],
            mode='lines',
            line=dict(color='blue', width=1),
            showlegend=False
        ))
        
        fig.update_layout(
            height=50,
            margin=dict(l=0, r=0, t=0, b=0),
            xaxis=dict(showgrid=False, showticklabels=False),
            yaxis=dict(showgrid=False, showticklabels=False)
        )
        
        return dcc.Graph(figure=fig)
    
    def create_score_cards(self, metrics: Dict[str, Dict[str, float]]) -> html.Div:
        """Score cards con KPIs y deltas"""
        
        cards = []
        
        for metric_name, metric_data in metrics.items():
            current = metric_data.get('current', 0)
            previous = metric_data.get('previous', 0)
            delta = ((current - previous) / previous * 100) if previous != 0 else 0
            
            delta_color = 'green' if delta > 0 else 'red' if delta < 0 else 'gray'
            delta_icon = '↑' if delta > 0 else '↓' if delta < 0 else '→'
            
            card = html.Div([
                html.H4(metric_name, style={'margin': '0', 'color': '#333'}),
                html.H2(f"{current:.2f}", style={'margin': '5px 0', 'color': '#2c3e50'}),
                html.P([
                    html.Span(delta_icon, style={'color': delta_color, 'font-weight': 'bold'}),
                    f" {delta:+.1f}%"
                ], style={'margin': '0', 'color': delta_color})
            ], style={
                'border': '1px solid #ddd',
                'border-radius': '8px',
                'padding': '15px',
                'margin': '5px',
                'background': 'white',
                'box-shadow': '0 2px 4px rgba(0,0,0,0.1)',
                'text-align': 'center',
                'min-width': '150px'
            })
            
            cards.append(card)
        
        return html.Div(cards, style={
            'display': 'flex',
            'flex-wrap': 'wrap',
            'gap': '10px',
            'justify-content': 'space-around'
        })
    
    def create_radar_chart(self, data: Dict[str, float],
                          title: str = "Score Multidimensional") -> dcc.Graph:
        """Radar/Spider chart para scoring multidimensional"""
        
        categories = list(data.keys())
        values = list(data.values())
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=categories,
            fill='toself',
            name='Scores'
        ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, max(values) * 1.1]
                )
            ),
            showlegend=False,
            title=title
        )
        
        return dcc.Graph(figure=fig)
    
    def create_forecast_bands(self, forecast_data: pd.DataFrame) -> dcc.Graph:
        """Bandas de forecasting con intervalos de confianza"""
        
        fig = go.Figure()
        
        # Línea principal de predicción
        fig.add_trace(go.Scatter(
            x=forecast_data['date'],
            y=forecast_data['yhat'],
            mode='lines',
            name='Predicción',
            line=dict(color='blue')
        ))
        
        # Banda de confianza superior
        fig.add_trace(go.Scatter(
            x=forecast_data['date'],
            y=forecast_data['yhat_upper'],
            mode='lines',
            line=dict(width=0),
            showlegend=False
        ))
        
        # Banda de confianza inferior
        fig.add_trace(go.Scatter(
            x=forecast_data['date'],
            y=forecast_data['yhat_lower'],
            mode='lines',
            line=dict(width=0),
            fill='tonexty',
            fillcolor='rgba(0,100,80,0.2)',
            name='Intervalo de Confianza'
        ))
        
        fig.update_layout(
            title='Predicción con Intervalos de Confianza',
            xaxis_title='Fecha',
            yaxis_title='Score'
        )
        
        return dcc.Graph(figure=fig)
    
    def create_shap_waterfall(self, shap_values: Dict[str, float],
                             base_value: float = 0) -> dcc.Graph:
        """Waterfall chart para valores SHAP"""
        
        features = list(shap_values.keys())
        values = list(shap_values.values())
        
        # Calcula posiciones para el waterfall
        cumulative = [base_value]
        for val in values:
            cumulative.append(cumulative[-1] + val)
        
        fig = go.Figure()
        
        # Valor base
        fig.add_trace(go.Bar(
            x=['Base'],
            y=[base_value],
            name='Base Value',
            marker_color='gray'
        ))
        
        # Contribuciones de features
        for i, (feature, value) in enumerate(zip(features, values)):
            color = 'green' if value > 0 else 'red'
            fig.add_trace(go.Bar(
                x=[feature],
                y=[value],
                base=cumulative[i],
                name=feature,
                marker_color=color
            ))
        
        # Valor final
        fig.add_trace(go.Bar(
            x=['Final'],
            y=[cumulative[-1]],
            name='Final Prediction',
            marker_color='blue'
        ))
        
        fig.update_layout(
            title='Explicabilidad SHAP - Contribuciones de Features',
            xaxis_title='Features',
            yaxis_title='Contribución al Score',
            showlegend=False
        )
        
        return dcc.Graph(figure=fig)

# dashboard/layouts/overview.py
import dash
from dash import dcc, html, callback, Input, Output, State
import dash_bootstrap_components as dbc
from typing import Dict, Any, List
import json

class OverviewLayout:
    """Layout principal del dashboard con estructura responsive"""
    
    def __init__(self):
        self.themes = {
            'light': {
                'bg_primary': '#ffffff',
                'bg_secondary': '#f8f9fa',
                'text_primary': '#212529',
                'text_secondary': '#6c757d',
                'accent': '#007bff'
            },
            'dark': {
                'bg_primary': '#1a1a1a',
                'bg_secondary': '#2d2d2d',
                'text_primary': '#ffffff',
                'text_secondary': '#cccccc',
                'accent': '#4dabf7'
            }
        }
        self.current_theme = 'light'
    
    def create_header(self) -> html.Div:
        """Crea el header con filtros globales y controles"""
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    html.H1("Dashboard PDT", className="mb-0"),
                    html.Small("Sistema de Evaluación Avanzada", className="text-muted")
                ], width=3),
                
                dbc.Col([
                    dbc.InputGroup([
                        dbc.Input(
                            id="global-search",
                            placeholder="Buscar evidencias, documentos...",
                            type="search"
                        ),
                        dbc.Button("🔍", id="search-btn", color="primary")
                    ])
                ], width=4),
                
                dbc.Col([
                    dbc.ButtonGroup([
                        dbc.Button("📊", id="analytics-btn", color="outline-primary"),
                        dbc.Button("🔔", id="notifications-btn", color="outline-secondary"),
                        dbc.Button("⚙️", id="settings-btn", color="outline-secondary"),
                        dbc.Button("🌓", id="theme-toggle", color="outline-secondary")
                    ])
                ], width=2),
                
                dbc.Col([
                    dbc.DropdownMenu([
                        dbc.DropdownMenuItem("Perfil", href="#"),
                        dbc.DropdownMenuItem("Configuración", href="#"),
                        dbc.DropdownMenuItem(divider=True),
                        dbc.DropdownMenuItem("Cerrar Sesión", href="#")
                    ], label="Usuario", right=True)
                ], width=3)
            ], className="align-items-center")
        ], id="header", className="p-3 bg-white border-bottom sticky-top")
    
    def create_filters_bar(self) -> html.Div:
        """Barra de filtros globales"""
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    html.Label("Período:", className="form-label"),
                    dcc.DatePickerRange(
                        id='date-range-picker',
                        start_date_placeholder_text="Inicio",
                        end_date_placeholder_text="Fin",
                        display_format='DD/MM/YYYY'
                    )
                ], width=3),
                
                dbc.Col([
                    html.Label("Tenant:", className="form-label"),
                    dcc.Dropdown(
                        id='tenant-dropdown',
                        placeholder="Seleccionar tenant...",
                        multi=True
                    )
                ], width=2),
                
                dbc.Col([
                    html.Label("Tipo Documento:", className="form-label"),
                    dcc.Dropdown(
                        id='doctype-dropdown',
                        placeholder="Todos los tipos...",
                        multi=True
                    )
                ], width=2),
                
                dbc.Col([
                    html.Label("Score Range:", className="form-label"),
                    dcc.RangeSlider(
                        id='score-range-slider',
                        min=0, max=100, step=5,
                        marks={i: str(i) for i in range(0, 101, 20)},
                        value=[0, 100]
                    )
                ], width=3),
                
                dbc.Col([
                    html.Br(),
                    dbc.ButtonGroup([
                        dbc.Button("Aplicar", id="apply-filters", color="primary"),
                        dbc.Button("Limpiar", id="clear-filters", color="outline-secondary")
                    ])
                ], width=2)
            ])
        ], id="filters-bar", className="p-3 bg-light border-bottom")
    
    def create_metrics_bar(self) -> html.Div:
        """Barra de métricas principales"""
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("1,234", className="card-title text-primary"),
                            html.P("Evidencias Totales", className="card-text"),
                            html.Small("↑ 5.2% vs ayer", className="text-success")
                        ])
                    ], color="light")
                ], width=2),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("87.5", className="card-title text-info"),
                            html.P("Score Promedio", className="card-text"),
                            html.Small("↓ 2.1% vs semana", className="text-warning")
                        ])
                    ], color="light")
                ], width=2),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("42", className="card-title text-danger"),
                            html.P("Anomalías Detectadas", className="card-text"),
                            html.Small("↑ 12% vs promedio", className="text-danger")
                        ])
                    ], color="light")
                ], width=2),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("98.7%", className="card-title text-success"),
                            html.P("Disponibilidad Sistema", className="card-text"),
                            html.Small("SLA: 99.9%", className="text-muted")
                        ])
                    ], color="light")
                ], width=2),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("156ms", className="card-title text-warning"),
                            html.P("Tiempo Respuesta", className="card-text"),
                            html.Small("Target: <100ms", className="text-muted")
                        ])
                    ], color="light")
                ], width=2),
                
                dbc.Col([
                    dbc.Button("Ver Alertas", color="outline-danger", size="sm", className="mt-2")
                ], width=2)
            ])
        ], id="metrics-bar", className="p-3")
    
    def create_main_workspace(self) -> html.Div:
        """Workspace principal personalizable"""
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    # Panel de navegación lateral
                    html.Div([
                        html.H5("Navegación", className="mb-3"),
                        dbc.Nav([
                            dbc.NavItem(dbc.NavLink("Overview", href="#", active=True)),
                            dbc.NavItem(dbc.NavLink("Evidencias", href="#")),
                            dbc.NavItem(dbc.NavLink("Análisis", href="#")),
                            dbc.NavItem(dbc.NavLink("Reportes", href="#")),
                            dbc.NavItem(dbc.NavLink("Configuración", href="#"))
                        ], vertical=True),
                        
                        html.Hr(),
                        
                        html.H6("Documentos Recientes", className="mb-2"),
                        html.Div(id="recent-docs"),
                        
                        html.Hr(),
                        
                        html.H6("Filtros Rápidos", className="mb-2"),
                        html.Div([
                            dbc.Badge("Alta Prioridad", color="danger", className="me-1 mb-1"),
                            dbc.Badge("Pendiente Review", color="warning", className="me-1 mb-1"),
                            dbc.Badge("Completado", color="success", className="me-1 mb-1")
                        ])
                    ], className="p-3 bg-light rounded")
                ], width=2),
                
                dbc.Col([
                    # Área principal de contenido
                    html.Div([
                        # Toolbar de workspace
                        html.Div([
                            dbc.ButtonGroup([
                                dbc.Button("📊", id="add-chart", size="sm", color="outline-primary"),
                                dbc.Button("📈", id="add-metric", size="sm", color="outline-primary"),
                                dbc.Button("🗂️", id="add-table", size="sm", color="outline-primary"),
                                dbc.Button("💾", id="save-layout", size="sm", color="outline-success")
                            ], className="me-2"),
                            
                            dbc.DropdownMenu([
                                dbc.DropdownMenuItem("Layout Analyst"),
                                dbc.DropdownMenuItem("Layout Manager"),
                                dbc.DropdownMenuItem("Layout Auditor"),
                                dbc.DropdownMenuItem(divider=True),
                                dbc.DropdownMenuItem("Personalizar...")
                            ], label="Layouts", size="sm")
                        ], className="d-flex justify-content-between align-items-center mb-3"),
                        
                        # Grid de widgets personalizable
                        html.Div([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Score Trends"),
                                        dbc.CardBody([
                                            dcc.Graph(id="score-trends-chart")
                                        ])
                                    ])
                                ], width=8),
                                
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Top Evidencias"),
                                        dbc.CardBody([
                                            html.Div(id="top-evidences-list")
                                        ])
                                    ])
                                ], width=4)
                            ], className="mb-3"),
                            
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Distribución por Categoría"),
                                        dbc.CardBody([
                                            dcc.Graph(id="category-distribution")
                                        ])
                                    ])
                                ], width=6),
                                
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Anomalías Recientes"),
                                        dbc.CardBody([
                                            html.Div(id="anomalies-table")
                                        ])
                                    ])
                                ], width=6)
                            ])
                        ], id="widgets-grid")
                    ])
                ], width=10)
            ])
        ], id="main-workspace", className="p-3")
    
    def create_layout(self) -> html.Div:
        """Crea el layout completo responsive"""
        
        return html.Div([
            # Stores para estado global
            dcc.Store(id='global-state', data={}),
            dcc.Store(id='theme-state', data={'current': self.current_theme}),
            dcc.Store(id='user-preferences', data={}),
            
            # Intervalos para actualizaciones real-time
            dcc.Interval(id='realtime-interval', interval=5000, n_intervals=0),
            dcc.Interval(id='metrics-interval', interval=30000, n_intervals=0),
            
            # Layout principal
            self.create_header(),
            self.create_filters_bar(),
            self.create_metrics_bar(),
            self.create_main_workspace(),
            
            # Modal para configuraciones
            dbc.Modal([
                dbc.ModalHeader("Configuración del Dashboard"),
                dbc.ModalBody([
                    html.Div(id="settings-content")
                ]),
                dbc.ModalFooter([
                    dbc.Button("Guardar", id="save-settings", color="primary"),
                    dbc.Button("Cancelar", id="close-settings", color="secondary")
                ])
            ], id="settings-modal"),
            
            # Toast para notificaciones
            html.Div(id="notifications-container", style={
                'position': 'fixed',
                'top': '20px',
                'right': '20px',
                'zIndex': 9999
            })
        ], id="app-container")

# dashboard/layouts/evidence_explorer.py
from dash import dcc, html, callback, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
from typing import Dict, List, Any
import pandas as pd

class EvidenceExplorerLayout:
    """Layout para exploración avanzada de evidencias"""
    
    def create_search_interface(self) -> html.Div:
        """Interfaz de búsqueda avanzada estilo Kibana"""
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5("Búsqueda Avanzada", className="mb-0"),
                    dbc.ButtonGroup([
                        dbc.Button("Query Builder", size="sm", color="primary"),
                        dbc.Button("Templates", size="sm", color="outline-secondary"),
                        dbc.Button("History", size="sm", color="outline-secondary")
                    ], className="float-end")
                ]),
                dbc.CardBody([
                    # Query builder visual
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Select(
                                    id="query-field",
                                    options=[
                                        {"label": "Título", "value": "title"},
                                        {"label": "Contenido", "value": "content"},
                                        {"label": "Score", "value": "score"},
                                        {"label": "Categoría", "value": "category"}
                                    ],
                                    value="title"
                                )
                            ], width=3),
                            
                            dbc.Col([
                                dbc.Select(
                                    id="query-operator",
                                    options=[
                                        {"label": "contiene", "value": "contains"},
                                        {"label": "igual a", "value": "equals"},
                                        {"label": "mayor que", "value": "gt"},
                                        {"label": "menor que", "value": "lt"}
                                    ],
                                    value="contains"
                                )
                            ], width=2),
                            
                            dbc.Col([
                                dbc.Input(
                                    id="query-value",
                                    placeholder="Valor a buscar..."
                                )
                            ], width=4),
                            
                            dbc.Col([
                                dbc.ButtonGroup([
                                    dbc.Button("+", id="add-condition", size="sm", color="success"),
                                    dbc.Button("🔍", id="execute-query", size="sm", color="primary")
                                ])
                            ], width=3)
                        ], className="mb-2"),
                        
                        # Condiciones adicionales
                        html.Div(id="query-conditions"),
                        
                        # Query DSL preview
                        dbc.Collapse([
                            html.Div([
                                html.H6("Query Preview:"),
                                html.Pre(id="query-preview", className="bg-light p-2 rounded")
                            ])
                        ], id="query-preview-collapse")
                    ])
                ])
            ], className="mb-3"),
            
            # Faceted filters
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Filtros por Facetas"),
                        dbc.CardBody([
                            html.Div(id="faceted-filters")
                        ])
                    ])
                ], width=3),
                
                dbc.Col([
                    # Área de resultados
                    html.Div(id="search-results-area")
                ], width=9)
            ])
        ])
    
    def create_results_views(self) -> html.Div:
        """Diferentes vistas de resultados"""
        
        return html.Div([
            # Toolbar de vistas
            dbc.ButtonGroup([
                dbc.Button("📋", id="cards-view-btn", color="primary", size="sm"),
                dbc.Button("📊", id="table-view-btn", color="outline-primary", size="sm"),
                dbc.Button("⏱️", id="timeline-view-btn", color="outline-primary", size="sm"),
                dbc.Button("🗺️", id="map-view-btn", color="outline-primary", size="sm"),
                dbc.Button("🕸️", id="graph-view-btn", color="outline-primary", size="sm")
            ], className="mb-3"),
            
            # Configuración de vista
            dbc.Collapse([
                dbc.Card([
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.Label("Ordenar por:"),
                                dbc.Select(
                                    id="sort-field",
                                    options=[
                                        {"label": "Relevancia", "value": "relevance"},
                                        {"label": "Score", "value": "score"},
                                        {"label": "Fecha", "value": "date"}
                                    ]
                                )
                            ], width=3),
                            
                            dbc.Col([
                                html.Label("Elementos por página:"),
                                dbc.Select(
                                    id="page-size",
                                    options=[
                                        {"label": "10", "value": 10},
                                        {"label": "25", "value": 25},
                                        {"label": "50", "value": 50}
                                    ],
                                    value=25
                                )
                            ], width=3),
                            
                            dbc.Col([
                                html.Label("Campos visibles:"),
                                dcc.Dropdown(
                                    id="visible-columns",
                                    multi=True,
                                    placeholder="Seleccionar campos..."
                                )
                            ], width=6)
                        ])
                    ])
                ])
            ], id="view-config-collapse"),
            
            # Contenedor de resultados
            html.Div(id="results-container")
        ])
    
    def create_analysis_workspace(self) -> html.Div:
        """Workspace de análisis con panels divididos"""
        
        return html.Div([
            dbc.Row([
                # Panel principal de evidencias
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader([
                            "Evidencias Seleccionadas",
                            dbc.ButtonGroup([
                                dbc.Button("📌", id="pin-evidence", size="sm"),
                                dbc.Button("📋", id="compare-evidence", size="sm"),
                                dbc.Button("📤", id="export-evidence", size="sm")
                            ], className="float-end")
                        ]),
                        dbc.CardBody([
                            html.Div(id="selected-evidences")
                        ])
                    ])
                ], width=8),
                
                # Panel de análisis
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Análisis"),
                        dbc.CardBody([
                            dbc.Tabs([
                                dbc.Tab(label="Estadísticas", tab_id="stats-tab"),
                                dbc.Tab(label="Correlaciones", tab_id="corr-tab"),
                                dbc.Tab(label="Clustering", tab_id="cluster-tab"),
                                dbc.Tab(label="Notebook", tab_id="notebook-tab")
                            ], id="analysis-tabs", active_tab="stats-tab"),
                            
                            html.Div(id="analysis-content", className="mt-3")
                        ])
                    ])
                ], width=4)
            ], className="mb-3"),
            
            # Barra de herramientas inferior
            dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.ButtonGroup([
                                dbc.Button("Generar Reporte", color="success"),
                                dbc.Button("Exportar Dataset", color="primary"),
                                dbc.Button("Compartir Workspace", color="info")
                            ])
                        ], width=6),
                        
                        dbc.Col([
                            html.Div([
                                html.Strong("Items seleccionados: "),
                                html.Span("0", id="selected-count"),
                                html.Span(" | "),
                                html.Strong("Total: "),
                                html.Span("0", id="total-count")
                            ], className="text-end")
                        ], width=6)
                    ])
                ])
            ])
        ])
    
    def create_layout(self) -> html.Div:
        """Layout completo del explorador"""
        
        return html.Div([
            # Header del explorador
            html.Div([
                html.H2("Explorador de Evidencias"),
                html.P("Búsqueda, análisis y exploración avanzada de evidencias")
            ], className="mb-4"),
            
            # Pestañas principales
            dbc.Tabs([
                dbc.Tab(
                    label="Búsqueda",
                    tab_id="search-tab",
                    children=[self.create_search_interface()]
                ),
                dbc.Tab(
                    label="Resultados", 
                    tab_id="results-tab",
                    children=[self.create_results_views()]
                ),
                dbc.Tab(
                    label="Análisis",
                    tab_id="analysis-tab", 
                    children=[self.create_analysis_workspace()]
                )
            ], id="main-tabs", active_tab="search-tab"),
            
            html.Div(id="explorer-content", className="mt-3")
        ])

# dashboard/components/filters.py
from dash import dcc, html, callback, Input, Output, State
import dash_bootstrap_components as dbc
from typing import Dict, List, Any, Optional
import pandas as pd
import json
from datetime import datetime, timedelta

class AdvancedFilters:
    """Sistema de filtrado inteligente y contextual"""
    
    def __init__(self):
        self.filter_cache = {}
        self.user_preferences = {}
        self.filter_suggestions = []
    
    def create_contextual_filters(self, data_context: Dict[str, Any]) -> html.Div:
        """Crea filtros que se adaptan según el contexto de datos"""
        
        filters = []
        
        # Filtro temporal inteligente
        if 'has_temporal_data' in data_context:
            temporal_filter = self._create_temporal_filter(data_context)
            filters.append(temporal_filter)
        
        # Filtros categóricos dinámicos
        if 'categorical_fields' in data_context:
            for field in data_context['categorical_fields']:
                cat_filter = self._create_categorical_filter(field, data_context)
                filters.append(cat_filter)
        
        # Filtros numéricos con range sliders
        if 'numeric_fields' in data_context:
            for field in data_context['numeric_fields']:
                num_filter = self._create_numeric_filter(field, data_context)
                filters.append(num_filter)
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5("Filtros Contextuales", className="mb-0")
                        dbc.Button("📌", id="save-filters", size="sm", title="Guardar filtros"),
                        dbc.Button("🔄", id="reset-filters", size="sm", title="Resetear"),
                        dbc.Button("✨", id="suggest-filters", size="sm", title="Sugerir filtros")
                    ], className="float-end")
                ]),
                dbc.CardBody(filters)
            ])
        ])
    
    def _create_temporal_filter(self, context: Dict) -> html.Div:
        """Crea filtro temporal avanzado"""
        
        return html.Div([
            html.Label("Período Temporal", className="fw-bold"),
            dbc.ButtonGroup([
                dbc.Button("Hoy", id="filter-today", size="sm", outline=True),
                dbc.Button("7D", id="filter-week", size="sm", outline=True),
                dbc.Button("30D", id="filter-month", size="sm", outline=True),
                dbc.Button("Personalizado", id="filter-custom", size="sm", outline=True)
            ], className="mb-2"),
            
            dbc.Collapse([
                dcc.DatePickerRange(
                    id='custom-date-range',
                    start_date=datetime.now() - timedelta(days=30),
                    end_date=datetime.now(),
                    display_format='DD/MM/YYYY',
                    className="w-100"
                )
            ], id="custom-date-collapse")
        ], className="mb-3")
    
    def _create_categorical_filter(self, field: str, context: Dict) -> html.Div:
        """Crea filtro categórico con multi-select y búsqueda"""
        
        values = context.get(f'{field}_values', [])
        
        return html.Div([
            html.Label(field.replace('_', ' ').title(), className="fw-bold"),
            dcc.Dropdown(
                id=f'filter-{field}',
                options=[{'label': v, 'value': v} for v in values],
                multi=True,
                placeholder=f"Seleccionar {field}...",
                searchable=True,
                clearable=True
            )
        ], className="mb-3")
    
    def _create_numeric_filter(self, field: str, context: Dict) -> html.Div:
        """Crea filtro numérico con range slider"""
        
        min_val = context.get(f'{field}_min', 0)
        max_val = context.get(f'{field}_max', 100)
        
        return html.Div([
            html.Label(field.replace('_', ' ').title(), className="fw-bold"),
            dcc.RangeSlider(
                id=f'filter-{field}-range',
                min=min_val,
                max=max_val,
                step=(max_val - min_val) / 100,
                marks={
                    min_val: str(min_val),
                    max_val: str(max_val)
                },
                value=[min_val, max_val],
                tooltip={"placement": "bottom", "always_visible": True}
            )
        ], className="mb-3")
    
    def create_hierarchical_filters(self, hierarchy: Dict[str, List]) -> html.Div:
        """Crea filtros jerárquicos con dependencias"""
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader("Filtros Jerárquicos"),
                dbc.CardBody([
                    html.Div([
                        html.Label("Nivel 1", className="fw-bold"),
                        dcc.Dropdown(
                            id='hierarchy-level-1',
                            options=[{'label': k, 'value': k} for k in hierarchy.keys()],
                            placeholder="Seleccionar categoría principal..."
                        )
                    ], className="mb-3"),
                    
                    html.Div([
                        html.Label("Nivel 2", className="fw-bold"),
                        dcc.Dropdown(
                            id='hierarchy-level-2',
                            placeholder="Seleccionar subcategoría...",
                            disabled=True
                        )
                    ], className="mb-3"),
                    
                    html.Div([
                        html.Label("Nivel 3", className="fw-bold"),
                        dcc.Dropdown(
                            id='hierarchy-level-3',
                            placeholder="Seleccionar elemento...",
                            disabled=True
                        )
                    ])
                ])
            ])
        ])
    
    def create_query_dsl_builder(self) -> html.Div:
        """Constructor visual de queries DSL"""
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5("Constructor de Queries Avanzadas", className="mb-0"),
                    dbc.Button("Ayuda", size="sm", color="link", className="float-end")
                ]),
                dbc.CardBody([
                    # Grupos de condiciones
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Select(
                                    id="dsl-logical-op",
                                    options=[
                                        {"label": "AND", "value": "and"},
                                        {"label": "OR", "value": "or"},
                                        {"label": "NOT", "value": "not"}
                                    ],
                                    value="and"
                                )
                            ], width=2),
                            
                            dbc.Col([
                                html.Div(id="dsl-conditions", className="border rounded p-2")
                            ], width=8),
                            
                            dbc.Col([
                                dbc.Button("+ Condición", id="add-dsl-condition", 
                                         size="sm", color="success")
                            ], width=2)
                        ])
                    ], className="mb-3"),
                    
                    # Preview del query
                    html.Div([
                        html.H6("Query generado:"),
                        html.Pre(
                            id="dsl-query-preview",
                            className="bg-light p-2 rounded",
                            style={"font-family": "monospace", "font-size": "12px"}
                        )
                    ])
                ])
            ])
        ])
    
    def create_saved_filter_sets(self) -> html.Div:
        """Gestión de conjuntos de filtros guardados"""
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader("Filtros Guardados"),
                dbc.CardBody([
                    dbc.ListGroup([
                        dbc.ListGroupItem([
                            html.Div([
                                html.Strong("Análisis Q1 2024"),
                                dbc.Badge("5 filtros", color="info", className="ms-2")
                            ]),
                            html.Small("Última vez: hace 2 días", className="text-muted"),
                            dbc.ButtonGroup([
                                dbc.Button("Aplicar", size="sm", color="primary"),
                                dbc.Button("📤", size="sm", color="outline-secondary"),
                                dbc.Button("🗑️", size="sm", color="outline-danger")
                            ], className="float-end", size="sm")
                        ]),
                        
                        dbc.ListGroupItem([
                            html.Div([
                                html.Strong("Evidencias Críticas"),
                                dbc.Badge("3 filtros", color="warning", className="ms-2")
                            ]),
                            html.Small("Última vez: hace 1 semana", className="text-muted")
                        ]),
                        
                        dbc.ListGroupItem([
                            html.Div([
                                html.Strong("Revisión Mensual"),
                                dbc.Badge("8 filtros", color="success", className="ms-2")
                            ]),
                            html.Small("Última vez: hace 1 mes", className="text-muted")
                        ])
                    ])
                ])
            ])
        ])
    
    def create_ml_filter_suggestions(self, user_behavior: Dict) -> html.Div:
        """Sugerencias de filtros basadas en ML"""
        
        suggestions = self._generate_suggestions(user_behavior)
        
        return html.Div([
            dbc.Alert([
                html.H6("💡 Filtros Sugeridos", className="alert-heading"),
                html.Hr(),
                html.Div([
                    dbc.Badge(
                        suggestion,
                        color="primary",
                        className="me-2 mb-2",
                        style={"cursor": "pointer"}
                    ) for suggestion in suggestions
                ])
            ], color="info", dismissible=True)
        ])
    
    def _generate_suggestions(self, behavior: Dict) -> List[str]:
        """Genera sugerencias inteligentes de filtros"""
        
        suggestions = []
        
        # Basado en hora del día
        current_hour = datetime.now().hour
        if 9 <= current_hour < 12:
            suggestions.append("Documentos de hoy")
        elif 14 <= current_hour < 17:
            suggestions.append("Pendientes de revisión")
        
        # Basado en filtros frecuentes
        if 'frequent_filters' in behavior:
            for filter_name in behavior['frequent_filters'][:3]:
                suggestions.append(filter_name)
        
        # Basado en contexto actual
        if 'current_view' in behavior:
            if behavior['current_view'] == 'anomalies':
                suggestions.append("Score < 50")
                suggestions.append("Última semana")
        
        return suggestions[:5]  # Máximo 5 sugerencias
    
    def create_performance_indicator(self) -> html.Div:
        """Indicador de performance de filtros"""
        
        return html.Div([
            dbc.Progress([
                dbc.Progress(value=25, color="success", bar=True),
                dbc.Progress(value=50, color="warning", bar=True),
                dbc.Progress(value=25, color="danger", bar=True)
            ], className="mb-2"),
            html.Small([
                "Tiempo estimado: ",
                html.Strong("< 100ms", className="text-success"),
                " | Registros: ",
                html.Strong("1,234")
            ], className="text-muted")
        ])
    
    def create_regex_filter(self) -> html.Div:
        """Filtro avanzado con expresiones regulares"""
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader("Filtro Regex (Usuarios Avanzados)"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Input(
                                id="regex-pattern",
                                placeholder="Patrón regex...",
                                type="text"
                            )
                        ], width=8),
                        
                        dbc.Col([
                            dbc.Select(
                                id="regex-field",
                                options=[
                                    {"label": "Título", "value": "title"},
                                    {"label": "Contenido", "value": "content"},
                                    {"label": "Todos", "value": "all"}
                                ]
                            )
                        ], width=4)
                    ]),
                    
                    html.Div([
                        dbc.FormText("Ejemplo: ^[A-Z]{3}-\\d{4}$ para códigos como ABC-1234")
                    ])
                ])
            ])
        ])
    
    def create_composite_filter_layout(self) -> html.Div:
        """Layout completo con todos los tipos de filtros"""
        
        return html.Div([
            dbc.Row([
                # Panel izquierdo - Filtros principales
                dbc.Col([
                    self.create_contextual_filters({
                        'has_temporal_data': True,
                        'categorical_fields': ['category', 'status', 'priority'],
                        'numeric_fields': ['score', 'confidence'],
                        'category_values': ['A', 'B', 'C'],
                        'status_values': ['Active', 'Pending', 'Completed'],
                        'priority_values': ['High', 'Medium', 'Low'],
                        'score_min': 0,
                        'score_max': 100,
                        'confidence_min': 0,
                        'confidence_max': 1
                    }),
                    
                    html.Hr(),
                    
                    self.create_saved_filter_sets(),
                    
                    html.Hr(),
                    
                    self.create_performance_indicator()
                ], width=3),
                
                # Panel central - Constructor de queries
                dbc.Col([
                    self.create_query_dsl_builder(),
                    
                    html.Hr(),
                    
                    self.create_ml_filter_suggestions({
                        'current_view': 'anomalies',
                        'frequent_filters': ['Score > 75', 'Last 7 days', 'Category: A']
                    })
                ], width=6),
                
                # Panel derecho - Filtros avanzados
                dbc.Col([
                    self.create_hierarchical_filters({
                        'Normativa': ['ISO', 'GDPR', 'SOX'],
                        'Proceso': ['Ingesta', 'Análisis', 'Reporte'],
                        'Departamento': ['IT', 'Legal', 'Finanzas']
                    }),
                    
                    html.Hr(),
                    
                    self.create_regex_filter()
                ], width=3)
            ])
        ])
                        
