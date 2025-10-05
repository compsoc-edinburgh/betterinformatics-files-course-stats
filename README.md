# Course Statistics Extractor

Extract and analyze University of Edinburgh School of Informatics course statistics, including grade data and course organiser information from DRPS.

This tool processes historical grade statistics from PDFs and CSV files, scrapes course organiser information from the DRPS website, and provides an interactive lookup CLI for course analysis.

**Note:** This repository will soon be extracted as a standalone project. Currently it lives within the `betterinformatics-files-course-stats` directory.

## Table of Contents

- [Features](#features)
- [How do I contribute?](#how-do-i-contribute)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Environment Configuration](#environment-configuration)
- [Usage](#usage)
  - [Extract Course Statistics](#1-extract-course-statistics)
  - [Scrape Course Organisers](#2-scrape-course-organisers)
  - [Merge Data](#3-merge-data-optional)
  - [Look Up Course Statistics](#4-look-up-course-statistics)
  - [Load Data to Database](#5-load-data-to-database)
- [Data Files](#data-files)
- [Repository Structure](#repository-structure)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Features

- **📄 PDF/CSV Extraction**: Extract course statistics (mean marks, standard deviations) from historical PDFs and CSV files
- **🌐 DRPS Scraping**: Scrape course organiser information from the [DRPS (Degree Regulations and Programmes of Study)](http://www.drps.ed.ac.uk/) website
- **🔍 Course Lookup**: Interactive CLI tool to search and analyze course statistics
- **⚡ Parallel Processing**: Fast scraping with 6 parallel workers (~6 minutes for all courses)
- **📈 Data Merging**: Automatically combine statistics with course organiser data

## How do I contribute?

**There is no barrier to contribution!**
- If you would like to contribute code or improve the data extraction, keep reading this guide
- If you want to report issues with extracted data or suggest improvements, please open a GitHub issue
- For questions about this project, reach out via the [CompSoc Discord](https://comp-soc.com/discord) or [CompSoc IRC](https://comp-soc.com/irc)

## Getting Started

<details>
<summary>Prerequisites</summary>

### Prerequisites

- **Python 3.12 or higher**
- **[uv](https://github.com/astral-sh/uv) package manager** (recommended) or pip

You can check your Python version with:
```bash
python3 --version
```

To install uv:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

</details>

### Installation

Using uv (recommended):

```bash
# Install dependencies
uv sync

# Or install in editable mode
uv pip install -e .
```

Using pip:

```bash
pip install -e .
```

### Environment Configuration

For production database access and Minio storage, you need to configure environment variables:

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your credentials
# See .env.example for all available variables
```

**Required for production database upload:**
- `SIP_POSTGRES_DB_SERVER` - PostgreSQL server host
- `SIP_POSTGRES_DB_PORT` - PostgreSQL port
- `SIP_POSTGRES_DB_NAME` - Database name
- `SIP_POSTGRES_DB_USER` - Database user
- `SIP_POSTGRES_DB_PW` - Database password

**Required for production Minio/S3 storage:**
- `SIP_S3_FILES_HOST` - Minio server host
- `SIP_S3_FILES_PORT` - Minio server port
- `SIP_S3_FILES_ACCESS_KEY` - S3 access key
- `SIP_S3_FILES_SECRET_KEY` - S3 secret key
- `SIP_S3_FILES_BUCKET` - S3 bucket name
- `SIP_S3_FILES_USE_SSL` - Use SSL (true/false)

**⚠️ Security Warning:**
- Never commit `.env` files to git (already in `.gitignore`)
- `.env` contains production credentials - keep it secure
- Use `.env.example` as a template only

## Usage

### 0. Download PDF Files (First Time Setup)

**PDF files are NOT stored in git** to keep the repository size small. Instead, they're stored in Minio (S3-compatible storage).

Download the required PDF files:

```bash
# Download PDFs from Minio
uv run python download_pdfs.py
```

By default, this connects to the local development Minio instance. For production or custom setups:

```bash
# Custom Minio endpoint
MINIO_ENDPOINT=localhost:9000 uv run python download_pdfs.py

# Check what would be downloaded without downloading
uv run python download_pdfs.py --dry-run

# Full help
uv run python download_pdfs.py --help
```

**Environment Variables:**
- `MINIO_ENDPOINT` - Minio server (default: `minio:9000`)
- `MINIO_ACCESS_KEY` - Access key (default: `minio`)
- `MINIO_SECRET_KEY` - Secret key (default: `minio123`)
- `MINIO_BUCKET` - S3 bucket (default: `community-solutions`)
- `MINIO_PREFIX` - Object path prefix (default: `course-stats/`)

**Uploading New PDFs:**

If you have new PDF files to add:

```bash
# Upload new/changed PDFs to Minio
uv run python upload_pdfs.py

# Force re-upload all PDFs
uv run python upload_pdfs.py --force

# Dry run to see what would be uploaded
uv run python upload_pdfs.py --dry-run
```

### 1. Extract Course Statistics

Extract grade statistics from PDF files and CSV:

```bash
uv run python unified_extract.py
```

This will:
- Process all PDF files (17-18 through 22-23 academic years)
- Process the dual-year CSV file (23-24 and 24-25)
- Generate `unified_course_data.csv` with all course statistics

**Output**: `unified_course_data.csv`

### 2. Scrape Course Organisers

Scrape course organiser information from DRPS:

```bash
uv run python scrape_course_organisers.py
```

This will:
- Read all course codes from `unique_euclid_codes.txt` (~221 courses)
- Scrape DRPS for each course across 8 academic years (17-18 through 24-25)
- Use 6 parallel workers (1 request/second per worker)
- Generate `course_organisers.csv` with organiser data

**Output**: `course_organisers.csv`

**Performance**: ~6 minutes for ~1,768 requests

### 3. Merge Course Data with Organisers

Merge the course statistics with the scraped course organiser data:

```bash
uv run python merge_data.py
```

This will:
- Merge `unified_course_data.csv` with `course_organisers.csv`
- Show detailed statistics on match rate
- List courses/years missing organiser data by year
- Output merged data back to `unified_course_data.csv`

**What it reports:**
- Total records and match percentage
- Missing organisers broken down by academic year
- Specific courses and years missing organiser data
- Sample of merged data

**Example output:**
```
📈 Merge Statistics:
   Total course records: 1234
   ✅ With course organiser: 1150 (93.2%)
   ❌ Without course organiser: 84 (6.8%)

📅 Missing Course Organisers by Academic Year:
   2017-18:  12 missing / 156 total ( 7.7%)
   2024-25:  45 missing / 189 total (23.8%)
```

**Note:** The merge is automatically performed when you run `unified_extract.py` if `course_organisers.csv` exists, but this script provides more detailed diagnostics.

### 4. Look Up Course Statistics

Search for a specific course:

```bash
# By course code
uv run python course_lookup.py INFR10052

# By partial code
uv run python course_lookup.py INF1A

# By course name
uv run python course_lookup.py "machine learning"
```

This displays:
- Yearly performance breakdown
- Mean marks and standard deviations
- Overall statistics and trends
- Grade classifications

### 5. Load Data to Database

To load the unified course data into the main BetterInformatics database:

```bash
# Using the shell script (traditional method)
./load_course_stats.sh

# Or using the Python admin script (validates data first)
uv run python admin/upload_to_database.py
```

**Admin Scripts:**

For production database operations, use the admin scripts in the `admin/` directory:

```bash
# Dry run to validate data without uploading
uv run python admin/upload_to_database.py --dry-run

# Upload to production database (requires .env configuration)
uv run python admin/upload_to_database.py
```

⚠️ **Warning:** Admin scripts have access to production credentials. Always test with `--dry-run` first.

See `admin/README.md` for more details on admin scripts and security considerations.

## 📁 Data Files

### Input Files

| File | Description |
|------|-------------|
| `*-*-stats.pdf` | Historical grade statistics PDFs (2010-11 through 2022-23) |
| `23-24 and 24-25.csv` | Dual-year CSV with recent statistics |
| `unique_euclid_codes.txt` | List of all Informatics course codes to scrape |

### Output Files

| File | Description | Columns |
|------|-------------|---------|
| `unified_course_data.csv` | Main dataset with all statistics | Course Name, Course Code, Mean Course Mark, Standard Deviation, Academic Year, Course Organiser* |
| `course_organisers.csv` | Course organiser data from DRPS | Course Code, Academic Year, Course Organiser |

*Course Organiser column is added when data is merged

## 🗂️ Repository Structure

```
course-stats/
├── README.md                          # This file
├── pyproject.toml                     # Python project configuration
├── uv.lock                            # Dependency lock file
├── .gitignore                         # Git ignore rules (excludes PDFs/CSVs/credentials)
├── .env.example                       # Example environment variables
├── .env                               # Production credentials (gitignored)
│
├── unified_extract.py                 # Main extraction script
├── scrape_course_organisers.py        # DRPS scraper with parallel processing
├── merge_data.py                      # Merge stats with organisers + diagnostics
├── course_lookup.py                   # Interactive course lookup CLI
│
├── download_pdfs.py                   # Download PDFs from Minio
├── upload_pdfs.py                     # Upload PDFs to Minio
├── load_course_stats.sh               # Database loading script
│
├── admin/                             # Administrative scripts (production access)
│   ├── README.md                      # Admin documentation
│   └── upload_to_database.py          # Upload course data to production DB
│
├── unique_euclid_codes.txt            # List of course codes
├── unified_course_data.csv            # Output: unified statistics (gitignored)
├── course_organisers.csv              # Output: organiser data (gitignored)
│
├── 10-11-stats.pdf to 22-23-stats.pdf # Input: historical PDFs (gitignored)
├── 23-24 and 24-25.csv                # Input: recent CSV data (gitignored)
│
├── ROLLBACK_GUIDE.md                  # Database rollback instructions
└── course_stats_backup_*.sql          # Database backups
```

## 🔧 Development

### Adding New Data Sources

1. **New PDF Format**: Add processing logic to `unified_extract.py`
   - Create a new processing function following the pattern of `process_pdf_simple_table()` or `process_pdf_complex_tables()`
   - Add file to `files_to_process` list in `main()`

2. **New CSV Format**: Update `process_dual_year_csv()` or create a new function

3. **New Academic Year**:
   - Add PDF/CSV file to the directory
   - Update `ACADEMIC_YEARS` in `scrape_course_organisers.py`
   - Update `files_to_process` in `unified_extract.py`

### Data Validation

The extraction scripts include validation to:
- Remove header rows that were incorrectly extracted
- Validate course codes (INFR/INFD pattern)
- Validate numeric values for marks
- Handle duplicate course entries (averages UG/PG versions)
- Handle missing data gracefully

### Error Handling

The DRPS scraper handles:
- 404 errors (course doesn't exist in that year)
- Network timeouts
- Malformed HTML
- Rate limiting (1 request/second per worker)

## 📊 Data Coverage

- **Courses**: ~221 Informatics courses
- **Academic Years**: 2017-18 through 2024-25 (8 years)
- **Expected Records**: ~1,768 (course × year combinations)
- **Actual Records**: Varies by year (not all courses run every year)

## 🤝 Contributing

1. Fork the main BetterInformatics repository
2. Create a feature branch for your changes
3. Make your changes and test with a small subset of data
4. Submit a pull request to the `master` branch

## Troubleshooting

If something doesn't work, here are some common issues and solutions. It is usually always good to make sure you're on the latest commit with `git pull`.

- **Import Errors / Module Not Found:** This usually means dependencies aren't installed correctly.
  Make sure you've run `uv sync` or `pip install -e .` from the course-stats directory.
  You can also try re-running the installation commands.

- **Scraping Fails / Network Errors:** Check your internet connection and verify DRPS is accessible at http://www.drps.ed.ac.uk/.
  If you're getting rate-limited, you can reduce the number of workers by editing `num_workers = 6` to a lower value in `scrape_course_organisers.py`.
  The scraper includes 1-second delays per request, which should prevent most rate-limiting issues.

- **Missing Course Data:** This is expected behavior for some courses.
  Not all courses run in all academic years, so you'll see fewer records than the theoretical maximum.
  Check the scraper output to see statistics on how many courses were found vs. expected.

- **PDF Extraction Issues:** Some PDFs may have formatting issues that prevent proper extraction.
  Check the extraction logs for warnings or errors.
  If a specific PDF fails, you may need to update the extraction logic in `unified_extract.py` to handle its format.

- **Database Loading Issues:** If `load_course_stats.sh` fails or you need to rollback, check the `ROLLBACK_GUIDE.md`:
  ```bash
  cat ROLLBACK_GUIDE.md
  ```
  There are also backup SQL files created during the loading process that can be used for recovery.

---

## License

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>
