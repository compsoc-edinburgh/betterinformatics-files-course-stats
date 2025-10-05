import boto3
import os
from pathlib import Path
from tqdm import tqdm
import sys

# PDF files to download based on academic years
PDF_FILES = [
    "10-11-stats.pdf",
    "11-12-stats.pdf",
    "12-13-stats.pdf",
    "13-14-stats.pdf",
    "14-15-stats.pdf",
    "15-16-stats.pdf",
    "16-17-stats.pdf",
    "17-18-stats.pdf",
    "18-19-stats.pdf",
    "19-20-stats.pdf",
    "20-21-stats.pdf",
    "21-22-stats.pdf",
    "22-23-stats.pdf",
]

CSV_FILES = [
    "23-24 and 24-25.csv",
]

def get_minio_credentials():
    """Get Minio credentials from environment variables"""
    endpoint = os.getenv('MINIO_ENDPOINT', 'minio:9000')
    access_key = os.getenv('MINIO_ACCESS_KEY', 'minio')
    secret_key = os.getenv('MINIO_SECRET_KEY', 'minio123')
    bucket = os.getenv('MINIO_BUCKET', 'community-solutions')
    prefix = os.getenv('MINIO_PREFIX', 'course-stats/')

    # Allow overriding with specific values
    if '--endpoint' in sys.argv:
        idx = sys.argv.index('--endpoint')
        endpoint = sys.argv[idx + 1]

    return endpoint, access_key, secret_key, bucket, prefix

def download_pdfs(dry_run=False):
    """
    Download PDF files from Minio if they don't exist locally.

    Args:
        dry_run: If True, only show what would be downloaded without actually downloading
    """
    print("=" * 80)
    print("📥 MINIO PDF DOWNLOADER")
    print("=" * 80)
    print()

    # Get Minio credentials
    endpoint, access_key, secret_key, bucket, prefix = get_minio_credentials()

    print(f"🔧 Configuration:")
    print(f"   Minio Endpoint: {endpoint}")
    print(f"   Bucket: {bucket}")
    print(f"   Prefix: {prefix}")
    print(f"   Access Key: {access_key[:4]}...") if len(access_key) > 4 else print(f"   Access Key: {access_key}")
    print()

    # Check which files are missing
    files_to_download = []
    files_present = []

    for pdf_file in PDF_FILES + CSV_FILES:
        if not Path(pdf_file).exists():
            files_to_download.append(pdf_file)
        else:
            files_present.append(pdf_file)

    print(f"📊 File Status:")
    print(f"   ✅ Present locally: {len(files_present)} files")
    print(f"   📥 Need to download: {len(files_to_download)} files")
    print()

    if len(files_present) > 0:
        print("✅ Files already present:")
        for f in files_present:
            print(f"   {f}")
        print()

    if len(files_to_download) == 0:
        print("✨ All files are already present locally. Nothing to download!")
        return

    if dry_run:
        print("🔍 DRY RUN MODE - Would download:")
        for f in files_to_download:
            print(f"   {prefix}{f} -> {f}")
        print()
        print("Run without --dry-run to actually download files")
        return

    # Create S3 client for Minio
    try:
        s3_client = boto3.client(
            's3',
            endpoint_url=f'http://{endpoint}',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )

        # Test connection by listing buckets
        s3_client.list_buckets()
        print("✅ Connected to Minio successfully")
        print()

    except Exception as e:
        print(f"❌ Failed to connect to Minio: {e}")
        print()
        print("💡 Make sure:")
        print("   1. Minio is running and accessible")
        print("   2. Environment variables are set correctly:")
        print("      - MINIO_ENDPOINT (default: minio:9000)")
        print("      - MINIO_ACCESS_KEY (default: minio)")
        print("      - MINIO_SECRET_KEY (default: minio123)")
        print("      - MINIO_BUCKET (default: community-solutions)")
        print("      - MINIO_PREFIX (default: course-stats/)")
        print()
        print("   Or use flags: --endpoint <host:port>")
        return

    # Download files
    print(f"📥 Downloading {len(files_to_download)} files...")
    print()

    downloaded = 0
    failed = 0

    for filename in tqdm(files_to_download, desc="Downloading", unit="file"):
        try:
            s3_key = f"{prefix}{filename}"
            s3_client.download_file(bucket, s3_key, filename)
            downloaded += 1
        except Exception as e:
            print(f"\n   ⚠️  Failed to download {filename}: {e}")
            failed += 1

    print()
    print("=" * 80)
    print(f"✅ Download complete!")
    print(f"   Downloaded: {downloaded} files")
    if failed > 0:
        print(f"   Failed: {failed} files")
    print("=" * 80)

def main():
    """Main function"""
    dry_run = '--dry-run' in sys.argv or '-n' in sys.argv

    if '--help' in sys.argv or '-h' in sys.argv:
        print("""
PDF Downloader for Course Statistics
=====================================

Downloads historical grade statistics PDF files from Minio storage.

Usage:
    python download_pdfs.py [options]

Options:
    --dry-run, -n           Show what would be downloaded without downloading
    --endpoint <host:port>  Override Minio endpoint (default: from MINIO_ENDPOINT env)
    --help, -h              Show this help message

Environment Variables:
    MINIO_ENDPOINT          Minio server endpoint (default: minio:9000)
    MINIO_ACCESS_KEY        Minio access key (default: minio)
    MINIO_SECRET_KEY        Minio secret key (default: minio123)
    MINIO_BUCKET            S3 bucket name (default: community-solutions)
    MINIO_PREFIX            Object prefix/path (default: course-stats/)

Examples:
    # Download missing files with default settings
    python download_pdfs.py

    # Dry run to see what would be downloaded
    python download_pdfs.py --dry-run

    # Use custom Minio endpoint
    python download_pdfs.py --endpoint localhost:9000

    # With custom credentials
    MINIO_ACCESS_KEY=mykey MINIO_SECRET_KEY=mysecret python download_pdfs.py
""")
        return

    download_pdfs(dry_run=dry_run)

if __name__ == "__main__":
    main()
