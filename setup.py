#!/usr/bin/env python
"""
Quick setup script for LLM Hallucination Detector
Run: python setup.py
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(cmd, description):
    """Run a command and print status"""
    print(f"\n{'='*60}")
    print(f"📦 {description}")
    print(f"{'='*60}")
    try:
        subprocess.run(cmd, shell=True, check=True)
        print(f"✅ {description} - Success!")
        return True
    except subprocess.CalledProcessError:
        print(f"❌ {description} - Failed!")
        return False

def main():
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║   🔥 LLM HALLUCINATION DETECTOR - QUICK SETUP 🔥          ║
    ║                                                            ║
    ║        Detect when LLMs make up facts                     ║
    ╚════════════════════════════════════════════════════════════╝
    """)
    
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    # Step 1: Check Python version
    print(f"\n🔍 Checking Python version...")
    if sys.version_info < (3, 9):
        print(f"❌ Python 3.9+ required. You have {sys.version}")
        return False
    print(f"✅ Python {sys.version.split()[0]} detected")
    
    # Step 2: Check if venv exists
    venv_path = project_root / "venv"
    if not venv_path.exists():
        print(f"\n📁 Creating virtual environment...")
        if not run_command(f"{sys.executable} -m venv venv", "Virtual environment creation"):
            return False
    else:
        print(f"✅ Virtual environment already exists")
    
    # Step 3: Install requirements
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt", "Installing dependencies"):
        return False
    
    # Step 4: Create .env if not exists
    env_path = project_root / ".env"
    env_example = project_root / ".env.example"
    
    if not env_path.exists() and env_example.exists():
        print(f"\n📝 Creating .env file...")
        with open(env_example) as example:
            with open(env_path, 'w') as env:
                env.write(example.read())
        print(f"✅ .env file created from template")
    
    # Step 5: Run migrations
    if not run_command(f"{sys.executable} manage.py migrate", "Running database migrations"):
        return False
    
    # Step 6: Load sample data option
    print(f"\n💾 Sample data?")
    response = input("Load sample data? (y/n): ").strip().lower()
    if response == 'y':
        run_command(f"{sys.executable} manage.py shell < load_sample_data.py", "Loading sample data")
    
    # Step 7: Success message
    print(f"""
    
    {'='*60}
    ✅ SETUP COMPLETE!
    {'='*60}
    
    🚀 Next steps:
    
    1. Create admin account:
       python manage.py createsuperuser
    
    2. Start development server:
       python manage.py runserver
    
    3. Open browser and go to:
       http://localhost:8000/
    
    📚 For detailed setup instructions, see SETUP.md
    
    Happy detecting! 🔥
    """)
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
