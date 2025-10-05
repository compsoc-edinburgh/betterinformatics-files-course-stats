import pandas as pd
import sys
from pathlib import Path

def merge_course_data(unified_csv="unified_course_data.csv", organisers_csv="course_organisers.csv", output_csv="unified_course_data.csv"):
    """
    Merge unified course data with course organiser data and report on missing matches.

    Args:
        unified_csv: Path to unified course data CSV
        organisers_csv: Path to course organisers CSV
        output_csv: Path for output merged CSV (default: overwrites unified_course_data.csv)
    """
    print("=" * 80)
    print("🔗 COURSE DATA MERGER")
    print("=" * 80)
    print()

    # Check if files exist
    if not Path(unified_csv).exists():
        print(f"❌ Error: {unified_csv} not found!")
        print("   Run 'python unified_extract.py' first to generate the unified course data")
        return None

    if not Path(organisers_csv).exists():
        print(f"❌ Error: {organisers_csv} not found!")
        print("   Run 'python scrape_course_organisers.py' first to scrape course organisers")
        return None

    # Load datasets
    print(f"📖 Loading datasets...")
    unified_df = pd.read_csv(unified_csv)
    organisers_df = pd.read_csv(organisers_csv)
    print(f"   ✅ Loaded {len(unified_df)} course records from {unified_csv}")
    print(f"   ✅ Loaded {len(organisers_df)} organiser records from {organisers_csv}")
    print()

    # Show data structure
    print("📊 Data Overview:")
    print(f"   Unified data columns: {list(unified_df.columns)}")
    print(f"   Organiser data columns: {list(organisers_df.columns)}")
    print()

    # Perform merge
    print("🔄 Merging datasets on [Course Code, Academic Year]...")
    merged_df = unified_df.merge(
        organisers_df[['Course Code', 'Academic Year', 'Course Organiser']],
        on=['Course Code', 'Academic Year'],
        how='left',
        suffixes=('', '_from_scrape')
    )
    print(f"   ✅ Merge complete!")
    print()

    # Analyze results
    total_records = len(merged_df)
    records_with_organiser = merged_df['Course Organiser'].notna().sum()
    records_without_organiser = merged_df['Course Organiser'].isna().sum()
    match_rate = (records_with_organiser / total_records * 100) if total_records > 0 else 0

    print("📈 Merge Statistics:")
    print(f"   Total course records: {total_records}")
    print(f"   ✅ With course organiser: {records_with_organiser} ({match_rate:.1f}%)")
    print(f"   ❌ Without course organiser: {records_without_organiser} ({100-match_rate:.1f}%)")
    print()

    # Show missing data by academic year
    if records_without_organiser > 0:
        print("📅 Missing Course Organisers by Academic Year:")
        print("-" * 60)
        missing_df = merged_df[merged_df['Course Organiser'].isna()]
        missing_by_year = missing_df.groupby('Academic Year').size().sort_index()

        for year, count in missing_by_year.items():
            total_in_year = len(merged_df[merged_df['Academic Year'] == year])
            percentage = (count / total_in_year * 100) if total_in_year > 0 else 0
            print(f"   {year}: {count:3d} missing / {total_in_year:3d} total ({percentage:5.1f}%)")
        print()

        # Show specific missing courses
        print("📋 Courses Missing Organiser Data:")
        print("-" * 60)

        # Group by course code
        missing_by_course = missing_df.groupby('Course Code').agg({
            'Academic Year': lambda x: sorted(x.unique()),
            'Course Name': 'first'
        }).reset_index()

        for _, row in missing_by_course.iterrows():
            years_str = ', '.join(row['Academic Year'])
            print(f"   {row['Course Code']}: {row['Course Name']}")
            print(f"      Missing years: {years_str}")
        print()

        # Show some specific examples
        print("💡 Sample Missing Records (first 10):")
        print("-" * 60)
        sample_cols = ['Course Code', 'Course Name', 'Academic Year', 'Mean Course Mark']
        print(missing_df[sample_cols].head(10).to_string(index=False))
        print()

    # Identify course codes with ANY missing organiser data
    missing_course_codes = set(merged_df[merged_df['Course Organiser'].isna()]['Course Code'].unique())

    if missing_course_codes:
        print(f"🗑️  Excluding {len(missing_course_codes)} course codes with missing organiser data in any year")
        print()

        # Filter out ALL records for these course codes
        records_before_filter = len(merged_df)
        merged_df = merged_df[~merged_df['Course Code'].isin(missing_course_codes)]
        records_after_filter = len(merged_df)
        excluded_count = records_before_filter - records_after_filter

        print(f"   Excluded {excluded_count} total records (all years for {len(missing_course_codes)} courses)")
        print()

    # Reorder columns to put Course Organiser after Course Name
    cols = list(merged_df.columns)
    if 'Course Organiser' in cols:
        cols.remove('Course Organiser')
        # Insert after Course Name
        if 'Course Name' in cols:
            name_idx = cols.index('Course Name')
            cols.insert(name_idx + 1, 'Course Organiser')
            merged_df = merged_df[cols]

    # Save merged data
    merged_df.to_csv(output_csv, index=False)
    print(f"💾 Saved merged data to: {output_csv}")
    print(f"   Total records saved: {len(merged_df)}")
    print()

    # Show sample of merged data
    print("📋 Sample Merged Data (first 10 records):")
    print("-" * 80)
    display_cols = ['Course Code', 'Course Name', 'Course Organiser', 'Academic Year', 'Mean Course Mark']
    available_cols = [col for col in display_cols if col in merged_df.columns]
    print(merged_df[available_cols].head(10).to_string(index=False))
    print()

    # Summary
    print("=" * 80)
    print("✅ MERGE COMPLETE")
    print(f"   Output file: {output_csv}")
    print(f"   Match rate: {match_rate:.1f}%")
    if records_without_organiser > 0:
        print(f"   ⚠️  {records_without_organiser} records missing course organiser")
        print()
        print("💡 Next steps:")
        print("   - Check if DRPS pages exist for missing courses/years")
        print("   - Some courses may not have been offered in certain years")
        print("   - Consider re-running scraper for specific years if needed")
    print("=" * 80)

    return merged_df

def main():
    """Main function"""
    if '--help' in sys.argv or '-h' in sys.argv:
        print("""
Course Data Merger
==================

Merges unified course statistics with course organiser data scraped from DRPS.
Reports on courses that don't have matching course organiser information.

Usage:
    python merge_data.py [options]

Options:
    --unified <file>      Input unified course data CSV (default: unified_course_data.csv)
    --organisers <file>   Input course organisers CSV (default: course_organisers.csv)
    --output <file>       Output merged CSV (default: unified_course_data.csv)
    --help, -h            Show this help message

Examples:
    # Basic usage (merge with defaults)
    python merge_data.py

    # Custom input/output files
    python merge_data.py --unified my_data.csv --output merged_output.csv
""")
        return

    # Parse arguments
    unified_csv = "unified_course_data.csv"
    organisers_csv = "course_organisers.csv"
    output_csv = "unified_course_data.csv"

    if '--unified' in sys.argv:
        idx = sys.argv.index('--unified')
        unified_csv = sys.argv[idx + 1]

    if '--organisers' in sys.argv:
        idx = sys.argv.index('--organisers')
        organisers_csv = sys.argv[idx + 1]

    if '--output' in sys.argv:
        idx = sys.argv.index('--output')
        output_csv = sys.argv[idx + 1]

    result = merge_course_data(unified_csv, organisers_csv, output_csv)

    if result is not None:
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
