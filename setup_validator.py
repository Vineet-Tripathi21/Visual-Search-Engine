#!/usr/bin/env python3
"""
Quick starter script for the Visual Search project.
Run this from the project root to validate setup and start services.
"""

import os
import sys
import subprocess
import time
from pathlib import Path

# Ensure UTF-8 encoding on standard output for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def print_step(step_num, message):
    """Print a formatted step message."""
    print(f"\n{'='*60}")
    print(f"Step {step_num}: {message}")
    print('='*60)


def check_command(cmd, version_flag="--version"):
    """Check if a command is available and return its version."""
    try:
        result = subprocess.run(
            f"{cmd} {version_flag}",
            shell=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except Exception:
        return None


def main():
    print("\n" + "="*60)
    print("🚀 Visual Search Local Setup Validator")
    print("="*60)
    
    # Check prerequisites
    print_step(1, "Checking Prerequisites")
    
    checks = {
        "Python": ("python", "--version"),
        "Node.js": ("node", "--version"),
        "PostgreSQL": ("psql", "--version"),
    }
    
    all_good = True
    for tool, (cmd, flag) in checks.items():
        version = check_command(cmd, flag)
        if version:
            print(f"✅ {tool}: {version}")
        else:
            print(f"❌ {tool}: NOT FOUND")
            all_good = False
    
    if not all_good:
        print("\n⚠️  Some prerequisites are missing. Please install them.")
        print("See LOCAL_SETUP.md for detailed instructions.")
        return 1
    
    # Check PostgreSQL connection
    print_step(2, "Checking PostgreSQL Connection")
    # Use password from default configuration
    env = {**os.environ, "PGPASSWORD": "password"}
    result = subprocess.run(
        "psql -U postgres -c \"SELECT version();\" 2>&1",
        shell=True,
        capture_output=True,
        text=True,
        env=env
    )
    if result.returncode == 0:
        print("✅ PostgreSQL is running and accessible")
    else:
        print("❌ Cannot connect to PostgreSQL")
        print("   Make sure PostgreSQL is running and your password is correct")
        print("   See LOCAL_SETUP.md for troubleshooting")
        return 1
    
    # Check database exists
    print_step(3, "Checking visual_search Database")
    result = subprocess.run(
        "psql -U postgres -c \"SELECT datname FROM pg_database WHERE datname='visual_search';\" 2>&1",
        shell=True,
        capture_output=True,
        text=True,
        env=env
    )
    if "visual_search" in result.stdout:
        print("✅ visual_search database exists")
    else:
        print("⚠️  visual_search database not found. Creating it...")
        result = subprocess.run(
            "psql -U postgres -c \"CREATE DATABASE visual_search;\" 2>&1",
            shell=True,
            capture_output=True,
            text=True,
            env=env
        )
        if result.returncode == 0:
            print("✅ Database created successfully")
        else:
            print(f"❌ Failed to create database: {result.stderr}")
            return 1
    
    # Check .env file
    print_step(4, "Checking Configuration")
    backend_dir = Path("backend")
    env_file = backend_dir / ".env"
    
    if env_file.exists():
        print(f"✅ .env file found at {env_file}")
    else:
        print(f"⚠️  .env file not found. Creating from template...")
        env_example = backend_dir / ".env.example"
        if env_example.exists():
            with open(env_example, "r") as f:
                content = f.read()
            with open(env_file, "w") as f:
                f.write(content)
            print(f"✅ .env created. Please update with your PostgreSQL password!")
        else:
            print("❌ .env.example not found")
            return 1
    
    # Check Python venv
    print_step(5, "Checking Python Virtual Environment")
    venv_dir = backend_dir / "venv"
    python_exe = venv_dir / "Scripts" / "python.exe" if sys.platform == "win32" else venv_dir / "bin" / "python"
    
    if venv_dir.exists():
        print(f"✅ Virtual environment found at {venv_dir}")
    else:
        print(f"⚠️  Virtual environment not found. Creating...")
        result = subprocess.run(
            "python -m venv venv",
            shell=True,
            cwd=str(backend_dir),
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"✅ Virtual environment created")
        else:
            print(f"❌ Failed to create venv: {result.stderr}")
            return 1
    
    # Summary
    print_step(6, "Setup Validation Complete")
    print("""
✅ All systems are ready to go!

Next steps to run your project:

📍 Terminal 1 - Backend (FastAPI):
   cd backend
   .\\venv\\Scripts\\Activate.ps1  (Windows PowerShell)
   source venv/bin/activate      (Linux/Mac)
   pip install -r requirements.txt
   python -m scripts.seed_database
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

📍 Terminal 2 - Frontend (React/Vite):
   cd frontend
   npm install
   npm run dev

🌐 Open your browser:
   Frontend: http://localhost:5173
   Backend API Docs: http://localhost:8000/docs
    """)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
