#!/usr/bin/env python3
"""Download and verify TEI P5 Guidelines from Zenodo."""

import os
import sys
import json
import zipfile
import shutil
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

# Zenodo concept DOI (always points to latest P5 version)
CONCEPT_DOI = "10.5281/zenodo.3413524"
ZENODO_API_BASE = "https://zenodo.org/api/records"

# Target directory
TARGET_DIR = Path(__file__).parent / "tei-guidelines"


def get_latest_version_info():
    """Fetch latest version info from Zenodo API using concept DOI."""
    # Extract record ID from DOI
    record_id = CONCEPT_DOI.split("/")[-1]
    api_url = f"{ZENODO_API_BASE}/{record_id}"
    
    print(f"Fetching metadata from Zenodo...")
    print(f"API URL: {api_url}")
    
    try:
        req = Request(api_url, headers={'User-Agent': 'TEI-Docs-Bot/1.0'})
        with urlopen(req) as response:
            data = json.loads(response.read().decode())
        
        # Get version and files info
        version = data.get("metadata", {}).get("version", "unknown")
        files = data.get("files", [])
        
        print(f"✓ Latest version: {version}")
        print(f"✓ Available files: {len(files)}")
        
        return {
            "version": version,
            "files": files,
            "doi": data.get("doi", CONCEPT_DOI)
        }
    except URLError as e:
        print(f"❌ Error fetching metadata: {e}")
        sys.exit(1)


def find_release_file(files):
    """Find the main release ZIP file from the list."""
    # Look for files matching common patterns
    for file_info in files:
        filename = file_info.get("key", "")
        # Look for tei-*.zip pattern
        if filename.startswith("tei-") and filename.endswith(".zip"):
            return file_info
    
    # Fallback: return first ZIP file
    for file_info in files:
        if file_info.get("key", "").endswith(".zip"):
            return file_info
    
    return None


def download_file(url, dest_path, expected_size=None):
    """Download a file with progress indication."""
    print(f"Downloading from: {url}")
    print(f"Destination: {dest_path}")
    
    try:
        req = Request(url, headers={'User-Agent': 'TEI-Docs-Bot/1.0'})
        with urlopen(req) as response:
            total_size = int(response.headers.get('content-length', 0))
            
            if expected_size and total_size != expected_size:
                print(f"⚠️  Warning: Expected {expected_size} bytes, got {total_size}")
            
            downloaded = 0
            chunk_size = 8192
            
            with open(dest_path, 'wb') as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    
                    # Progress indicator
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f"\rProgress: {percent:.1f}% ({downloaded}/{total_size} bytes)", end='')
        
        print()  # New line after progress
        print(f"✓ Download complete: {dest_path}")
        return True
        
    except Exception as e:
        print(f"\n❌ Download failed: {e}")
        return False


def extract_zip(zip_path, extract_to):
    """Extract ZIP file."""
    print(f"Extracting {zip_path.name}...")
    
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # Get list of files
            file_list = zip_ref.namelist()
            print(f"  Found {len(file_list)} files in archive")
            
            # Extract all
            zip_ref.extractall(extract_to)
        
        print(f"✓ Extracted to: {extract_to}")
        return True
        
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        return False


def check_existing_version():
    """Check if TEI guidelines already exist and return version."""
    # Check for any tei-* directory
    parent = TARGET_DIR.parent
    existing = list(parent.glob("tei-*"))
    
    if existing:
        print(f"Found existing TEI installation(s):")
        for path in existing:
            print(f"  - {path.name}")
        return existing[0].name.replace("tei-", "")
    
    return None


def main():
    """Main download workflow."""
    print("=" * 70)
    print("TEI P5 Guidelines Download Utility")
    print("=" * 70)
    print()
    
    # Check existing version
    existing_version = check_existing_version()
    
    # Get latest version info
    version_info = get_latest_version_info()
    latest_version = version_info["version"]
    
    print()
    
    # Compare versions
    if existing_version:
        if existing_version == latest_version:
            print(f"✓ You already have the latest version: {latest_version}")
            response = input("\nDownload anyway? [y/N]: ").strip().lower()
            if response != 'y':
                print("Skipping download.")
                return
        else:
            print(f"⚠️  Update available: {existing_version} → {latest_version}")
    
    # Find the main release file
    release_file = find_release_file(version_info["files"])
    
    if not release_file:
        print("❌ Could not find release ZIP file")
        sys.exit(1)
    
    filename = release_file["key"]
    file_url = release_file["links"]["self"]
    file_size = release_file["size"]
    
    print(f"\nFile to download: {filename}")
    print(f"Size: {file_size / (1024*1024):.1f} MB")
    print()
    
    # Confirm download
    response = input("Proceed with download? [Y/n]: ").strip().lower()
    if response == 'n':
        print("Download cancelled.")
        return
    
    # Create temp directory
    temp_dir = Path(__file__).parent / ".temp_download"
    temp_dir.mkdir(exist_ok=True)
    
    # Download file
    zip_path = temp_dir / filename
    if not download_file(file_url, zip_path, file_size):
        shutil.rmtree(temp_dir, ignore_errors=True)
        sys.exit(1)
    
    print()
    
    # Extract
    parent_dir = Path(__file__).parent
    if not extract_zip(zip_path, parent_dir):
        shutil.rmtree(temp_dir, ignore_errors=True)
        sys.exit(1)
    
    # Clean up
    print("\nCleaning up...")
    shutil.rmtree(temp_dir, ignore_errors=True)
    
    print()
    print("=" * 70)
    print("✓ TEI Guidelines download complete!")
    print(f"  Version: {latest_version}")
    print(f"  DOI: {version_info['doi']}")
    print()
    print("Next steps:")
    print("  1. Update TEI_DOCS_PATH in .env if needed")
    print("  2. Run: python ingest.py")
    print("=" * 70)


if __name__ == "__main__":
    main()
