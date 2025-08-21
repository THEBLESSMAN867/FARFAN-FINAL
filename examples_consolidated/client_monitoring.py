#!/usr/bin/env python3
"""
System monitoring example for the PDT Client Library.

This example demonstrates:
- Health monitoring
- Performance metrics collection
- Alerting and notifications
- Dashboard data generation
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass, asdict

from pdt_client import PDTClient, AuthConfig
from pdt_client.exceptions import PDTClientError, PDTAPIError
from farfan.schemas.api_models import SystemStatusResponse


@dataclass
class SystemAlert:
    """System alert definition."""
    severity: str  # 'info', 'warning', 'error', 'critical'
    message: str
    timestamp: datetime
    metric_name: Optional[str] = None
    current_value: Optional[float] = None
    threshold: Optional[float] = None


@dataclass
class MonitoringConfig:
    """Configuration for system monitoring."""
    check_interval_seconds: int = 30
    history_retention_hours: int = 24
    alerts_enabled: bool = True
    
    # Thresholds for alerts
    queue_length_warning: int = 100
    queue_length_critical: int = 500
    processing_time_warning: float = 300.0  # seconds
    processing_time_critical: float = 600.0
    error_rate_warning: float = 0.05  # 5%
    error_rate_critical: float = 0.15  # 15%
    memory_usage_warning: float = 0.80  # 80%
    memory_usage_critical: float = 0.95  # 95%


class SystemMonitor:
    """
    Comprehensive system monitoring for PDT processing infrastructure.
    
    Features:
    - Real-time health monitoring
    - Performance metrics collection
    - Alerting based on thresholds
    - Historical data tracking
    - Report generation
    """
    
    def __init__(self, client: PDTClient, config: MonitoringConfig):
        self.client = client
        self.config = config
        self.logger = self._setup_logger()
        
        # Data storage
        self.metrics_history: List[Dict[str, Any]] = []
        self.alerts_history: List[SystemAlert] = []
        self.system_events: List[Dict[str, Any]] = []
        
        # Monitoring state
        self.is_monitoring = False
        self.last_status: Optional[SystemStatusResponse] = None
        self.start_time = datetime.now()
    
    def _setup_logger(self) -> logging.Logger:
        """Setup monitoring logger."""
        logger = logging.getLogger('SystemMonitor')
        logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    async def start_monitoring(self):
        """Start continuous system monitoring."""
        self.is_monitoring = True
        self.logger.info("🔍 Starting system monitoring...")
        
        try:
            while self.is_monitoring:
                await self._perform_monitoring_cycle()
                await asyncio.sleep(self.config.check_interval_seconds)
                
        except KeyboardInterrupt:
            self.logger.info("⏹️  Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"💥 Monitoring error: {e}")
            raise
        finally:
            self.is_monitoring = False
    
    def stop_monitoring(self):
        """Stop monitoring."""
        self.is_monitoring = False
        self.logger.info("🛑 Stopping system monitoring...")
    
    async def _perform_monitoring_cycle(self):
        """Perform single monitoring cycle."""
        cycle_start = time.time()
        
        try:
            # Collect system metrics
            current_status = await self._collect_system_metrics()
            
            # Store metrics
            self._store_metrics(current_status)
            
            # Check alerts
            if self.config.alerts_enabled:
                await self._check_alerts(current_status)
            
            # Clean old data
            self._cleanup_old_data()
            
            cycle_duration = time.time() - cycle_start
            self.logger.debug(f"Monitoring cycle completed in {cycle_duration:.2f}s")
            
        except Exception as e:
            self.logger.error(f"❌ Monitoring cycle failed: {e}")
            
            # Record system event
            self.system_events.append({
                'timestamp': datetime.now(),
                'type': 'monitoring_error',
                'message': str(e)
            })
    
    async def _collect_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics."""
        metrics = {
            'timestamp': datetime.now(),
            'health_status': 'unknown',
            'system_status': None,
            'custom_metrics': {}
        }
        
        try:
            # Basic health check
            health = self.client.get_health_check()
            metrics['health_status'] = health.get('status', 'unknown')
            
            # System status
            system_status = self.client.get_system_status()
            metrics['system_status'] = system_status
            
            # Custom metrics from API
            try:
                custom_metrics = self.client.get_metrics(
                    start_time=(datetime.now() - timedelta(minutes=5)).isoformat(),
                    end_time=datetime.now().isoformat()
                )
                metrics['custom_metrics'] = custom_metrics
            except PDTAPIError:
                # Metrics endpoint might not be available
                pass
            
            self.logger.debug(f"✅ Metrics collected: {metrics['health_status']}")
            
        except PDTClientError as e:
            self.logger.warning(f"⚠️  Metrics collection partially failed: {e}")
            metrics['collection_error'] = str(e)
        
        return metrics
    
    def _store_metrics(self, metrics: Dict[str, Any]):
        """Store metrics in history."""
        self.metrics_history.append(metrics)
        
        # Keep only recent data
        cutoff_time = datetime.now() - timedelta(hours=self.config.history_retention_hours)
        self.metrics_history = [
            m for m in self.metrics_history 
            if m['timestamp'] > cutoff_time
        ]
    
    async def _check_alerts(self, current_metrics: Dict[str, Any]):
        """Check for alert conditions."""
        alerts = []
        
        system_status = current_metrics.get('system_status')
        if not system_status:
            return
        
        # Queue length alerts
        queue_length = system_status.processing_queue_length
        if queue_length >= self.config.queue_length_critical:
            alerts.append(SystemAlert(
                severity='critical',
                message=f'Processing queue critically high: {queue_length} items',
                timestamp=datetime.now(),
                metric_name='queue_length',
                current_value=queue_length,
                threshold=self.config.queue_length_critical
            ))
        elif queue_length >= self.config.queue_length_warning:
            alerts.append(SystemAlert(
                severity='warning',
                message=f'Processing queue high: {queue_length} items',
                timestamp=datetime.now(),
                metric_name='queue_length',
                current_value=queue_length,
                threshold=self.config.queue_length_warning
            ))
        
        # Worker availability
        if system_status.available_workers == 0:
            alerts.append(SystemAlert(
                severity='critical',
                message='No workers available for processing',
                timestamp=datetime.now(),
                metric_name='available_workers',
                current_value=0,
                threshold=1
            ))
        elif system_status.available_workers <= 2:
            alerts.append(SystemAlert(
                severity='warning',
                message=f'Low worker count: {system_status.available_workers} available',
                timestamp=datetime.now(),
                metric_name='available_workers',
                current_value=system_status.available_workers,
                threshold=2
            ))
        
        # Processing time alerts
        avg_processing_time = system_status.average_processing_time_seconds
        if avg_processing_time >= self.config.processing_time_critical:
            alerts.append(SystemAlert(
                severity='critical',
                message=f'Average processing time critically high: {avg_processing_time:.1f}s',
                timestamp=datetime.now(),
                metric_name='avg_processing_time',
                current_value=avg_processing_time,
                threshold=self.config.processing_time_critical
            ))
        elif avg_processing_time >= self.config.processing_time_warning:
            alerts.append(SystemAlert(
                severity='warning',
                message=f'Average processing time high: {avg_processing_time:.1f}s',
                timestamp=datetime.now(),
                metric_name='avg_processing_time',
                current_value=avg_processing_time,
                threshold=self.config.processing_time_warning
            ))
        
        # Error rate alerts
        if hasattr(system_status, 'error_rate') and system_status.error_rate:
            error_rate = system_status.error_rate
            if error_rate >= self.config.error_rate_critical:
                alerts.append(SystemAlert(
                    severity='critical',
                    message=f'Error rate critically high: {error_rate:.1%}',
                    timestamp=datetime.now(),
                    metric_name='error_rate',
                    current_value=error_rate,
                    threshold=self.config.error_rate_critical
                ))
            elif error_rate >= self.config.error_rate_warning:
                alerts.append(SystemAlert(
                    severity='warning',
                    message=f'Error rate high: {error_rate:.1%}',
                    timestamp=datetime.now(),
                    metric_name='error_rate',
                    current_value=error_rate,
                    threshold=self.config.error_rate_warning
                ))
        
        # Process and store alerts
        for alert in alerts:
            await self._handle_alert(alert)
    
    async def _handle_alert(self, alert: SystemAlert):
        """Handle system alert."""
        # Store alert
        self.alerts_history.append(alert)
        
        # Log alert
        log_level = {
            'info': logging.INFO,
            'warning': logging.WARNING, 
            'error': logging.ERROR,
            'critical': logging.CRITICAL
        }.get(alert.severity, logging.INFO)
        
        self.logger.log(log_level, f"🚨 ALERT [{alert.severity.upper()}]: {alert.message}")
        
        # Additional alert handling could go here:
        # - Send notifications
        # - Write to external monitoring systems
        # - Trigger automated responses
    
    def _cleanup_old_data(self):
        """Clean up old monitoring data."""
        cutoff_time = datetime.now() - timedelta(hours=self.config.history_retention_hours)
        
        # Clean alerts
        self.alerts_history = [
            alert for alert in self.alerts_history 
            if alert.timestamp > cutoff_time
        ]
        
        # Clean events
        self.system_events = [
            event for event in self.system_events
            if event['timestamp'] > cutoff_time
        ]
    
    def generate_monitoring_report(self) -> Dict[str, Any]:
        """Generate comprehensive monitoring report."""
        now = datetime.now()
        monitoring_duration = now - self.start_time
        
        # Calculate uptime statistics
        recent_metrics = [
            m for m in self.metrics_history
            if m['timestamp'] > (now - timedelta(hours=1))
        ]
        
        healthy_checks = sum(
            1 for m in recent_metrics 
            if m.get('health_status') == 'healthy'
        )
        total_checks = len(recent_metrics)
        uptime_percentage = (healthy_checks / total_checks * 100) if total_checks > 0 else 0
        
        # Alert statistics
        recent_alerts = [
            alert for alert in self.alerts_history
            if alert.timestamp > (now - timedelta(hours=1))
        ]
        
        alert_summary = {}
        for alert in recent_alerts:
            severity = alert.severity
            alert_summary[severity] = alert_summary.get(severity, 0) + 1
        
        # Performance trends
        performance_trends = self._calculate_performance_trends()
        
        report = {
            'report_generated_at': now.isoformat(),
            'monitoring_duration': str(monitoring_duration),
            'monitoring_summary': {
                'total_monitoring_cycles': len(self.metrics_history),
                'uptime_percentage': round(uptime_percentage, 2),
                'total_alerts': len(self.alerts_history),
                'recent_alerts_1h': len(recent_alerts),
                'alert_breakdown': alert_summary
            },
            'current_status': {
                'health_status': self.metrics_history[-1]['health_status'] if self.metrics_history else 'unknown',
                'system_status': self.metrics_history[-1]['system_status'] if self.metrics_history else None
            },
            'performance_trends': performance_trends,
            'recent_alerts': [
                {
                    'severity': alert.severity,
                    'message': alert.message,
                    'timestamp': alert.timestamp.isoformat(),
                    'metric_name': alert.metric_name,
                    'current_value': alert.current_value,
                    'threshold': alert.threshold
                }
                for alert in recent_alerts[-10:]  # Last 10 alerts
            ],
            'system_events': [
                {
                    **event,
                    'timestamp': event['timestamp'].isoformat()
                }
                for event in self.system_events[-20:]  # Last 20 events
            ]
        }
        
        return report
    
    def _calculate_performance_trends(self) -> Dict[str, Any]:
        """Calculate performance trends from historical data."""
        if len(self.metrics_history) < 2:
            return {}
        
        # Get metrics from last hour and previous hour for comparison
        now = datetime.now()
        last_hour_metrics = [
            m for m in self.metrics_history
            if now - timedelta(hours=1) <= m['timestamp'] <= now
        ]
        previous_hour_metrics = [
            m for m in self.metrics_history
            if now - timedelta(hours=2) <= m['timestamp'] <= now - timedelta(hours=1)
        ]
        
        trends = {}
        
        if last_hour_metrics and previous_hour_metrics:
            # Calculate average queue lengths
            last_hour_queue = [
                m['system_status'].processing_queue_length 
                for m in last_hour_metrics 
                if m.get('system_status')
            ]
            prev_hour_queue = [
                m['system_status'].processing_queue_length 
                for m in previous_hour_metrics 
                if m.get('system_status')
            ]
            
            if last_hour_queue and prev_hour_queue:
                avg_last_hour = sum(last_hour_queue) / len(last_hour_queue)
                avg_prev_hour = sum(prev_hour_queue) / len(prev_hour_queue)
                queue_trend = ((avg_last_hour - avg_prev_hour) / avg_prev_hour * 100) if avg_prev_hour > 0 else 0
                
                trends['queue_length_trend_percent'] = round(queue_trend, 2)
                trends['queue_length_current_avg'] = round(avg_last_hour, 1)
        
        return trends


async def monitoring_example():
    """Example of system monitoring usage."""
    
    # Setup client
    auth_config = AuthConfig(
        auth_type="token",
        token="your-api-token-here"  # Replace with actual token
    )
    
    client = PDTClient(
        base_url="http://localhost:8000",  # Replace with actual API URL
        auth=auth_config,
        timeout=30.0,
        debug=True
    )
    
    # Configure monitoring
    monitoring_config = MonitoringConfig(
        check_interval_seconds=15,  # Check every 15 seconds for demo
        history_retention_hours=2,   # Keep 2 hours of data for demo
        alerts_enabled=True,
        queue_length_warning=50,
        queue_length_critical=200,
        processing_time_warning=180.0,
        processing_time_critical=300.0
    )
    
    # Create monitor
    monitor = SystemMonitor(client, monitoring_config)
    
    try:
        # Start monitoring in background
        print("🔍 Starting system monitoring...")
        print("   Press Ctrl+C to stop and generate report")
        
        monitoring_task = asyncio.create_task(monitor.start_monitoring())
        
        # Let it run for a while (or until interrupted)
        await monitoring_task
        
    except KeyboardInterrupt:
        print("\\n⏹️  Stopping monitoring...")
        monitor.stop_monitoring()
        
        # Generate and display report
        print("\\n📊 Generating monitoring report...")
        report = monitor.generate_monitoring_report()
        
        # Display summary
        print("\\n" + "="*60)
        print("📋 MONITORING REPORT SUMMARY")
        print("="*60)
        print(f"Monitoring Duration: {report['monitoring_duration']}")
        print(f"Uptime: {report['monitoring_summary']['uptime_percentage']}%")
        print(f"Total Monitoring Cycles: {report['monitoring_summary']['total_monitoring_cycles']}")
        print(f"Total Alerts: {report['monitoring_summary']['total_alerts']}")
        
        if report['monitoring_summary']['alert_breakdown']:
            print("\\nAlert Breakdown:")
            for severity, count in report['monitoring_summary']['alert_breakdown'].items():
                print(f"   {severity.upper()}: {count}")
        
        # Show recent alerts
        if report['recent_alerts']:
            print("\\n🚨 Recent Alerts:")
            for alert in report['recent_alerts'][-5:]:  # Last 5 alerts
                print(f"   [{alert['severity'].upper()}] {alert['message']}")
        
        # Save detailed report
        report_file = f"monitoring_report_{int(time.time())}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\\n📄 Detailed report saved to: {report_file}")
    
    finally:
        client.close()


async def dashboard_data_example():
    """Example of collecting data for external dashboards."""
    
    auth_config = AuthConfig(
        auth_type="token",
        token="your-api-token-here"
    )
    
    client = PDTClient(
        base_url="http://localhost:8000",
        auth=auth_config,
        timeout=30.0
    )
    
    try:
        print("📊 Collecting dashboard data...")
        
        # Collect current status
        health = client.get_health_check()
        system_status = client.get_system_status()
        
        # Collect metrics for last 24 hours
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=24)
        
        metrics = client.get_metrics(
            start_time=start_time.isoformat(),
            end_time=end_time.isoformat()
        )
        
        # Format data for dashboard
        dashboard_data = {
            'timestamp': end_time.isoformat(),
            'status': {
                'health': health.get('status'),
                'queue_length': system_status.processing_queue_length,
                'available_workers': system_status.available_workers,
                'average_processing_time': system_status.average_processing_time_seconds
            },
            'metrics_24h': metrics,
            'kpis': {
                'documents_processed_24h': metrics.get('documents_processed', 0),
                'average_quality_score': metrics.get('avg_quality_score', 0),
                'total_processing_time_hours': metrics.get('total_processing_time', 0) / 3600,
                'error_rate_percent': metrics.get('error_rate', 0) * 100
            }
        }
        
        # Save dashboard data
        dashboard_file = "dashboard_data.json"
        with open(dashboard_file, 'w') as f:
            json.dump(dashboard_data, f, indent=2, default=str)
        
        print(f"✅ Dashboard data saved to: {dashboard_file}")
        print("\\n📈 Current Status:")
        print(f"   Health: {dashboard_data['status']['health']}")
        print(f"   Queue: {dashboard_data['status']['queue_length']} items")
        print(f"   Workers: {dashboard_data['status']['available_workers']} available")
        print(f"   Avg Processing Time: {dashboard_data['status']['average_processing_time']:.1f}s")
        
    except Exception as e:
        print(f"❌ Dashboard data collection failed: {e}")
    
    finally:
        client.close()


if __name__ == "__main__":
    print("PDT Client Library - System Monitoring Example")
    print("=" * 60)
    
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "dashboard":
        # Run dashboard data collection example
        asyncio.run(dashboard_data_example())
    else:
        # Run full monitoring example
        asyncio.run(monitoring_example())
    
    print("\\n🎉 Monitoring example completed!")