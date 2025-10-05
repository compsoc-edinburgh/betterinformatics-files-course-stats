# Admin Scripts

This directory contains administrative scripts for managing course statistics data. These scripts are intended for maintainers and administrators only.

## Scripts

### `upload_to_database.py` (Coming Soon)
Upload the unified course data CSV to the production PostgreSQL database.

**Usage:**
```bash
uv run python admin/upload_to_database.py
```

**Requirements:**
- `.env` file with PostgreSQL credentials configured
- `unified_course_data.csv` with merged course organiser data

## Configuration

All admin scripts use environment variables from the `.env` file in the parent directory.

**Required Variables:**
```bash
# PostgreSQL
SIP_POSTGRES_DB_SERVER=192.168.0.130
SIP_POSTGRES_DB_PORT=5432
SIP_POSTGRES_DB_NAME=prod
SIP_POSTGRES_DB_USER=prod
SIP_POSTGRES_DB_PW=your-password

# Minio/S3 (for PDF management)
SIP_S3_FILES_HOST=minio.on.tardis.ac
SIP_S3_FILES_PORT=80
SIP_S3_FILES_ACCESS_KEY=your-key
SIP_S3_FILES_SECRET_KEY=your-secret
SIP_S3_FILES_BUCKET=compsoc-betterinformatics-files
SIP_S3_FILES_USE_SSL=true
```

## Security Note

⚠️ **These scripts have access to production credentials. Use with caution!**

- Never commit `.env` files to git
- Always test on local/staging environments first
- Verify data before uploading to production
- Create database backups before running admin scripts
