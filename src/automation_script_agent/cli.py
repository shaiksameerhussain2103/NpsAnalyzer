"""
Command-line interface for the automation script agent.
"""

import sys
import click
from pathlib import Path
from typing import Optional

from automation_script_agent import AutomationAgent
from automation_script_agent.core.config import Config
from automation_script_agent.core.exceptions import AutomationAgentError


@click.group()
@click.version_option(version="1.0.0", prog_name="automation-agent")
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    help="Path to configuration file",
)
@click.option(
    "--log-level",
    "-l",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]),
    default="INFO",
    help="Set logging level",
)
@click.option("--debug", "-d", is_flag=True, help="Enable debug mode")
@click.pass_context
def cli(ctx, config: Optional[Path], log_level: str, debug: bool):
    """
    Automation Script Agent - A production-grade automation tool.
    """
    ctx.ensure_object(dict)

    try:
        # Load configuration
        if config:
            agent_config = Config.from_file(config)
        else:
            # Try to load default config or create from environment
            default_config_path = Path("config/production.yaml")
            if default_config_path.exists():
                agent_config = Config.from_file(default_config_path)
            else:
                agent_config = Config.from_env()

        # Override with CLI options
        if debug:
            agent_config.debug = True

        if log_level:
            agent_config.logging.level = log_level

        # Merge with environment variables
        agent_config = agent_config.merge_with_env()

        ctx.obj["config"] = agent_config

    except Exception as e:
        click.echo(f"Error loading configuration: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--daemon", "-d", is_flag=True, help="Run in daemon mode")
@click.option("--parallel", "-p", is_flag=True, help="Execute tasks in parallel")
@click.option("--task", "-t", help="Execute only the specified task")
@click.pass_context
def run(ctx, daemon: bool, parallel: bool, task: Optional[str]):
    """
    Run automation tasks according to configuration.
    """
    config = ctx.obj["config"]

    # Override parallel execution if specified
    if parallel:
        config.parallel_execution = True

    try:
        with AutomationAgent(config) as agent:
            if task:
                # Run single task
                result = agent.run_single_task(task)
                if result["success"]:
                    click.echo(f"✓ Task '{task}' completed successfully")
                    if config.debug:
                        click.echo(
                            f"Execution time: {result.get('execution_time_formatted', 'N/A')}"
                        )
                else:
                    click.echo(
                        f"✗ Task '{task}' failed: {result.get('error', 'Unknown error')}",
                        err=True,
                    )
                    sys.exit(1)
            else:
                # Run all tasks
                if daemon:
                    click.echo("Running in daemon mode... Press Ctrl+C to stop")
                    # TODO: Implement daemon mode with periodic execution
                    result = agent.run()
                else:
                    result = agent.run()

                # Display summary
                summary = result.get("summary", {})
                click.echo(f"\nExecution Summary:")
                click.echo(f"Total tasks: {summary.get('total_tasks', 0)}")
                click.echo(f"Successful: {summary.get('successful_tasks', 0)}")
                click.echo(f"Failed: {summary.get('failed_tasks', 0)}")
                click.echo(f"Success rate: {summary.get('success_rate', 0):.1f}%")

                if summary.get("failed_tasks", 0) > 0:
                    failed_tasks = summary.get("failed_task_names", [])
                    click.echo(f"Failed tasks: {', '.join(failed_tasks)}")
                    sys.exit(1)

    except AutomationAgentError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except KeyboardInterrupt:
        click.echo("\nOperation cancelled by user")
        sys.exit(130)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        if config.debug:
            import traceback

            traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.pass_context
def status(ctx):
    """
    Show agent status and configuration.
    """
    config = ctx.obj["config"]

    try:
        with AutomationAgent(config) as agent:
            status_info = agent.get_status()

            click.echo("Agent Status:")
            click.echo(f"  Version: {status_info['agent_version']}")
            click.echo(f"  Environment: {status_info['environment']}")
            click.echo(f"  Total tasks: {status_info['total_tasks']}")
            click.echo(f"  Enabled tasks: {status_info['enabled_tasks']}")
            click.echo(f"  Parallel execution: {status_info['parallel_execution']}")
            click.echo(f"  Max workers: {status_info['max_workers']}")
            click.echo(f"  Running: {status_info['running']}")

    except Exception as e:
        click.echo(f"Error getting status: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def health(ctx):
    """
    Perform health check.
    """
    config = ctx.obj["config"]

    try:
        with AutomationAgent(config) as agent:
            health_info = agent.health_check()

            status = health_info["status"]
            if status == "healthy":
                click.echo("✓ Agent is healthy")
            elif status == "unhealthy":
                click.echo("✗ Agent is unhealthy", err=True)
            else:
                click.echo(f"? Agent status: {status}")

            click.echo("\nHealth Checks:")
            for check_name, check_result in health_info["checks"].items():
                if check_result == "ok":
                    click.echo(f"  ✓ {check_name}: {check_result}")
                else:
                    click.echo(f"  ✗ {check_name}: {check_result}")

            if status != "healthy":
                sys.exit(1)

    except Exception as e:
        click.echo(f"Error performing health check: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def list_tasks(ctx):
    """
    List all configured tasks.
    """
    config = ctx.obj["config"]

    if not config.tasks:
        click.echo("No tasks configured")
        return

    click.echo("Configured Tasks:")
    for task in config.tasks:
        status_icon = "✓" if task.enabled else "✗"
        click.echo(f"  {status_icon} {task.name}")
        click.echo(f"    Command: {task.command}")
        click.echo(f"    Timeout: {task.timeout}s")
        click.echo(f"    Retries: {task.retry_count}")
        if task.working_directory:
            click.echo(f"    Working dir: {task.working_directory}")
        click.echo()


@cli.command()
@click.argument("task_name")
@click.pass_context
def task_info(ctx, task_name: str):
    """
    Show detailed information about a specific task.
    """
    config = ctx.obj["config"]

    task = config.get_task_by_name(task_name)
    if not task:
        click.echo(f"Task not found: {task_name}", err=True)
        sys.exit(1)

    click.echo(f"Task: {task.name}")
    click.echo(f"  Enabled: {task.enabled}")
    click.echo(f"  Command: {task.command}")
    click.echo(f"  Working directory: {task.working_directory or 'Current directory'}")
    click.echo(f"  Timeout: {task.timeout}s")
    click.echo(f"  Retry count: {task.retry_count}")
    click.echo(f"  Retry delay: {task.retry_delay}s")

    if task.environment:
        click.echo("  Environment variables:")
        for key, value in task.environment.items():
            click.echo(f"    {key}={value}")


@cli.command()
@click.option("--host", default="localhost", help="Host to bind the web server")
@click.option("--port", default=8080, type=int, help="Port to bind the web server")
@click.option("--debug", is_flag=True, help="Run in debug mode")
@click.option("--auto-src", "--auto-src-path", type=click.Path(exists=True, path_type=Path), help="Path to auto_src directory containing Java automation functions")
@click.pass_context
def web_ui(ctx, host: str, port: int, debug: bool, auto_src: Optional[Path]):
    """
    Start the web UI server.
    """
    config = ctx.obj["config"]
    
    # Add auto_src path to config if provided
    if auto_src:
        config.auto_src_path = str(auto_src)
    
    try:
        from automation_script_agent.web import create_app
        
        app = create_app(config)
        
        click.echo(f"🚀 Starting Web UI Server...")
        click.echo(f"   Host: {host}")
        click.echo(f"   Port: {port}")
        click.echo(f"   Environment: {config.environment}")
        click.echo(f"   Debug Mode: {debug or config.debug}")
        if auto_src:
            click.echo(f"   Auto Source Path: {auto_src}")
        click.echo()
        click.echo(f"🌐 Web UI available at: http://{host}:{port}")
        click.echo(f"📊 API Health Check: http://{host}:{port}/api/health")
        click.echo()
        click.echo("Press Ctrl+C to stop the server")
        
        app.run(
            host=host,
            port=port,
            debug=debug or config.debug,
            use_reloader=False
        )
        
    except ImportError:
        click.echo("Error: Web UI dependencies not installed. Run: pip install flask flask-cors", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error starting web server: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("output_path", type=click.Path(path_type=Path))
@click.option(
    "--environment",
    "-e",
    default="production",
    type=click.Choice(["development", "staging", "production"]),
    help="Environment type",
)
@click.pass_context
def init_config(ctx, output_path: Path, environment: str):
    """
    Generate a sample configuration file.
    """
    from automation_script_agent.core.config import TaskConfig

    # Create sample configuration
    sample_tasks = [
        TaskConfig(
            name="hello_world",
            command="echo 'Hello, World!'",
            timeout=30,
            enabled=True,
        ),
        TaskConfig(
            name="system_info",
            command="python -c \"import platform; print(f'Python {platform.python_version()} on {platform.system()}')\"",
            timeout=10,
            retry_count=1,
            enabled=True,
        ),
    ]

    sample_config = Config(
        environment=environment,
        debug=environment == "development",
        tasks=sample_tasks,
        parallel_execution=False,
        max_workers=2,
    )

    try:
        sample_config.save_to_file(output_path)
        click.echo(f"Sample configuration saved to: {output_path}")
        click.echo("Edit the configuration file and add your tasks.")

    except Exception as e:
        click.echo(f"Error saving configuration: {e}", err=True)
        sys.exit(1)


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
