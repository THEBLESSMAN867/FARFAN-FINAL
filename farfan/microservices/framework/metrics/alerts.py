"""
Alerting system for SLO violations and performance threshold breaches.
"""

import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart

from .slo_sli import SLOStatus, SLOConfiguration, SLIThreshold

logger = logging.getLogger(__name__)

class AlertSeverity(str, Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertChannel(str, Enum):
    """Alert delivery channels"""
    EMAIL = "email"
    WEBHOOK = "webhook"
    SLACK = "slack"
    PAGERDUTY = "pagerduty"
    CONSOLE = "console"


class AlertStatus(str, Enum):
    """Alert status"""
    FIRING = "firing"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


@dataclass
class AlertRule:
    """Alert rule definition"""
    rule_id: str
    name: str
    description: str
    
    # Rule conditions
    metric_name: str
    condition: str  # e.g., "> 0.95", "< 0.1", "== 1"
    threshold: float
    evaluation_window: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    
    # Alert behavior
    severity: AlertSeverity = AlertSeverity.WARNING
    channels: List[AlertChannel] = field(default_factory=list)
    cooldown_period: timedelta = field(default_factory=lambda: timedelta(minutes=15))
    max_alerts_per_hour: int = 4
    
    # Template and formatting
    message_template: str = "Alert: {rule_name} - {metric_name} {condition} {threshold}"
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    
    # Escalation
    escalation_rules: List[str] = field(default_factory=list)  # Rule IDs to escalate to
    escalation_delay: timedelta = field(default_factory=lambda: timedelta(minutes=30))


@dataclass
class AlertInstance:
    """Active alert instance"""
    alert_id: str
    rule_id: str
    status: AlertStatus
    severity: AlertSeverity
    
    # Alert content
    title: str
    message: str
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    
    # Timing
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    
    # Delivery tracking
    sent_channels: List[AlertChannel] = field(default_factory=list)
    delivery_attempts: int = 0
    last_delivery_attempt: Optional[datetime] = None


@dataclass
class AlertChannelConfig:
    """Configuration for alert delivery channels"""
    channel_type: AlertChannel
    config: Dict[str, Any]
    enabled: bool = True
    rate_limit: Optional[int] = None  # Max alerts per hour
    
    # Retry configuration
    retry_attempts: int = 3
    retry_delay: timedelta = field(default_factory=lambda: timedelta(minutes=1))


# Alert delivery implementations

class EmailAlertSender:
    """Email alert sender"""
    
    def __init__(self, config: Dict[str, Any]):
        self.smtp_host = config.get("smtp_host", "localhost")
        self.smtp_port = config.get("smtp_port", 587)
        self.username = config.get("username")
        self.password = config.get("password")
        self.use_tls = config.get("use_tls", True)
        self.from_address = config.get("from_address")
        self.to_addresses = config.get("to_addresses", [])
    
    async def send_alert(self, alert: AlertInstance) -> bool:
        """Send alert via email"""
        try:
            msg = MimeMultipart()
            msg['From'] = self.from_address
            msg['To'] = ', '.join(self.to_addresses)
            msg['Subject'] = f"[{alert.severity.upper()}] {alert.title}"
            
            # Create HTML content
            html_content = self._create_html_content(alert)
            msg.attach(MimeText(html_content, 'html'))
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                if self.username and self.password:
                    server.login(self.username, self.password)
                server.send_message(msg)
            
            logger.info(f"Email alert sent for {alert.alert_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False
    
    def _create_html_content(self, alert: AlertInstance) -> str:
        """Create HTML email content"""
        severity_colors = {
            AlertSeverity.INFO: "#17a2b8",
            AlertSeverity.WARNING: "#ffc107",
            AlertSeverity.ERROR: "#fd7e14",
            AlertSeverity.CRITICAL: "#dc3545"
        }
        
        color = severity_colors.get(alert.severity, "#6c757d")
        
        html = f"""
        <html>
        <body>
            <div style="border-left: 4px solid {color}; padding-left: 20px;">
                <h2 style="color: {color};">[{alert.severity.upper()}] {alert.title}</h2>
                <p><strong>Alert ID:</strong> {alert.alert_id}</p>
                <p><strong>Created:</strong> {alert.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
                <p><strong>Status:</strong> {alert.status.upper()}</p>
                
                <h3>Message</h3>
                <p>{alert.message}</p>
                
                <h3>Labels</h3>
                <ul>
        """
        
        for key, value in alert.labels.items():
            html += f"<li><strong>{key}:</strong> {value}</li>"
        
        html += """
                </ul>
                
                <h3>Annotations</h3>
                <ul>
        """
        
        for key, value in alert.annotations.items():
            html += f"<li><strong>{key}:</strong> {value}</li>"
        
        html += """
                </ul>
            </div>
        </body>
        </html>
        """
        
        return html


class WebhookAlertSender:
    """Webhook alert sender"""
    
    def __init__(self, config: Dict[str, Any]):
        self.webhook_url = config.get("webhook_url")
        self.headers = config.get("headers", {"Content-Type": "application/json"})
        self.timeout = config.get("timeout", 30)
    
    async def send_alert(self, alert: AlertInstance) -> bool:
        """Send alert via webhook"""
        try:
            import httpx
            
            payload = {
                "alert_id": alert.alert_id,
                "rule_id": alert.rule_id,
                "status": alert.status,
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.message,
                "labels": alert.labels,
                "annotations": alert.annotations,
                "created_at": alert.created_at.isoformat(),
                "last_updated": alert.last_updated.isoformat()
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    headers=self.headers,
                    timeout=self.timeout
                )
                response.raise_for_status()
            
            logger.info(f"Webhook alert sent for {alert.alert_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send webhook alert: {e}")
            return False


class SlackAlertSender:
    """Slack alert sender"""
    
    def __init__(self, config: Dict[str, Any]):
        self.webhook_url = config.get("webhook_url")
        self.channel = config.get("channel", "#alerts")
        self.username = config.get("username", "Alert Bot")
    
    async def send_alert(self, alert: AlertInstance) -> bool:
        """Send alert to Slack"""
        try:
            import httpx
            
            # Severity emoji mapping
            severity_emojis = {
                AlertSeverity.INFO: ":information_source:",
                AlertSeverity.WARNING: ":warning:",
                AlertSeverity.ERROR: ":x:",
                AlertSeverity.CRITICAL: ":rotating_light:"
            }
            
            # Severity colors
            severity_colors = {
                AlertSeverity.INFO: "#36a64f",
                AlertSeverity.WARNING: "#ff9f00", 
                AlertSeverity.ERROR: "#ff4444",
                AlertSeverity.CRITICAL: "#cc0000"
            }
            
            emoji = severity_emojis.get(alert.severity, ":question:")
            color = severity_colors.get(alert.severity, "#cccccc")
            
            # Build Slack message
            payload = {
                "channel": self.channel,
                "username": self.username,
                "text": f"{emoji} *[{alert.severity.upper()}]* {alert.title}",
                "attachments": [
                    {
                        "color": color,
                        "fields": [
                            {
                                "title": "Alert ID",
                                "value": alert.alert_id,
                                "short": True
                            },
                            {
                                "title": "Status", 
                                "value": alert.status.upper(),
                                "short": True
                            },
                            {
                                "title": "Created",
                                "value": alert.created_at.strftime('%Y-%m-%d %H:%M:%S UTC'),
                                "short": True
                            },
                            {
                                "title": "Message",
                                "value": alert.message,
                                "short": False
                            }
                        ]
                    }
                ]
            }
            
            # Add labels and annotations
            if alert.labels or alert.annotations:
                additional_fields = []
                
                for key, value in alert.labels.items():
                    additional_fields.append({
                        "title": f"Label: {key}",
                        "value": value,
                        "short": True
                    })
                
                for key, value in alert.annotations.items():
                    additional_fields.append({
                        "title": f"Annotation: {key}",
                        "value": value,
                        "short": True
                    })
                
                if additional_fields:
                    payload["attachments"][0]["fields"].extend(additional_fields)
            
            async with httpx.AsyncClient() as client:
                response = await client.post(self.webhook_url, json=payload, timeout=30)
                response.raise_for_status()
            
            logger.info(f"Slack alert sent for {alert.alert_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False


class ConsoleAlertSender:
    """Console/log alert sender"""
    
    def __init__(self, config: Dict[str, Any]):
        self.log_level = config.get("log_level", "WARNING")
    
    async def send_alert(self, alert: AlertInstance) -> bool:
        """Send alert to console/logs"""
        try:
            log_message = (
                f"ALERT [{alert.severity.upper()}] {alert.title}\n"
                f"  Alert ID: {alert.alert_id}\n"
                f"  Rule ID: {alert.rule_id}\n"
                f"  Status: {alert.status}\n"
                f"  Created: {alert.created_at}\n"
                f"  Message: {alert.message}\n"
                f"  Labels: {alert.labels}\n"
                f"  Annotations: {alert.annotations}"
            )
            
            if self.log_level == "INFO":
                logger.info(log_message)
            elif self.log_level == "WARNING":
                logger.warning(log_message)
            elif self.log_level == "ERROR":
                logger.error(log_message)
            elif self.log_level == "CRITICAL":
                logger.critical(log_message)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send console alert: {e}")
            return False


class AlertManager:
    """Central alert management system"""
    
    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, AlertInstance] = {}
        self.channel_configs: Dict[AlertChannel, AlertChannelConfig] = {}
        self.senders: Dict[AlertChannel, Any] = {}
        self.rate_limits: Dict[str, List[datetime]] = {}
        
        # Setup default console channel
        self.add_channel_config(AlertChannelConfig(
            channel_type=AlertChannel.CONSOLE,
            config={"log_level": "WARNING"}
        ))
    
    def add_alert_rule(self, rule: AlertRule) -> None:
        """Add alert rule"""
        self.rules[rule.rule_id] = rule
        logger.info(f"Added alert rule: {rule.name} ({rule.rule_id})")
    
    def remove_alert_rule(self, rule_id: str) -> None:
        """Remove alert rule"""
        if rule_id in self.rules:
            del self.rules[rule_id]
            logger.info(f"Removed alert rule: {rule_id}")
    
    def add_channel_config(self, config: AlertChannelConfig) -> None:
        """Add alert channel configuration"""
        self.channel_configs[config.channel_type] = config
        
        # Create sender instance
        if config.channel_type == AlertChannel.EMAIL:
            self.senders[config.channel_type] = EmailAlertSender(config.config)
        elif config.channel_type == AlertChannel.WEBHOOK:
            self.senders[config.channel_type] = WebhookAlertSender(config.config)
        elif config.channel_type == AlertChannel.SLACK:
            self.senders[config.channel_type] = SlackAlertSender(config.config)
        elif config.channel_type == AlertChannel.CONSOLE:
            self.senders[config.channel_type] = ConsoleAlertSender(config.config)
        
        logger.info(f"Added alert channel: {config.channel_type}")
    
    async def evaluate_metric(self, metric_name: str, value: float, labels: Dict[str, str] = None) -> None:
        """Evaluate metric against alert rules"""
        labels = labels or {}
        
        for rule in self.rules.values():
            if rule.metric_name == metric_name:
                await self._evaluate_rule(rule, value, labels)
    
    async def _evaluate_rule(self, rule: AlertRule, value: float, labels: Dict[str, str]) -> None:
        """Evaluate single rule against metric value"""
        try:
            # Parse condition
            condition_met = self._check_condition(rule.condition, value, rule.threshold)
            
            alert_key = f"{rule.rule_id}_{hash(frozenset(labels.items()))}"
            existing_alert = self.active_alerts.get(alert_key)
            
            if condition_met:
                if not existing_alert:
                    # Create new alert
                    alert = await self._create_alert(rule, value, labels)
                    self.active_alerts[alert_key] = alert
                    await self._send_alert(alert)
                else:
                    # Update existing alert
                    existing_alert.last_updated = datetime.now()
            else:
                if existing_alert and existing_alert.status == AlertStatus.FIRING:
                    # Resolve alert
                    existing_alert.status = AlertStatus.RESOLVED
                    existing_alert.resolved_at = datetime.now()
                    existing_alert.last_updated = datetime.now()
                    await self._send_alert(existing_alert)
                    
                    # Remove from active alerts after some time
                    # In production, you might want to keep resolved alerts longer
                    del self.active_alerts[alert_key]
                    
        except Exception as e:
            logger.error(f"Error evaluating rule {rule.rule_id}: {e}")
    
    def _check_condition(self, condition: str, value: float, threshold: float) -> bool:
        """Check if condition is met"""
        if condition.startswith(">"):
            if condition.startswith(">="):
                return value >= threshold
            else:
                return value > threshold
        elif condition.startswith("<"):
            if condition.startswith("<="):
                return value <= threshold
            else:
                return value < threshold
        elif condition.startswith("=="):
            return abs(value - threshold) < 1e-9  # Float comparison
        elif condition.startswith("!="):
            return abs(value - threshold) >= 1e-9
        
        return False
    
    async def _create_alert(self, rule: AlertRule, value: float, labels: Dict[str, str]) -> AlertInstance:
        """Create new alert instance"""
        alert_id = f"{rule.rule_id}_{int(time.time())}"
        
        # Format message
        message = rule.message_template.format(
            rule_name=rule.name,
            metric_name=rule.metric_name,
            condition=rule.condition,
            threshold=rule.threshold,
            value=value,
            **labels
        )
        
        # Combine labels
        combined_labels = {**rule.labels, **labels}
        combined_labels["rule_id"] = rule.rule_id
        combined_labels["metric_name"] = rule.metric_name
        combined_labels["value"] = str(value)
        
        alert = AlertInstance(
            alert_id=alert_id,
            rule_id=rule.rule_id,
            status=AlertStatus.FIRING,
            severity=rule.severity,
            title=rule.name,
            message=message,
            labels=combined_labels,
            annotations=rule.annotations
        )
        
        return alert
    
    async def _send_alert(self, alert: AlertInstance) -> None:
        """Send alert through configured channels"""
        rule = self.rules.get(alert.rule_id)
        if not rule:
            return
        
        # Check rate limits
        if not self._check_rate_limits(rule):
            logger.info(f"Alert {alert.alert_id} suppressed due to rate limits")
            return
        
        # Send through each configured channel
        for channel in rule.channels:
            if channel not in self.senders or channel not in self.channel_configs:
                continue
                
            config = self.channel_configs[channel]
            if not config.enabled:
                continue
            
            sender = self.senders[channel]
            
            try:
                success = await sender.send_alert(alert)
                if success:
                    alert.sent_channels.append(channel)
                    logger.debug(f"Alert {alert.alert_id} sent via {channel}")
                else:
                    logger.warning(f"Failed to send alert {alert.alert_id} via {channel}")
            except Exception as e:
                logger.error(f"Error sending alert {alert.alert_id} via {channel}: {e}")
        
        alert.delivery_attempts += 1
        alert.last_delivery_attempt = datetime.now()
    
    def _check_rate_limits(self, rule: AlertRule) -> bool:
        """Check if alert is within rate limits"""
        now = datetime.now()
        rule_key = rule.rule_id
        
        # Initialize rate limit tracking
        if rule_key not in self.rate_limits:
            self.rate_limits[rule_key] = []
        
        # Clean old entries (older than 1 hour)
        cutoff = now - timedelta(hours=1)
        self.rate_limits[rule_key] = [
            ts for ts in self.rate_limits[rule_key] if ts > cutoff
        ]
        
        # Check if within limit
        if len(self.rate_limits[rule_key]) >= rule.max_alerts_per_hour:
            return False
        
        # Add current timestamp
        self.rate_limits[rule_key].append(now)
        return True
    
    def get_active_alerts(self) -> List[AlertInstance]:
        """Get all active alerts"""
        return [alert for alert in self.active_alerts.values() 
                if alert.status == AlertStatus.FIRING]
    
    def get_alert_by_id(self, alert_id: str) -> Optional[AlertInstance]:
        """Get alert by ID"""
        for alert in self.active_alerts.values():
            if alert.alert_id == alert_id:
                return alert
        return None
    
    async def suppress_alert(self, alert_id: str, duration: timedelta) -> bool:
        """Suppress alert for a given duration"""
        alert = self.get_alert_by_id(alert_id)
        if alert:
            alert.status = AlertStatus.SUPPRESSED
            alert.last_updated = datetime.now()
            # TODO: Implement unsuppression after duration
            return True
        return False


# Pre-configured alert rules

class StandardAlertRules:
    """Standard alert rule templates"""
    
    @staticmethod
    def high_error_rate(service_name: str, threshold: float = 0.05) -> AlertRule:
        """High error rate alert (>5%)"""
        return AlertRule(
            rule_id=f"{service_name}_high_error_rate",
            name=f"{service_name} High Error Rate",
            description=f"Error rate above {threshold*100}%",
            metric_name="sli_error_rate",
            condition=">",
            threshold=threshold,
            evaluation_window=timedelta(minutes=5),
            severity=AlertSeverity.WARNING,
            channels=[AlertChannel.CONSOLE, AlertChannel.SLACK],
            message_template=f"{service_name} error rate is {{value:.2%}} (threshold: {threshold:.2%})",
            labels={"service": service_name, "type": "error_rate"},
            annotations={
                "runbook": f"https://wiki.company.com/{service_name}/high-error-rate",
                "dashboard": f"https://grafana.company.com/{service_name}"
            }
        )
    
    @staticmethod
    def low_availability(service_name: str, threshold: float = 0.99) -> AlertRule:
        """Low availability alert (<99%)"""
        return AlertRule(
            rule_id=f"{service_name}_low_availability",
            name=f"{service_name} Low Availability", 
            description=f"Availability below {threshold*100}%",
            metric_name="sli_availability",
            condition="<",
            threshold=threshold,
            evaluation_window=timedelta(minutes=5),
            severity=AlertSeverity.ERROR,
            channels=[AlertChannel.CONSOLE, AlertChannel.SLACK],
            message_template=f"{service_name} availability is {{value:.2%}} (threshold: {threshold:.2%})",
            labels={"service": service_name, "type": "availability"},
            annotations={
                "runbook": f"https://wiki.company.com/{service_name}/low-availability",
                "dashboard": f"https://grafana.company.com/{service_name}"
            }
        )
    
    @staticmethod
    def high_latency(service_name: str, threshold: float = 2.0) -> AlertRule:
        """High latency alert (P95 > 2s)"""
        return AlertRule(
            rule_id=f"{service_name}_high_latency",
            name=f"{service_name} High Latency",
            description=f"P95 latency above {threshold}s",
            metric_name="sli_latency_percentile",
            condition=">",
            threshold=threshold,
            evaluation_window=timedelta(minutes=10),
            severity=AlertSeverity.WARNING,
            channels=[AlertChannel.CONSOLE],
            message_template=f"{service_name} P95 latency is {{value:.2f}}s (threshold: {threshold}s)",
            labels={"service": service_name, "type": "latency", "percentile": "p95"},
            annotations={
                "runbook": f"https://wiki.company.com/{service_name}/high-latency"
            }
        )


# Factory function

def create_alert_manager() -> AlertManager:
    """Create alert manager instance"""
    return AlertManager()