#!/usr/bin/env python3
"""
Deployment script for the automation script agent.
"""

import os
import subprocess
import sys
import argparse
from pathlib import Path
import yaml


def run_command(command, description, check=True):
    """Run a command and handle errors."""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=check, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} completed successfully")
        else:
            print(f"⚠️  {description} completed with warnings")
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Error: {e}")
        if e.stdout:
            print(f"   Output: {e.stdout}")
        if e.stderr:
            print(f"   Error output: {e.stderr}")
        return False


def validate_config(config_path):
    """Validate configuration file."""
    print(f"\n📋 Validating configuration: {config_path}")
    
    if not Path(config_path).exists():
        print(f"❌ Configuration file not found: {config_path}")
        return False
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        required_keys = ['environment', 'logging', 'tasks']
        for key in required_keys:
            if key not in config:
                print(f"❌ Missing required configuration key: {key}")
                return False
        
        print("✅ Configuration validation passed")
        return True
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False


def deploy_docker(image_name, config_path):
    """Deploy using Docker."""
    print(f"\n🐳 Deploying with Docker...")
    
    # Build Docker image
    success = run_command(
        f"docker build -t {image_name} .",
        "Building Docker image"
    )
    if not success:
        return False
    
    # Stop existing container if running
    run_command(
        f"docker stop {image_name} || true",
        "Stopping existing container",
        check=False
    )
    
    run_command(
        f"docker rm {image_name} || true",
        "Removing existing container",
        check=False
    )
    
    # Run new container
    config_dir = Path(config_path).parent.absolute()
    logs_dir = Path("logs").absolute()
    logs_dir.mkdir(exist_ok=True)
    
    docker_run_cmd = f"""docker run -d \
        --name {image_name} \
        --restart unless-stopped \
        -v {config_dir}:/app/config:ro \
        -v {logs_dir}:/app/logs \
        -e AUTOMATION_ENV=production \
        {image_name}"""
    
    success = run_command(
        docker_run_cmd,
        "Starting Docker container"
    )
    
    if success:
        print(f"\n🎉 Docker deployment completed!")
        print(f"   Container name: {image_name}")
        print(f"   View logs: docker logs -f {image_name}")
        print(f"   Check status: docker ps")
    
    return success


def deploy_systemd(service_name, install_path, config_path):
    """Deploy as systemd service."""
    print(f"\n🔧 Deploying as systemd service...")
    
    # Create systemd service file
    service_content = f"""[Unit]
Description=Automation Script Agent
After=network.target

[Service]
Type=simple
User=automation
Group=automation
WorkingDirectory={install_path}
Environment=AUTOMATION_ENV=production
ExecStart={install_path}/venv/bin/automation-agent --config {config_path} run
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    service_file = f"/etc/systemd/system/{service_name}.service"
    
    try:
        with open(service_file, 'w') as f:
            f.write(service_content)
        print(f"✅ Created systemd service file: {service_file}")
    except PermissionError:
        print(f"❌ Permission denied. Run with sudo to create systemd service.")
        return False
    
    # Reload systemd and enable service
    commands = [
        ("systemctl daemon-reload", "Reloading systemd"),
        (f"systemctl enable {service_name}", "Enabling service"),
        (f"systemctl start {service_name}", "Starting service"),
    ]
    
    for cmd, desc in commands:
        success = run_command(cmd, desc)
        if not success:
            return False
    
    print(f"\n🎉 Systemd deployment completed!")
    print(f"   Service name: {service_name}")
    print(f"   Check status: systemctl status {service_name}")
    print(f"   View logs: journalctl -u {service_name} -f")
    
    return True


def main():
    """Main deployment function."""
    parser = argparse.ArgumentParser(description="Deploy Automation Script Agent")
    parser.add_argument("--method", choices=["docker", "systemd", "local"], 
                       default="local", help="Deployment method")
    parser.add_argument("--config", default="config/production.yaml",
                       help="Configuration file path")
    parser.add_argument("--name", default="automation-script-agent",
                       help="Service/container name")
    parser.add_argument("--install-path", default="/opt/automation-script-agent",
                       help="Installation path for systemd deployment")
    
    args = parser.parse_args()
    
    print("🚀 Starting deployment of Automation Script Agent...")
    print(f"   Method: {args.method}")
    print(f"   Config: {args.config}")
    print(f"   Name: {args.name}")
    
    # Validate configuration
    if not validate_config(args.config):
        sys.exit(1)
    
    # Run pre-deployment checks
    print("\n🔍 Running pre-deployment checks...")
    
    # Check if running tests pass
    success = run_command(
        "python -m pytest tests/ -x",
        "Running test suite"
    )
    if not success:
        print("❌ Tests failed. Please fix issues before deployment.")
        sys.exit(1)
    
    # Deploy based on method
    if args.method == "docker":
        success = deploy_docker(args.name, args.config)
    elif args.method == "systemd":
        success = deploy_systemd(args.name, args.install_path, args.config)
    elif args.method == "local":
        print("\n📦 Local deployment:")
        print("   1. Ensure virtual environment is activated")
        print("   2. Install with: pip install -e .")
        print("   3. Run with: automation-agent --config {} run".format(args.config))
        success = True
    
    if success:
        print(f"\n🎉 Deployment completed successfully!")
        print("\n📚 Post-deployment checklist:")
        print("   ✓ Validate service is running")
        print("   ✓ Check logs for any errors")
        print("   ✓ Verify tasks are executing as expected")
        print("   ✓ Set up monitoring and alerting")
    else:
        print("\n❌ Deployment failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
