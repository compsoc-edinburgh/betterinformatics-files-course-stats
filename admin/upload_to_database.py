#!/usr/bin/env python3
"""
Upload Course Statistics to PostgreSQL Database

This script uploads the unified course data CSV to the production PostgreSQL database.
Requires .env file with database credentials.

Usage:
    python admin/upload_to_database.py [--dry-run]
"""

import os
import sys
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        import psycopg2

        conn = psycopg2.connect(
            host=os.getenv('SIP_POSTGRES_DB_SERVER'),
            port=os.getenv('SIP_POSTGRES_DB_PORT'),
            database=os.getenv('SIP_POSTGRES_DB_NAME'),
            user=os.getenv('SIP_POSTGRES_DB_USER'),
            password=os.getenv('SIP_POSTGRES_DB_PW')
        )
        return conn
    except ImportError:
        print("❌ Error: psycopg2 not installed")
        print("   Install it with: uv pip install psycopg2-binary")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        sys.exit(1)

def upload_course_stats(csv_file="unified_course_data.csv", dry_run=False):
    """
    Upload course statistics to database.

    Args:
        csv_file: Path to unified course data CSV
        dry_run: If True, only validate data without uploading
    """
    print("=" * 80)
    print("📤 COURSE STATISTICS DATABASE UPLOADER")
    print("=" * 80)
    print()

    # Check if CSV exists
    if not Path(csv_file).exists():
        print(f"❌ Error: {csv_file} not found!")
        print("   Run 'python merge_data.py' first to create merged data")
        return False

    # Load CSV
    print(f"📖 Loading {csv_file}...")
    df = pd.read_csv(csv_file)
    print(f"   ✅ Loaded {len(df)} records")
    print()

    # Show data summary
    print("📊 Data Summary:")
    print(f"   Columns: {list(df.columns)}")
    print(f"   Academic Years: {sorted(df['Academic Year'].unique())}")
    print(f"   Unique Courses: {df['Course Code'].nunique()}")
    print()

    # Check for required columns
    required_cols = ['Course Code', 'Course Name', 'Academic Year', 'Mean Course Mark', 'Course Organiser']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        print(f"❌ Error: Missing required columns: {missing_cols}")
        return False

    # Validate data
    print("🔍 Validating data...")

    # Check for courses without organisers
    missing_organisers = df['Course Organiser'].isna().sum()
    if missing_organisers > 0:
        print(f"   ⚠️  {missing_organisers} records missing course organiser")
        print("   These records will be skipped")
        df = df[df['Course Organiser'].notna()]

    print(f"   ✅ {len(df)} valid records ready to upload")
    print()

    if dry_run:
        print("🔍 DRY RUN MODE - No data will be uploaded")
        print()
        print("📋 Sample data (first 5 records):")
        sample_cols = ['Course Code', 'Course Name', 'Course Organiser', 'Academic Year', 'Mean Course Mark']
        print(df[sample_cols].head(5).to_string(index=False))
        print()
        print("Run without --dry-run to actually upload to database")
        return True

    # TODO: Implement actual database upload
    print("⚠️  DATABASE UPLOAD NOT YET IMPLEMENTED")
    print()
    print("This script will:")
    print("1. Connect to PostgreSQL database")
    print("2. Insert/update records in categories_coursestats table")
    print("3. Handle conflicts (upsert on Course Code + Academic Year)")
    print("4. Report on success/failures")
    print()
    print("💡 For now, use the existing load_course_stats.sh script")

    return True

def main():
    """Main function"""
    if '--help' in sys.argv or '-h' in sys.argv:
        print(__doc__)
        print("""
Options:
    --dry-run, -n    Validate data without uploading
    --csv <file>     Specify CSV file (default: unified_course_data.csv)
    --help, -h       Show this help message

Environment Variables (from .env):
    SIP_POSTGRES_DB_SERVER    PostgreSQL server host
    SIP_POSTGRES_DB_PORT      PostgreSQL port
    SIP_POSTGRES_DB_NAME      Database name
    SIP_POSTGRES_DB_USER      Database user
    SIP_POSTGRES_DB_PW        Database password

Examples:
    # Dry run to validate data
    python admin/upload_to_database.py --dry-run

    # Upload to database
    python admin/upload_to_database.py

    # Use custom CSV file
    python admin/upload_to_database.py --csv my_data.csv
""")
        return

    # Check for .env file
    if not Path('.env').exists():
        print("❌ Error: .env file not found!")
        print("   Copy .env.example to .env and fill in your credentials")
        sys.exit(1)

    # Parse arguments
    dry_run = '--dry-run' in sys.argv or '-n' in sys.argv

    csv_file = "unified_course_data.csv"
    if '--csv' in sys.argv:
        idx = sys.argv.index('--csv')
        csv_file = sys.argv[idx + 1]

    success = upload_course_stats(csv_file, dry_run)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
