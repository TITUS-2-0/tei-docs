#!/usr/bin/env python3
"""Download and verify TEI P5 Guidelines from GitHub releases."""

import os
import sys
import json
import zipfile
import shutil
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

# GitHub repository
GITHUB_REPO = "TEIC/TEI"
GITHUB_API_BASE = "https://api.github.com/repos"

# Target directory
TARGET_DIR = Path(__file__).parent / "tei-guidelines"


def get_latest_release_info():
    """Fetch latest release info from GitHub API."""
    api_url = f"{GITHUB_API_BASE}/{GITHUB_REPO}/releases/latest"
    
    print(f"Fetching latest release from GitHub...")
    print(f"API URL: {api_url}")
    
    try:
        req = Request(api_url, headers={'User-Agent': 'TEI-Docs-Bot/1.0'})
        with urlopen(req) as response:
            data = json.loads(response.read().decode())
        
        version = data.get("tag_name", "unknown")
        name = data.get("name", version)
        assets = data.get("assets", [])
        
        print(f"✓ Latest release: {name}")
        print(f"✓ Tag: {version}")
        print(f"✓ Available assets: {len(assets)}")
        
        return {
            "version": version,
            "name": name,
            "assets": assets,
            "html_url": data.get("html_url", "")
        }
    except URLError as e:
        print(f"❌ Error fetching release info: {e}")
        sys.exit(1)


def get_specific_release_info(version):
    """Fetch specific release info from GitHub API."""
    # Clean version tag (remove 'v' prefix if present)
    if not version.startswith('v') and not version.startswith('P'):
        version = f"P{version}"
    
    api_url = f"{GITHUB_API_BASE}/{GITHUB_REPO}/releases/tags/{version}"
    
    print(f"Fetching release {version} from GitHub...")
    print(f"API URL: {api_url}")
    
    try:
        req = Request(api_url, headers={'User-Agent': 'TEI-Docs-Bot/1.0'})
        with urlopen(req) as response:
            data = json.loads(response.read().decode())
        
        name = data.get("name", version)
        assets = data.get("assets", [])
        
        print(f"✓ Release: {name}")
        print(f"✓ Tag: {version}")
        print(f"✓ Available assets: {len(assets)}")
        
        return {
            "version": version,
            "name": name,
            "assets": assets,
            "html_url": data.get("html_url", "")
        }
    except URLError as e:
        print(f"❌ Error fetching release info: {e}")
        print(f"Tip: Check available releases at: https://github.com/{GITHUB_REPO}/releases")
        sys.exit(1)


def find_release_file(assets):
    """Find the main release ZIP file from the list."""
    # Look for files matching common patterns (tei-*.zip)
    for asset in assets:
        name = asset.get("name", "")
        # Look for tei-*.zip pattern
        if name.startswith("tei-") and name.endswith(".zip"):
            return asset
    
    # Fallback: return first ZIP file
    for asset in assets:
        if asset.get("name", "").endswith(".zip"):
            return asset
    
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
    existing = sorted(parent.glob("tei-*"), reverse=True)
    
    if existing:
        print(f"Found existing TEI installation(s):")
        for path in existing:
            print(f"  - {path.name}")
        return existing[0].name.replace("tei-", "")
    
    return None


def main():
    """Main download workflow."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Download TEI P5 Guidelines from GitHub')
    parser.add_argument('version', nargs='?', help='Specific version to download (e.g., 4.11.0 or P5.4.11.0)')
    args = parser.parse_args()
    
    print("=" * 70)
    print("TEI P5 Guidelines Download Utility")
    print("Source: GitHub (TEIC/TEI)")
    print("=" * 70)
    print()
    
    # Check existing version
    existing_version = check_existing_version()
    
    # Get release info
    if args.version:
        release_info = get_specific_release_info(args.version)
    else:
        release_info = get_latest_release_info()
    
    version = release_info["version"]
    
    print()
    
    # Compare versions
    if existing_version:
        if existing_version == version or existing_version == version.lstrip('P'):
            print(f"✓ You already have this version: {version}")
            response = input("\nDownload anyway? [y/N]: ").strip().lower()
            if response != 'y':
                print("Skipping download.")
                return
        else:
            print(f"⚠️  Different version found: {existing_version}")
            if not args.version:
                print(f"    Latest available: {version}")
    
    # Find the main release file
    release_file = find_release_file(release_info["assets"])
    
    if not release_file:
        print("❌ Could not find release ZIP file")
        print(f"Visit: {release_info['html_url']}")
        sys.exit(1)
    
    filename = release_file["name"]
    file_url = release_file["browser_download_url"]
    file_size = release_file["size"]
    
    print(f"\nFile to download: {filename}")
    print(f"Size: {file_size / (1024*1024):.1f} MB")
    print(f"URL: {file_url}")
    print()
    
    # Confirm download
    if not args.version:  # Auto-confirm if specific version requested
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
    
    # Create target directory for this version
    parent_dir = Path(__file__).parent
    # Clean version string for directory name (remove 'P' prefix if present)
    version_clean = version.lstrip('P').lstrip('v')
    target_extract_dir = parent_dir / f"tei-{version_clean}"
    
    # Check if directory already exists
    if target_extract_dir.exists():
        print(f"⚠️  Directory {target_extract_dir.name} already exists")
        response = input("Overwrite? [y/N]: ").strip().lower()
        if response != 'y':
            print("Extraction cancelled.")
            shutil.rmtree(temp_dir, ignore_errors=True)
            return
        shutil.rmtree(target_extract_dir)
    
    # Create the directory and extract
    target_extract_dir.mkdir(exist_ok=True)
    if not extract_zip(zip_path, target_extract_dir):
        shutil.rmtree(temp_dir, ignore_errors=True)
        shutil.rmtree(target_extract_dir, ignore_errors=True)
        sys.exit(1)
    
    # GitHub releases extract into a subdirectory, move contents up if needed
    subdirs = [d for d in target_extract_dir.iterdir() if d.is_dir()]
    if len(subdirs) == 1 and subdirs[0].name.startswith('tei'):
        # Move contents of subdirectory up one level
        subdir = subdirs[0]
        for item in subdir.iterdir():
            shutil.move(str(item), str(target_extract_dir / item.name))
        subdir.rmdir()
    
    # Clean up
    print("\nCleaning up...")
    shutil.rmtree(temp_dir, ignore_errors=True)
    
    print()
    print("=" * 70)
    print("✓ TEI Guidelines download complete!")
    print(f"  Version: {version}")
    print(f"  Directory: {target_extract_dir.name}")
    print(f"  Source: GitHub - {GITHUB_REPO}")
    print()
    print("Next steps:")
    print(f"  1. Update .env: TEI_DOCS_PATH=./{target_extract_dir.name}/doc/tei-p5-doc/en/html")
    print("  2. Run: just ingest")
    print("=" * 70)


if __name__ == "__main__":
    main()
