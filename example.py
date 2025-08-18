#!/usr/bin/env python3
"""
Example script demonstrating the Autonomous Digital Business System.

This script shows how to:
1. Initialize the system
2. Run a complete autonomous cycle
3. Install and manage plugins
4. Monitor system performance

Before running this script:
1. Copy .env.template to .env and configure your API keys
2. Install dependencies: pip install -r requirements.txt
"""

import asyncio
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Import system components
from autonomous_business.orchestrator import AutonomousOrchestrator
from autonomous_business.shared.config import Config
from autonomous_business.plugins import PluginManager


async def example_basic_usage():
    """Example of basic system usage."""
    
    print("🚀 Autonomous Digital Business System - Basic Example")
    print("=" * 60)
    
    try:
        # Load configuration
        print("📋 Loading configuration...")
        config = Config()
        
        # Validate configuration
        config_errors = config.validate()
        if config_errors:
            print(f"⚠️  Configuration warnings: {config_errors}")
        else:
            print("✅ Configuration loaded successfully")
        
        # Initialize orchestrator
        print("\n🔧 Initializing system components...")
        orchestrator = AutonomousOrchestrator(config)
        
        # Initialize system
        init_result = await orchestrator.initialize_system()
        if init_result['success']:
            print(f"✅ System initialized successfully")
            print(f"   - Components: {', '.join(init_result['initialized_components'])}")
            if init_result['failed_components']:
                print(f"   - Failed: {', '.join(init_result['failed_components'])}")
        else:
            print(f"❌ System initialization failed: {init_result.get('error')}")
            return
        
        # Start the system
        print("\n▶️  Starting autonomous system...")
        start_result = await orchestrator.start_system()
        if start_result['success']:
            print(f"✅ System started successfully at {start_result['startup_time']}")
        else:
            print(f"❌ Failed to start system: {start_result.get('error')}")
            return
        
        # Get initial status
        print("\n📊 System Status:")
        status = orchestrator.get_system_status()
        print(f"   - Running: {status['system_info']['is_running']}")
        print(f"   - Components: {sum(status['components'].values())} active")
        print(f"   - Health: {status.get('system_health', {}).get('overall_health', 'Good')}")
        
        # Run an autonomous cycle
        print("\n🔄 Running autonomous business cycle...")
        cycle_result = await orchestrator.run_autonomous_cycle({
            'opportunity_limit': 5,  # Small limit for demo
            'content_types': ['blog_post'],
            'marketing_budget': 25.0
        })
        
        if cycle_result.get('success', True):
            print(f"✅ Cycle #{cycle_result['cycle_number']} completed")
            print(f"   - Duration: {cycle_result['cycle_duration']:.2f} seconds")
            print(f"   - Status: {cycle_result['execution_result']['status']}")
        else:
            print(f"❌ Cycle failed: {cycle_result.get('error')}")
        
        # Get updated status
        print("\n📈 Updated System Status:")
        status = orchestrator.get_system_status()
        metrics = status['performance_metrics']
        print(f"   - Cycles completed: {status['system_info']['cycle_count']}")
        print(f"   - Opportunities processed: {metrics['total_opportunities_processed']}")
        print(f"   - Content created: {metrics['total_content_created']}")
        print(f"   - Revenue generated: ${metrics['total_revenue_generated']:.2f}")
        
        # Stop the system
        print("\n⏹️  Stopping system...")
        stop_result = await orchestrator.stop_system()
        if stop_result['success']:
            print(f"✅ System stopped successfully")
            print(f"   - Final uptime: {stop_result['final_uptime_seconds']:.2f} seconds")
        
    except Exception as e:
        print(f"❌ Error during execution: {e}")
        logging.exception("Example execution failed")


async def example_plugin_usage():
    """Example of plugin system usage."""
    
    print("\n🔌 Plugin System Example")
    print("=" * 40)
    
    try:
        # Load configuration and create plugin manager
        config = Config()
        from autonomous_business.shared.database import Database
        database = Database(config.system.database_path)
        
        plugin_manager = PluginManager(database)
        
        # Create an example plugin
        print("📝 Creating example plugin...")
        plugin_code = plugin_manager.create_example_plugin()
        
        plugin_metadata = {
            'name': 'example_opportunity_optimizer',
            'version': '1.0.0',
            'description': 'Example plugin for opportunity scoring optimization',
            'author': 'Autonomous Business System',
            'category': 'opportunity_optimization',
            'performance_impact': 'low'
        }
        
        # Install the plugin
        print("📦 Installing plugin...")
        install_result = plugin_manager.install_plugin(
            plugin_code=plugin_code,
            plugin_metadata=plugin_metadata,
            auto_enable=True
        )
        
        if install_result['success']:
            print(f"✅ Plugin installed successfully")
            print(f"   - Name: {install_result['plugin_name']}")
            print(f"   - Version: {install_result['plugin_version']}")
            print(f"   - Enabled: {install_result['enabled']}")
        else:
            print(f"❌ Plugin installation failed: {install_result.get('error')}")
            return
        
        # Execute the plugin
        print("\n⚡ Executing plugin...")
        execution_result = plugin_manager.execute_plugin(
            plugin_name='example_opportunity_optimizer',
            function_name='execute',
            parameters={
                'opportunity_data': {
                    'keyword': 'sustainable fashion',
                    'search_volume': 15000,
                    'competition': 0.6,
                    'confidence_score': 0.75
                },
                'improvement_factor': 1.15
            }
        )
        
        if execution_result['success']:
            print(f"✅ Plugin executed successfully")
            print(f"   - Execution time: {execution_result['execution_time']:.3f} seconds")
            result = execution_result['result']
            print(f"   - Original score: {result['original_score']:.3f}")
            print(f"   - Improved score: {result['improved_score']:.3f}")
            print(f"   - Improvement: +{result['improvement']:.3f}")
            print(f"   - Recommendation: {result['recommendation']}")
        else:
            print(f"❌ Plugin execution failed: {execution_result.get('error')}")
        
        # List plugins
        print("\n📋 Installed plugins:")
        plugins = plugin_manager.list_plugins()
        for plugin in plugins:
            print(f"   - {plugin['name']} v{plugin['version']} ({'enabled' if plugin['enabled'] else 'disabled'})")
        
        # Get system status
        print("\n🔍 Plugin system status:")
        system_status = plugin_manager.get_system_status()
        registry = system_status['plugin_registry']
        print(f"   - Total plugins: {registry['total_plugins']}")
        print(f"   - Enabled plugins: {registry['enabled_plugins']}")
        print(f"   - Average performance: {registry['average_performance_score']:.1f}")
        
    except Exception as e:
        print(f"❌ Error during plugin example: {e}")
        logging.exception("Plugin example failed")


async def example_monitoring():
    """Example of system monitoring capabilities."""
    
    print("\n📊 Monitoring System Example")
    print("=" * 40)
    
    try:
        from autonomous_business.orchestrator.monitor import SystemMonitor
        
        # Initialize monitor
        monitor = SystemMonitor(monitoring_interval=5)  # 5 second intervals for demo
        
        # Start monitoring
        print("🔍 Starting system monitoring...")
        await monitor.start_monitoring()
        
        # Wait a bit for metrics collection
        await asyncio.sleep(10)
        
        # Get current status
        print("📈 Current system status:")
        status = monitor.get_current_status()
        
        if 'error' not in status:
            metrics = status['system_metrics']
            print(f"   - CPU usage: {metrics['cpu_percent']:.1f}%")
            print(f"   - Memory usage: {metrics['memory_percent']:.1f}%")
            print(f"   - Disk usage: {metrics['disk_usage_percent']:.1f}%")
            print(f"   - Active processes: {metrics['active_processes']}")
            print(f"   - System uptime: {metrics['uptime_hours']:.1f} hours")
            print(f"   - Overall health: {status['overall_health']}")
        
        # Generate performance report
        print("\n📋 Performance report (last 1 hour):")
        report = monitor.get_performance_report(hours=1)
        
        if 'error' not in report:
            print(f"   - Data points collected: {report['data_points']}")
            if report['data_points'] > 0:
                cpu_stats = report['cpu_stats']
                print(f"   - CPU average: {cpu_stats['average']:.1f}%")
                print(f"   - CPU max: {cpu_stats['max']:.1f}%")
                print(f"   - Performance grade: {report['performance_grade']}")
                
                if report['recommendations']:
                    print("   - Recommendations:")
                    for rec in report['recommendations']:
                        print(f"     • {rec}")
        
        # Stop monitoring
        print("\n⏹️  Stopping monitoring...")
        await monitor.stop_monitoring()
        print("✅ Monitoring stopped")
        
    except Exception as e:
        print(f"❌ Error during monitoring example: {e}")
        logging.exception("Monitoring example failed")


async def main():
    """Main example function."""
    
    print("🎯 Autonomous Digital Business System")
    print("🤖 Comprehensive Example Demonstration")
    print("=" * 80)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run basic usage example
    await example_basic_usage()
    
    # Run plugin system example
    await example_plugin_usage()
    
    # Run monitoring example
    await example_monitoring()
    
    print("\n" + "=" * 80)
    print("✅ All examples completed successfully!")
    print("📚 Check the README.md for more detailed documentation.")
    print("🔧 Customize the .env file with your API keys for full functionality.")
    print(f"⏰ Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️  Example interrupted by user")
    except Exception as e:
        print(f"\n❌ Example failed with error: {e}")
        logging.exception("Main example failed")