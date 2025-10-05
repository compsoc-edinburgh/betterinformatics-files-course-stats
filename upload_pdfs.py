import boto3
import os
from pathlib import Path
from tqdm import tqdm
import sys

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

def upload_pdfs(dry_run=False, force=False):
    """
    Upload PDF and CSV files to Minio.

    Args:
        dry_run: If True, only show what would be uploaded without actually uploading
        force: If True, upload all files even if they already exist in Minio
    """
    print("=" * 80)
    print("📤 MINIO PDF UPLOADER")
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

    # Find all PDF and CSV files in current directory
    pdf_files = sorted(Path('.').glob('*.pdf'))
    csv_files = sorted(Path('.').glob('*-*.csv'))  # Match pattern like "23-24 and 24-25.csv"

    all_files = pdf_files + csv_files

    if len(all_files) == 0:
        print("❌ No PDF or CSV files found in current directory")
        print()
        print("💡 Make sure you're running this from the course-stats directory")
        print("   that contains the PDF files (e.g., 17-18-stats.pdf)")
        return

    print(f"📊 Found {len(all_files)} files to upload:")
    for f in all_files:
        print(f"   {f.name}")
    print()

    if dry_run:
        print("🔍 DRY RUN MODE - Would upload:")
        for f in all_files:
            print(f"   {f.name} -> {prefix}{f.name}")
        print()
        print("Run without --dry-run to actually upload files")
        return

    # Create S3 client for Minio
    try:
        s3_client = boto3.client(
            's3',
            endpoint_url=f'http://{endpoint}',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )

        # Test connection
        s3_client.list_buckets()
        print("✅ Connected to Minio successfully")
        print()

        # Check if bucket exists, create if it doesn't
        try:
            s3_client.head_bucket(Bucket=bucket)
            print(f"✅ Bucket '{bucket}' exists")
        except:
            print(f"📦 Creating bucket '{bucket}'...")
            s3_client.create_bucket(Bucket=bucket)
            print(f"✅ Bucket '{bucket}' created")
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

    # Check which files already exist in Minio (unless force mode)
    files_to_upload = []
    files_skipped = []

    if not force:
        print("🔍 Checking which files already exist in Minio...")
        for file_path in all_files:
            s3_key = f"{prefix}{file_path.name}"
            try:
                s3_client.head_object(Bucket=bucket, Key=s3_key)
                files_skipped.append(file_path)
            except:
                files_to_upload.append(file_path)
        print()

        if len(files_skipped) > 0:
            print(f"⏭️  Skipping {len(files_skipped)} files (already exist in Minio):")
            for f in files_skipped:
                print(f"   {f.name}")
            print()
            print("💡 Use --force to upload all files regardless")
            print()
    else:
        files_to_upload = all_files
        print("🔄 Force mode: uploading all files")
        print()

    if len(files_to_upload) == 0:
        print("✨ All files already exist in Minio. Nothing to upload!")
        print("   Use --force to re-upload all files")
        return

    # Upload files
    print(f"📤 Uploading {len(files_to_upload)} files...")
    print()

    uploaded = 0
    failed = 0

    for file_path in tqdm(files_to_upload, desc="Uploading", unit="file"):
        try:
            s3_key = f"{prefix}{file_path.name}"
            s3_client.upload_file(str(file_path), bucket, s3_key)
            uploaded += 1
        except Exception as e:
            print(f"\n   ⚠️  Failed to upload {file_path.name}: {e}")
            failed += 1

    print()
    print("=" * 80)
    print(f"✅ Upload complete!")
    print(f"   Uploaded: {uploaded} files")
    if len(files_skipped) > 0:
        print(f"   Skipped: {len(files_skipped)} files (already existed)")
    if failed > 0:
        print(f"   Failed: {failed} files")
    print("=" * 80)

def main():
    """Main function"""
    dry_run = '--dry-run' in sys.argv or '-n' in sys.argv
    force = '--force' in sys.argv or '-f' in sys.argv

    if '--help' in sys.argv or '-h' in sys.argv:
        print("""
PDF Uploader for Course Statistics
===================================

Uploads historical grade statistics PDF files to Minio storage.

Usage:
    python upload_pdfs.py [options]

Options:
    --dry-run, -n           Show what would be uploaded without uploading
    --force, -f             Upload all files even if they exist in Minio
    --endpoint <host:port>  Override Minio endpoint (default: from MINIO_ENDPOINT env)
    --help, -h              Show this help message

Environment Variables:
    MINIO_ENDPOINT          Minio server endpoint (default: minio:9000)
    MINIO_ACCESS_KEY        Minio access key (default: minio)
    MINIO_SECRET_KEY        Minio secret key (default: minio123)
    MINIO_BUCKET            S3 bucket name (default: community-solutions)
    MINIO_PREFIX            Object prefix/path (default: course-stats/)

Examples:
    # Upload new files (skip existing ones)
    python upload_pdfs.py

    # Dry run to see what would be uploaded
    python upload_pdfs.py --dry-run

    # Force re-upload all files
    python upload_pdfs.py --force

    # Use custom Minio endpoint
    python upload_pdfs.py --endpoint localhost:9000

    # With custom credentials
    MINIO_ACCESS_KEY=mykey MINIO_SECRET_KEY=mysecret python upload_pdfs.py
""")
        return

    upload_pdfs(dry_run=dry_run, force=force)

if __name__ == "__main__":
    main()
