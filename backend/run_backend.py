"""
Helper script untuk menjalankan backend dengan konfigurasi yang tepat
Usage: python run_backend.py
"""
import sys
import subprocess
import os
from pathlib import Path

# Set working directory to backend folder
backend_dir = Path(__file__).parent
os.chdir(backend_dir)

def check_docker_services():
    """Check if required Docker services are running"""
    print("🔍 Checking Docker services...")
    
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=yellme", "--format", "{{.Names}}"],
            capture_output=True,
            text=True,
            check=False
        )
        
        services = result.stdout.strip().split('\n') if result.stdout.strip() else []
        required_services = ["yellme_mongodb", "yellme_redis"]
        
        print(f"   Found services: {', '.join(services) if services else 'None'}")
        
        missing = []
        for service in required_services:
            if service not in services:
                missing.append(service)
        
        if missing:
            print(f"\n⚠️  Warning: Missing Docker services: {', '.join(missing)}")
            print(f"   Please run: docker-compose up -d mongodb redis")
            return False
        
        print("✅ All required Docker services are running")
        return True
        
    except FileNotFoundError:
        print("⚠️  Docker command not found. Make sure Docker is installed.")
        return False
    except Exception as e:
        print(f"⚠️  Error checking Docker: {e}")
        return False

def main():
    """Main function to run backend"""
    print("=" * 70)
    print("🚀 Starting YeLLMe Backend (Python Direct Mode)")
    print("=" * 70)
    print()
    
    # Check Docker services
    docker_ok = check_docker_services()
    if not docker_ok:
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            print("❌ Aborted. Please start Docker services first.")
            sys.exit(1)
    
    print()
    print("📦 Starting backend server...")
    print("   Backend will run on: http://localhost:5000")
    print("   API docs available at: http://localhost:5000/api/docs")
    print()
    print("   Press CTRL+C to stop the server")
    print("-" * 70)
    print()
    
    # Run uvicorn
    try:
        # Use uvicorn directly
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "app.main:app",
            "--host", "0.0.0.0",
            "--port", "5000",
            "--reload"  # Enable auto-reload for development
        ])
    except KeyboardInterrupt:
        print("\n\n✅ Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

