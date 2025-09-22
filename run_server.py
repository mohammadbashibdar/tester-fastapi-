#!/usr/bin/env python3
"""
Script to run the FastAPI server for endpoint testing
"""

import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install required packages"""
    print("Installing requirements...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False
    return True

def run_server():
    """Run the FastAPI server"""
    print("🚀 Starting Endpoint Performance Tester API Server...")
    print("📍 Server will be available at: http://localhost:3000")
    print("📚 API Documentation: http://localhost:3000/docs")
    print("🛑 Press Ctrl+C to stop the server")
    print("-" * 60)
    
    try:
        # Change to the script directory
        script_dir = Path(__file__).parent
        os.chdir(script_dir)
        
        # Run the server
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "api_server:app", 
            "--host", "0.0.0.0", 
            "--port", "3000", 
            "--reload"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Error running server: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("🔧 Endpoint Performance Tester API Server")
    print("=" * 60)
    
    # Install requirements first
    if install_requirements():
        run_server()
    else:
        print("❌ Failed to install requirements. Please install manually:")
        print("pip install -r requirements.txt")
        sys.exit(1)
