#!/usr/bin/env python3
"""
Example usage of PDT Ingest - demonstrates installing from artifacts and basic usage.

This script shows how to:
1. Download and install wheel from GCS artifact store
2. Run a minimal ingest operation locally
3. Verify artifact integrity using checksums
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any
import tempfile
import urllib.request


def download_artifact_manifest(project_id: str, version: str) -> Dict[str, Any]:
    """Download artifact manifest from GCS."""
    manifest_url = f"gs://pdt-artifacts-{project_id}/manifests/{version}/artifact_manifest.json"
    
    # Download using gsutil
    try:
        result = subprocess.run(
            ["gsutil", "cat", manifest_url],
            capture_output=True,
            text=True,
            check=True
        )
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to download manifest: {e}")
        sys.exit(1)


def verify_wheel_integrity(wheel_path: Path, expected_hash: str) -> bool:
    """Verify wheel integrity using SHA256 hash."""
    with open(wheel_path, "rb") as f:
        actual_hash = hashlib.sha256(f.read()).hexdigest()
    
    return actual_hash == expected_hash


def download_and_install_wheel(project_id: str, version: str) -> None:
    """Download wheel from GCS and install it."""
    print(f"🔍 Fetching artifact manifest for version {version}...")
    
    # Download manifest
    manifest = download_artifact_manifest(project_id, version)
    wheel_location = manifest["artifacts"]["wheel_location"]
    
    print(f"📦 Downloading wheel from: {wheel_location}")
    
    # Create temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Download wheel and checksums
        wheel_pattern = "pdt_ingest-*.whl"
        subprocess.run([
            "gsutil", "cp", f"{wheel_location}*.whl", str(temp_path)
        ], check=True)
        
        subprocess.run([
            "gsutil", "cp", f"{wheel_location}sha256sums.txt", str(temp_path)
        ], check=True)
        
        # Find downloaded wheel
        wheel_files = list(temp_path.glob(wheel_pattern))
        if not wheel_files:
            print("❌ No wheel file found")
            sys.exit(1)
        
        wheel_path = wheel_files[0]
        print(f"📁 Downloaded: {wheel_path.name}")
        
        # Verify integrity
        checksums_path = temp_path / "sha256sums.txt"
        if checksums_path.exists():
            print("🔐 Verifying wheel integrity...")
            
            with open(checksums_path) as f:
                for line in f:
                    if wheel_path.name in line:
                        expected_hash = line.split()[0]
                        if verify_wheel_integrity(wheel_path, expected_hash):
                            print("✅ Wheel integrity verified!")
                        else:
                            print("❌ Wheel integrity check failed!")
                            sys.exit(1)
                        break
        else:
            print("⚠️  No checksums file found, skipping integrity check")
        
        # Install wheel
        print("📦 Installing wheel...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", str(wheel_path)
        ], check=True)
        
        print("✅ Wheel installed successfully!")


def run_minimal_ingest_example() -> None:
    """Run a minimal ingest operation to demonstrate functionality."""
    print("\n🚀 Running minimal ingest example...")
    
    try:
        # Import the installed package
        from pdt_ingest.main import app
        from fastapi.testclient import TestClient
        
        # Create test client
        client = TestClient(app)
        
        # Test endpoints
        print("🔍 Testing API endpoints...")
        
        # Test root endpoint
        response = client.get("/")
        print(f"  GET / -> {response.status_code}: {response.json()}")
        
        # Test health endpoint
        response = client.get("/health")
        print(f"  GET /health -> {response.status_code}: {response.json()}")
        
        # Test readiness endpoint
        response = client.get("/ready")
        print(f"  GET /ready -> {response.status_code}: {response.json()}")
        
        print("✅ Minimal ingest example completed successfully!")
        
    except ImportError as e:
        print(f"❌ Failed to import pdt_ingest: {e}")
        print("Make sure the wheel is properly installed")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error running example: {e}")
        sys.exit(1)


def show_artifact_info(project_id: str, version: str) -> None:
    """Display information about the artifacts."""
    print(f"\n📋 Artifact Information (Project: {project_id}, Version: {version})")
    
    try:
        manifest = download_artifact_manifest(project_id, version)
        
        print(f"  🔗 Commit Hash: {manifest['commit_hash']}")
        print(f"  🏷️  Tag: {manifest['tag']}")
        print(f"  📅 Build Time: {manifest['build_timestamp']}")
        print(f"  🛠️  Builder: {manifest['builder_user']}")
        print(f"  🐳 Image: {manifest['artifacts']['image']}")
        print(f"  📦 Wheel: {manifest['artifacts']['wheel_location']}")
        print(f"  📋 SBOM: {manifest['artifacts']['sbom_location']}")
        print(f"  🔒 Security Report: {manifest['artifacts']['security_report']}")
        
    except Exception as e:
        print(f"❌ Failed to fetch artifact info: {e}")


def main():
    """Main function to demonstrate usage."""
    if len(sys.argv) < 3:
        print("Usage: python example_usage.py <project_id> <version>")
        print("Example: python example_usage.py my-gcp-project v1.2.0")
        sys.exit(1)
    
    project_id = sys.argv[1]
    version = sys.argv[2]
    
    print("🎯 PDT Ingest - Example Usage")
    print("=" * 50)
    
    # Check prerequisites
    print("🔧 Checking prerequisites...")
    
    # Check if gsutil is available
    try:
        subprocess.run(["gsutil", "version"], capture_output=True, check=True)
        print("  ✅ gsutil available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("  ❌ gsutil not found. Please install Google Cloud SDK.")
        sys.exit(1)
    
    # Check if pip is available
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], 
                      capture_output=True, check=True)
        print("  ✅ pip available")
    except subprocess.CalledProcessError:
        print("  ❌ pip not found")
        sys.exit(1)
    
    try:
        # Show artifact information
        show_artifact_info(project_id, version)
        
        # Download and install wheel
        download_and_install_wheel(project_id, version)
        
        # Run example
        run_minimal_ingest_example()
        
        print("\n🎉 Example completed successfully!")
        print("\n💡 Next steps:")
        print("  - Explore the installed package: python -c 'import pdt_ingest; print(pdt_ingest.__version__)'")
        print("  - Run the web server: python -m pdt_ingest.main")
        print("  - Check the API documentation at http://localhost:8080/docs")
        
    except KeyboardInterrupt:
        print("\n⏹️  Example interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()