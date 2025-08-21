#!/usr/bin/env python3
"""
Demonstration script for the Adaptive Feedback Control System

This script shows how the adaptive feedback system monitors and adjusts
processing parameters in real-time based on performance metrics.
"""

import asyncio
import logging
import random
import time
from datetime import datetime, timedelta
from typing import Dict, Any

from adaptive_feedback_system import (
    MetricsCollector,
    DecisionEngine,
    AdaptiveController,
    StreamProcessor,
    FeedbackLoop
)
from adaptive_feedback_system.decision_engine import ThresholdConfiguration
from adaptive_feedback_system.feedback_loop import FeedbackLoopConfiguration
from adaptive_feedback_integration import AdaptiveFeedbackIntegration


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MockWorkloadSimulator:
    """Simulates varying workload patterns for demonstration"""
    
    def __init__(self):
        self.current_load = 0.5  # Start at medium load
        self.time_started = time.time()
        self.simulation_patterns = [
            'steady_state',
            'gradual_increase', 
            'spike',
            'oscillating',
            'gradual_decrease'
        ]
        self.current_pattern = 'steady_state'
        self.pattern_start_time = time.time()
        self.pattern_duration = 60  # seconds
        
    def get_simulated_metrics(self) -> Dict[str, Any]:
        """Generate simulated system metrics based on current load pattern"""
        elapsed = time.time() - self.pattern_start_time
        
        # Change pattern periodically
        if elapsed > self.pattern_duration:
            self.current_pattern = random.choice(self.simulation_patterns)
            self.pattern_start_time = time.time()
            self.pattern_duration = random.randint(30, 90)
            logger.info(f"Switching to pattern: {self.current_pattern}")
            
        # Apply pattern-specific load changes
        if self.current_pattern == 'gradual_increase':
            self.current_load = min(0.95, self.current_load + 0.01)
        elif self.current_pattern == 'gradual_decrease':
            self.current_load = max(0.1, self.current_load - 0.01)
        elif self.current_pattern == 'spike':
            # Sudden spikes
            if random.random() < 0.3:  # 30% chance of spike
                self.current_load = min(0.98, self.current_load + random.uniform(0.2, 0.4))
            else:
                self.current_load = max(0.3, self.current_load - 0.05)
        elif self.current_pattern == 'oscillating':
            # Sine wave pattern
            phase = elapsed / 20  # 20-second period
            oscillation = 0.3 * (1 + math.sin(phase))
            self.current_load = 0.4 + oscillation
        # steady_state keeps current load
        
        # Generate metrics based on current load
        base_cpu = self.current_load
        base_memory = self.current_load * 0.8
        
        # Add some noise
        cpu_noise = random.uniform(-0.05, 0.05)
        memory_noise = random.uniform(-0.03, 0.03)
        
        cpu_usage = max(0.0, min(1.0, base_cpu + cpu_noise))
        memory_usage = max(0.0, min(1.0, base_memory + memory_noise))
        
        # Derive other metrics from load
        throughput = max(0.1, 3.0 * (1.2 - self.current_load))  # Inverse relationship
        latency_base = 1000 + (self.current_load * 8000)  # Higher load = higher latency
        latency_p95 = latency_base * random.uniform(0.8, 1.2)
        latency_p99 = latency_p95 * random.uniform(1.2, 1.8)
        
        error_rate = max(0.0, (self.current_load - 0.6) * 15)  # Errors increase at high load
        queue_depth = max(0, int(self.current_load * 50))
        
        return {
            'system': {
                'cpu_usage': cpu_usage,
                'memory_usage': memory_usage,
                'disk_usage': random.uniform(0.3, 0.8),
                'network_io': {
                    'bytes_sent': random.randint(1000000, 10000000),
                    'bytes_recv': random.randint(1000000, 10000000)
                },
                'process_count': random.randint(50, 150)
            },
            'processing': {
                'throughput': throughput,
                'latency_p50': latency_p95 * 0.6,
                'latency_p95': latency_p95,
                'latency_p99': latency_p99,
                'error_rate': error_rate,
                'active_workers': 3,  # Will be updated by controller
                'queue_depth': queue_depth,
                'processing_time_avg': latency_p95,
                'retry_count': max(0, int(error_rate / 2))
            },
            'workload': {
                'document_size_avg': random.uniform(1.5, 4.0),
                'document_complexity': random.uniform(0.4, 0.9),
                'ocr_ratio': random.uniform(0.2, 0.6),
                'table_density': random.uniform(0.1, 0.3),
                'language_distribution': {'es': 0.85, 'en': 0.15},
                'processing_urgency': random.uniform(0.8, 1.2)
            },
            'pattern': self.current_pattern,
            'current_load': self.current_load
        }


import math  # Add import for math functions


class DemoRunner:
    """Runs the adaptive feedback system demonstration"""
    
    def __init__(self):
        self.simulator = MockWorkloadSimulator()
        self.integration = AdaptiveFeedbackIntegration()
        self.demo_start_time = time.time()
        
    async def setup_demo(self):
        """Setup the demonstration environment"""
        logger.info("Setting up Adaptive Feedback System Demo...")
        
        # Initialize the integration layer
        success = await self.integration.initialize()
        if not success:
            logger.error("Failed to initialize adaptive feedback system")
            return False
            
        await self.integration.start()
        logger.info("Adaptive feedback system started successfully")
        return True
        
    async def run_demo(self, duration_minutes: int = 10):
        """Run the demonstration for specified duration"""
        if not await self.setup_demo():
            return
            
        logger.info(f"Starting {duration_minutes}-minute demonstration...")
        end_time = time.time() + (duration_minutes * 60)
        
        document_counter = 0
        
        try:
            while time.time() < end_time:
                # Simulate document processing
                await self.simulate_document_processing(document_counter)
                document_counter += 1
                
                # Update system with simulated metrics
                await self.inject_simulated_metrics()
                
                # Show periodic status updates
                if document_counter % 10 == 0:
                    await self.show_status_update()
                    
                # Wait before next iteration
                await asyncio.sleep(2)
                
        except KeyboardInterrupt:
            logger.info("Demo interrupted by user")
        finally:
            await self.cleanup_demo()
            
    async def simulate_document_processing(self, doc_id: int):
        """Simulate processing of a document"""
        document_id = f"demo_doc_{doc_id}"
        
        # Start processing
        await self.integration.record_document_processing_start(
            document_id, 
            {'source': 'demo', 'size_mb': random.uniform(1.0, 5.0)}
        )
        
        # Simulate processing time based on current load
        metrics = self.simulator.get_simulated_metrics()
        processing_time = random.uniform(0.5, 3.0)
        
        # Simulate processing delay
        await asyncio.sleep(min(processing_time, 0.5))  # Don't actually wait full time
        
        # Determine success/failure based on error rate
        error_rate = metrics['processing']['error_rate']
        if random.random() * 100 < error_rate:
            # Simulate failure
            error_types = ['validation_error', 'ocr_timeout', 'memory_error', 'network_error']
            error = Exception(f"Simulated {random.choice(error_types)}")
            await self.integration.record_document_processing_error(
                document_id, error, "processing"
            )
        else:
            # Simulate success
            await self.integration.record_document_processing_success(
                document_id,
                {
                    'processing_time': processing_time,
                    'pages_processed': random.randint(5, 50),
                    'tables_found': random.randint(0, 8)
                }
            )
            
    async def inject_simulated_metrics(self):
        """Inject simulated metrics into the feedback system"""
        metrics = self.simulator.get_simulated_metrics()
        
        # The metrics would normally be collected automatically,
        # but for demo purposes we can simulate this through
        # the document processing which feeds the system
        
    async def show_status_update(self):
        """Show current system status and recommendations"""
        try:
            # Get current recommendations
            recommendations = await self.integration.get_current_processing_recommendations()
            
            # Get metrics summary
            metrics = await self.integration.get_metrics_summary()
            
            # Get current simulated state
            sim_metrics = self.simulator.get_simulated_metrics()
            
            elapsed = time.time() - self.demo_start_time
            
            print("\n" + "="*80)
            print(f"ADAPTIVE FEEDBACK SYSTEM STATUS - {elapsed/60:.1f} minutes elapsed")
            print("="*80)
            
            print(f"🔄 Current Pattern: {sim_metrics['pattern'].upper()}")
            print(f"📊 System Load: {sim_metrics['current_load']:.1%}")
            print(f"🖥️  CPU Usage: {sim_metrics['system']['cpu_usage']:.1%}")
            print(f"💾 Memory Usage: {sim_metrics['system']['memory_usage']:.1%}")
            print(f"⚡ Throughput: {sim_metrics['processing']['throughput']:.1f} docs/sec")
            print(f"⏱️  P95 Latency: {sim_metrics['processing']['latency_p95']:.0f}ms")
            print(f"❌ Error Rate: {sim_metrics['processing']['error_rate']:.1f}%")
            print(f"📋 Queue Depth: {sim_metrics['processing']['queue_depth']}")
            
            print("\n📋 SYSTEM RECOMMENDATIONS:")
            if recommendations['status'] == 'active':
                print(f"👥 Active Workers: {recommendations.get('current_workers', 'N/A')}")
                print(f"🪟 Window Size: {recommendations.get('current_window_size', 'N/A')}")
                
                if recommendations['recommendations']:
                    for i, rec in enumerate(recommendations['recommendations'], 1):
                        print(f"  {i}. {rec['message']}")
                        print(f"     → {rec['suggested_action']}")
                else:
                    print("  ✅ No issues detected - system operating normally")
            else:
                print(f"  ⚠️  Adaptive system status: {recommendations['status']}")
                
            # Show backpressure status if available
            if 'backpressure_status' in metrics:
                bp = metrics['backpressure_status']
                if bp and bp.get('detected', False):
                    print(f"\n🚨 BACKPRESSURE DETECTED:")
                    print(f"   Severity: {bp.get('severity', 0):.1%}")
                    print(f"   Duration: {bp.get('duration', 0):.0f}s")
                    
            print("="*80)
            
        except Exception as e:
            logger.error(f"Error showing status update: {e}")
            
    async def cleanup_demo(self):
        """Cleanup demo resources"""
        logger.info("Cleaning up demonstration...")
        await self.integration.shutdown()
        logger.info("Demo cleanup complete")


async def run_interactive_demo():
    """Run an interactive demonstration"""
    print("🚀 ADAPTIVE FEEDBACK CONTROL SYSTEM DEMO")
    print("="*50)
    print()
    print("This demo simulates a document processing system with varying workloads")
    print("and shows how the adaptive feedback system responds to changing conditions.")
    print()
    
    try:
        duration = input("Enter demo duration in minutes (default: 5): ").strip()
        duration = int(duration) if duration else 5
    except ValueError:
        duration = 5
        
    print(f"\n🎯 Running demo for {duration} minutes...")
    print("📊 Watch for pattern changes and system adaptations!")
    print("🛑 Press Ctrl+C to stop early")
    print()
    
    demo = DemoRunner()
    await demo.run_demo(duration)


async def run_component_tests():
    """Run individual component tests for demonstration"""
    print("🧪 COMPONENT TESTING MODE")
    print("="*30)
    
    # Test MetricsCollector
    print("\n1. Testing MetricsCollector...")
    collector = MetricsCollector(
        enable_prometheus=False,
        collection_interval=1.0
    )
    
    await collector.initialize()
    
    # Record some test events
    for i in range(5):
        collector.record_processing_start(f"test_doc_{i}")
        await asyncio.sleep(0.1)
        if i % 2 == 0:
            collector.record_processing_success(f"test_doc_{i}")
        else:
            collector.record_processing_error(f"test_doc_{i}", "test_error")
            
    await asyncio.sleep(2)
    
    health = await collector.health_check()
    print(f"   ✅ Health: {health['metrics_collector']}")
    print(f"   📊 Metrics collected: {health['metrics_count']}")
    
    await collector.stop_collection()
    
    # Test DecisionEngine
    print("\n2. Testing DecisionEngine...")
    thresholds = ThresholdConfiguration(max_workers=10)
    engine = DecisionEngine(thresholds)
    
    # Feed it some metrics
    test_metrics = {
        'system': {'cpu_usage': 0.9, 'memory_usage': 0.8},
        'processing': {'throughput': 0.5, 'latency_p95': 8000, 'error_rate': 8.0}
    }
    
    for _ in range(5):
        engine.update_metrics(test_metrics)
        
    decision = engine.generate_scaling_decision()
    print(f"   🎯 Decision: {decision.action.value}")
    print(f"   🎲 Confidence: {decision.confidence:.2f}")
    print(f"   📝 Reasons: {', '.join(decision.reasons[:2])}")
    
    print("\n✅ Component tests completed!")


def main():
    """Main entry point"""
    print("ADAPTIVE FEEDBACK SYSTEM DEMONSTRATION")
    print("="*40)
    print()
    print("Choose demo mode:")
    print("1. Interactive Demo (full system)")
    print("2. Component Tests")
    print("3. Exit")
    
    try:
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == "1":
            asyncio.run(run_interactive_demo())
        elif choice == "2":
            asyncio.run(run_component_tests())
        elif choice == "3":
            print("👋 Goodbye!")
        else:
            print("❌ Invalid choice")
            
    except KeyboardInterrupt:
        print("\n👋 Demo interrupted. Goodbye!")
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        print(f"❌ Demo failed: {e}")


if __name__ == "__main__":
    main()