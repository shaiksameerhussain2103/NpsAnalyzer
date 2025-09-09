#!/usr/bin/env python3
"""
Setup script for development environment.
"""

import os
import subprocess
import sys
from pathlib import Path


def run_command(command, description):
    """Run a command and handle errors."""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Error: {e}")
        if e.stdout:
            print(f"   Output: {e.stdout}")
        if e.stderr:
            print(f"   Error output: {e.stderr}")
        return False


def main():
    """Main setup function."""
    print("🚀 Setting up Automation Script Agent development environment...")
    
    # Check Python version
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python version: {sys.version}")
    
    # Change to project directory
    project_dir = Path(__file__).parent.parent
    os.chdir(project_dir)
    print(f"📁 Working directory: {project_dir}")
    
    # Create virtual environment
    if not Path("venv").exists():
        success = run_command(
            f"{sys.executable} -m venv venv",
            "Creating virtual environment"
        )
        if not success:
            sys.exit(1)
    else:
        print("✅ Virtual environment already exists")
    
    # Determine activation script based on OS
    if os.name == 'nt':  # Windows
        activate_script = "venv\\Scripts\\activate"
        pip_cmd = "venv\\Scripts\\pip"
        python_cmd = "venv\\Scripts\\python"
    else:  # Unix/Linux/macOS
        activate_script = "venv/bin/activate"
        pip_cmd = "venv/bin/pip"
        python_cmd = "venv/bin/python"
    
    print(f"\n📝 To activate the virtual environment, run:")
    if os.name == 'nt':
        print(f"   .\\{activate_script}")
    else:
        print(f"   source {activate_script}")
    
    # Upgrade pip
    success = run_command(
        f"{pip_cmd} install --upgrade pip",
        "Upgrading pip"
    )
    if not success:
        sys.exit(1)
    
    # Install development dependencies
    success = run_command(
        f"{pip_cmd} install -e \".[dev,test]\"",
        "Installing development dependencies"
    )
    if not success:
        sys.exit(1)
    
    # Install pre-commit hooks
    success = run_command(
        f"{python_cmd} -m pre_commit install",
        "Installing pre-commit hooks"
    )
    if not success:
        print("⚠️  Pre-commit installation failed, but continuing...")
    
    # Create necessary directories
    directories = ["logs", "temp", "docs"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    # Run initial tests
    print("\n🧪 Running initial tests...")
    test_result = run_command(
        f"{python_cmd} -m pytest tests/ -v --tb=short",
        "Running test suite"
    )
    
    if test_result:
        print("\n🎉 Setup completed successfully!")
        print("\n📚 Next steps:")
        print("   1. Activate the virtual environment")
        print("   2. Review and customize config/development.yaml")
        print("   3. Run: automation-agent --help")
        print("   4. Run: automation-agent init-config sample_config.yaml")
        print("   5. Start developing!")
    else:
        print("\n⚠️  Setup completed with test failures")
        print("   Please check the test output above")
        sys.exit(1)


if __name__ == "__main__":
    main()
