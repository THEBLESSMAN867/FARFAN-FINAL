"""
Sistema de Alertas Inteligente para Validación Normativa
Proporciona notificaciones automáticas y escalado de incidencias críticas
"""

from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json
import logging
import asyncio
from abc import ABC, abstractmethod

from .normative_validator import (
    NormativeValidationResult, 
    ValidationFinding, 
    ComplianceStatus,
    NormativeLevel
)


class AlertSeverity(Enum):
    """Niveles de severidad de alertas"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertChannel(Enum):
    """Canales de notificación disponibles"""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    PUBSUB = "pubsub"
    SMS = "sms"


@dataclass
class Alert:
    """Representación de una alerta"""
    alert_id: str
    severity: AlertSeverity
    title: str
    message: str
    pdt_id: str
    findings: List[ValidationFinding] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AlertRule:
    """Regla de generación de alertas"""
    rule_id: str
    name: str
    description: str
    condition: Callable[[NormativeValidationResult], bool]
    severity: AlertSeverity
    channels: List[AlertChannel]
    template: str
    cooldown_minutes: int = 60  # Evitar spam de alertas
    enabled: bool = True


class AlertHandler(ABC):
    """Interface para manejadores de alertas"""
    
    @abstractmethod
    async def send_alert(self, alert: Alert) -> bool:
        """Envía una alerta a través del canal específico"""
        pass


class EmailAlertHandler(AlertHandler):
    """Manejador de alertas por email"""
    
    def __init__(self, smtp_config: Dict[str, str]):
        self.smtp_config = smtp_config
    
    async def send_alert(self, alert: Alert) -> bool:
        """Envía alerta por email"""
        try:
            # Implementación simplificada - en producción usaría SMTP real
            email_content = self._format_email(alert)
            
            # Simular envío exitoso
            logging.info(f"Email alert sent for {alert.alert_id}: {alert.title}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to send email alert {alert.alert_id}: {e}")
            return False
    
    def _format_email(self, alert: Alert) -> str:
        """Formatea contenido del email"""
        return f"""
        Alerta de Validación Normativa - {alert.severity.value.upper()}
        
        PDT ID: {alert.pdt_id}
        Título: {alert.title}
        
        Mensaje:
        {alert.message}
        
        Detalles:
        - Severidad: {alert.severity.value}
        - Fecha: {alert.created_at.isoformat()}
        - Hallazgos asociados: {len(alert.findings)}
        
        Para más información, revise el sistema de monitoreo.
        """


class SlackAlertHandler(AlertHandler):
    """Manejador de alertas para Slack"""
    
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
    
    async def send_alert(self, alert: Alert) -> bool:
        """Envía alerta a Slack"""
        try:
            slack_message = self._format_slack_message(alert)
            
            # En implementación real, haría POST al webhook de Slack
            logging.info(f"Slack alert sent for {alert.alert_id}: {alert.title}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to send Slack alert {alert.alert_id}: {e}")
            return False
    
    def _format_slack_message(self, alert: Alert) -> Dict[str, Any]:
        """Formatea mensaje para Slack"""
        color_map = {
            AlertSeverity.INFO: "good",
            AlertSeverity.WARNING: "warning", 
            AlertSeverity.ERROR: "danger",
            AlertSeverity.CRITICAL: "danger"
        }
        
        return {
            "text": f"Alerta Normativa: {alert.title}",
            "attachments": [
                {
                    "color": color_map.get(alert.severity, "warning"),
                    "fields": [
                        {"title": "PDT ID", "value": alert.pdt_id, "short": True},
                        {"title": "Severidad", "value": alert.severity.value, "short": True},
                        {"title": "Mensaje", "value": alert.message, "short": False},
                        {"title": "Hallazgos", "value": str(len(alert.findings)), "short": True}
                    ],
                    "ts": alert.created_at.timestamp()
                }
            ]
        }


class WebhookAlertHandler(AlertHandler):
    """Manejador genérico de webhooks"""
    
    def __init__(self, webhook_url: str, headers: Optional[Dict[str, str]] = None):
        self.webhook_url = webhook_url
        self.headers = headers or {}
    
    async def send_alert(self, alert: Alert) -> bool:
        """Envía alerta vía webhook"""
        try:
            payload = self._format_webhook_payload(alert)
            
            # En implementación real, haría POST HTTP
            logging.info(f"Webhook alert sent for {alert.alert_id}: {alert.title}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to send webhook alert {alert.alert_id}: {e}")
            return False
    
    def _format_webhook_payload(self, alert: Alert) -> Dict[str, Any]:
        """Formatea payload del webhook"""
        return {
            "alert_id": alert.alert_id,
            "severity": alert.severity.value,
            "title": alert.title,
            "message": alert.message,
            "pdt_id": alert.pdt_id,
            "created_at": alert.created_at.isoformat(),
            "findings_count": len(alert.findings),
            "metadata": alert.metadata
        }


class PubSubAlertHandler(AlertHandler):
    """Manejador para Google Pub/Sub"""
    
    def __init__(self, project_id: str, topic_name: str):
        self.project_id = project_id
        self.topic_name = topic_name
    
    async def send_alert(self, alert: Alert) -> bool:
        """Publica alerta en Pub/Sub"""
        try:
            message_data = {
                "alert": self._serialize_alert(alert),
                "event_type": "normative_validation_alert",
                "timestamp": datetime.now().isoformat()
            }
            
            # En implementación real, usaría cliente de Pub/Sub
            logging.info(f"PubSub alert published for {alert.alert_id}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to publish PubSub alert {alert.alert_id}: {e}")
            return False
    
    def _serialize_alert(self, alert: Alert) -> Dict[str, Any]:
        """Serializa alerta para Pub/Sub"""
        return {
            "alert_id": alert.alert_id,
            "severity": alert.severity.value,
            "title": alert.title,
            "message": alert.message,
            "pdt_id": alert.pdt_id,
            "created_at": alert.created_at.isoformat(),
            "findings": [
                {
                    "finding_id": f.finding_id,
                    "check_id": f.check_id,
                    "status": f.status.value,
                    "risk_level": f.risk_level,
                    "message": f.message
                }
                for f in alert.findings
            ]
        }


class NormativeAlertSystem:
    """Sistema principal de alertas para validación normativa"""
    
    def __init__(self):
        self.handlers: Dict[AlertChannel, AlertHandler] = {}
        self.rules: Dict[str, AlertRule] = {}
        self.alert_history: List[Alert] = []
        self.cooldown_tracker: Dict[str, datetime] = {}
        self.logger = logging.getLogger(__name__)
        
        # Inicializar reglas por defecto
        self._initialize_default_rules()
    
    def register_handler(self, channel: AlertChannel, handler: AlertHandler):
        """Registra un manejador de alertas para un canal específico"""
        self.handlers[channel] = handler
        self.logger.info(f"Registered alert handler for {channel.value}")
    
    def add_rule(self, rule: AlertRule):
        """Agrega una regla de alertas"""
        self.rules[rule.rule_id] = rule
        self.logger.info(f"Added alert rule: {rule.name}")
    
    async def process_validation_result(self, validation_result: NormativeValidationResult):
        """Procesa resultado de validación y genera alertas según reglas"""
        
        triggered_alerts = []
        
        for rule_id, rule in self.rules.items():
            if not rule.enabled:
                continue
            
            # Verificar cooldown
            if self._is_in_cooldown(rule_id, validation_result.pdt_id):
                continue
            
            # Evaluar condición de la regla
            try:
                if rule.condition(validation_result):
                    alert = await self._create_alert(rule, validation_result)
                    triggered_alerts.append(alert)
                    
                    # Actualizar cooldown
                    self._update_cooldown(rule_id, validation_result.pdt_id)
                    
            except Exception as e:
                self.logger.error(f"Error evaluating rule {rule_id}: {e}")
        
        # Enviar alertas en paralelo
        if triggered_alerts:
            await self._send_alerts(triggered_alerts)
    
    async def _create_alert(self, rule: AlertRule, validation_result: NormativeValidationResult) -> Alert:
        """Crea una alerta basada en la regla y resultado"""
        
        # Identificar hallazgos relevantes
        relevant_findings = self._get_relevant_findings(rule, validation_result)
        
        # Generar mensaje usando template
        message = self._format_alert_message(rule.template, validation_result, relevant_findings)
        
        alert = Alert(
            alert_id=f"{rule.rule_id}_{validation_result.pdt_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            severity=rule.severity,
            title=f"Validación Normativa - {rule.name}",
            message=message,
            pdt_id=validation_result.pdt_id,
            findings=relevant_findings,
            metadata={
                "rule_id": rule.rule_id,
                "validation_timestamp": validation_result.validation_timestamp,
                "overall_compliance_score": validation_result.overall_compliance_score
            }
        )
        
        self.alert_history.append(alert)
        return alert
    
    async def _send_alerts(self, alerts: List[Alert]):
        """Envía alertas a través de los canales configurados"""
        
        tasks = []
        
        for alert in alerts:
            rule = self.rules[alert.metadata["rule_id"]]
            
            for channel in rule.channels:
                if channel in self.handlers:
                    task = self._send_alert_to_channel(alert, channel)
                    tasks.append(task)
        
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Log resultados
            successful = sum(1 for r in results if r is True)
            total = len(results)
            self.logger.info(f"Alert delivery: {successful}/{total} successful")
    
    async def _send_alert_to_channel(self, alert: Alert, channel: AlertChannel) -> bool:
        """Envía una alerta a un canal específico"""
        try:
            handler = self.handlers[channel]
            success = await handler.send_alert(alert)
            
            if success:
                self.logger.info(f"Alert {alert.alert_id} sent via {channel.value}")
            else:
                self.logger.warning(f"Failed to send alert {alert.alert_id} via {channel.value}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error sending alert {alert.alert_id} via {channel.value}: {e}")
            return False
    
    def _initialize_default_rules(self):
        """Inicializa reglas de alertas por defecto"""
        
        # Alerta para violaciones críticas
        self.add_rule(AlertRule(
            rule_id="critical_violations",
            name="Violaciones Normativas Críticas",
            description="Alerta cuando se detectan violaciones críticas",
            condition=lambda result: any(f.risk_level == "critical" for f in result.findings),
            severity=AlertSeverity.CRITICAL,
            channels=[AlertChannel.EMAIL, AlertChannel.SLACK, AlertChannel.PUBSUB],
            template="Se detectaron {critical_count} violaciones normativas críticas en PDT {pdt_id}",
            cooldown_minutes=30
        ))
        
        # Alerta para bajo cumplimiento general
        self.add_rule(AlertRule(
            rule_id="low_compliance",
            name="Bajo Cumplimiento Normativo",
            description="Alerta cuando el score de cumplimiento es muy bajo",
            condition=lambda result: result.overall_compliance_score < 0.4,
            severity=AlertSeverity.ERROR,
            channels=[AlertChannel.EMAIL, AlertChannel.WEBHOOK],
            template="PDT {pdt_id} tiene un score de cumplimiento bajo: {compliance_score:.1%}",
            cooldown_minutes=60
        ))
        
        # Alerta para múltiples violaciones legales
        self.add_rule(AlertRule(
            rule_id="multiple_legal_violations",
            name="Múltiples Violaciones Legales",
            description="Alerta cuando hay múltiples violaciones a nivel legal",
            condition=lambda result: len([
                f for f in result.findings 
                if f.status == ComplianceStatus.NON_COMPLIANT
            ]) >= 3,
            severity=AlertSeverity.WARNING,
            channels=[AlertChannel.SLACK, AlertChannel.PUBSUB],
            template="PDT {pdt_id} presenta {violations_count} violaciones normativas",
            cooldown_minutes=120
        ))
        
        # Alerta informativa para procesamiento exitoso con observaciones
        self.add_rule(AlertRule(
            rule_id="successful_with_observations",
            name="Procesamiento Exitoso con Observaciones",
            description="Notificación informativa cuando hay observaciones menores",
            condition=lambda result: (
                result.overall_compliance_score >= 0.8 and
                any(f.status == ComplianceStatus.PARTIALLY_COMPLIANT for f in result.findings)
            ),
            severity=AlertSeverity.INFO,
            channels=[AlertChannel.PUBSUB],
            template="PDT {pdt_id} procesado exitosamente con {observations_count} observaciones menores",
            cooldown_minutes=240
        ))
    
    def _get_relevant_findings(self, rule: AlertRule, validation_result: NormativeValidationResult) -> List[ValidationFinding]:
        """Identifica hallazgos relevantes para una regla específica"""
        
        if rule.rule_id == "critical_violations":
            return [f for f in validation_result.findings if f.risk_level == "critical"]
        elif rule.rule_id == "low_compliance":
            return [f for f in validation_result.findings if f.status == ComplianceStatus.NON_COMPLIANT]
        elif rule.rule_id == "multiple_legal_violations":
            return [f for f in validation_result.findings if f.status == ComplianceStatus.NON_COMPLIANT]
        else:
            return validation_result.findings[:5]  # Limitar para evitar mensajes muy largos
    
    def _format_alert_message(self, template: str, validation_result: NormativeValidationResult, findings: List[ValidationFinding]) -> str:
        """Formatea mensaje de alerta usando template"""
        
        format_vars = {
            'pdt_id': validation_result.pdt_id,
            'compliance_score': validation_result.overall_compliance_score,
            'critical_count': len([f for f in findings if f.risk_level == "critical"]),
            'violations_count': len([f for f in findings if f.status == ComplianceStatus.NON_COMPLIANT]),
            'observations_count': len([f for f in findings if f.status == ComplianceStatus.PARTIALLY_COMPLIANT]),
            'total_findings': len(validation_result.findings)
        }
        
        try:
            return template.format(**format_vars)
        except KeyError as e:
            self.logger.warning(f"Template formatting error: {e}. Using default message.")
            return f"Alerta de validación normativa para PDT {validation_result.pdt_id}"
    
    def _is_in_cooldown(self, rule_id: str, pdt_id: str) -> bool:
        """Verifica si una regla está en período de cooldown"""
        cooldown_key = f"{rule_id}_{pdt_id}"
        
        if cooldown_key not in self.cooldown_tracker:
            return False
        
        rule = self.rules[rule_id]
        cooldown_until = self.cooldown_tracker[cooldown_key] + timedelta(minutes=rule.cooldown_minutes)
        
        return datetime.now() < cooldown_until
    
    def _update_cooldown(self, rule_id: str, pdt_id: str):
        """Actualiza el estado de cooldown para una regla"""
        cooldown_key = f"{rule_id}_{pdt_id}"
        self.cooldown_tracker[cooldown_key] = datetime.now()
    
    def get_alert_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas del sistema de alertas"""
        
        total_alerts = len(self.alert_history)
        if total_alerts == 0:
            return {"total_alerts": 0}
        
        recent_alerts = [
            alert for alert in self.alert_history
            if alert.created_at > datetime.now() - timedelta(hours=24)
        ]
        
        severity_counts = {}
        for alert in self.alert_history:
            severity = alert.severity.value
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        return {
            "total_alerts": total_alerts,
            "recent_alerts_24h": len(recent_alerts),
            "severity_distribution": severity_counts,
            "active_rules": len([r for r in self.rules.values() if r.enabled]),
            "registered_channels": list(self.handlers.keys()),
            "cooldown_active": len(self.cooldown_tracker)
        }


# Función de integración para uso en el flujo principal
async def setup_alert_system(config: Dict[str, Any]) -> NormativeAlertSystem:
    """
    Configura y retorna sistema de alertas listo para usar
    
    Args:
        config: Configuración de canales y credenciales
    
    Returns:
        Sistema de alertas configurado
    """
    
    alert_system = NormativeAlertSystem()
    
    # Configurar handlers según configuración
    if "email" in config:
        email_handler = EmailAlertHandler(config["email"])
        alert_system.register_handler(AlertChannel.EMAIL, email_handler)
    
    if "slack_webhook" in config:
        slack_handler = SlackAlertHandler(config["slack_webhook"])
        alert_system.register_handler(AlertChannel.SLACK, slack_handler)
    
    if "webhook_url" in config:
        webhook_handler = WebhookAlertHandler(
            config["webhook_url"], 
            config.get("webhook_headers", {})
        )
        alert_system.register_handler(AlertChannel.WEBHOOK, webhook_handler)
    
    if "pubsub" in config:
        pubsub_handler = PubSubAlertHandler(
            config["pubsub"]["project_id"],
            config["pubsub"]["topic"]
        )
        alert_system.register_handler(AlertChannel.PUBSUB, pubsub_handler)
    
    return alert_system


# Integración con el resultado de validación normativa
async def process_alerts_for_validation(validation_result: NormativeValidationResult, 
                                      alert_system: Optional[NormativeAlertSystem] = None):
    """
    Procesa alertas para un resultado de validación normativa
    
    Args:
        validation_result: Resultado de validación normativa
        alert_system: Sistema de alertas (se crea uno por defecto si no se proporciona)
    """
    
    if alert_system is None:
        # Crear sistema básico con handlers de log
        alert_system = NormativeAlertSystem()
        
        # Handler básico que registra en logs
        class LogAlertHandler(AlertHandler):
            async def send_alert(self, alert: Alert) -> bool:
                logging.warning(f"ALERT [{alert.severity.value}]: {alert.title} - {alert.message}")
                return True
        
        alert_system.register_handler(AlertChannel.EMAIL, LogAlertHandler())
    
    await alert_system.process_validation_result(validation_result)