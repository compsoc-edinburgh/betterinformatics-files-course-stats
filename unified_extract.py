import camelot
import pandas as pd
import os
import re


def extract_year_from_filename(filename):
    """Extract academic year from filename"""
    base_name = os.path.splitext(os.path.basename(filename))[0]
    year_match = re.search(r"(\d{2})-(\d{2})", base_name)
    if year_match:
        return f"20{year_match.group(1)}-{year_match.group(2)}"
    return "Unknown"


def extract_simple_table_courses(df, is_17_18_format=False):
    """Extract courses from simple table format (17-18, 18-19)"""
    courses = []

    # Detect format by checking first few rows
    if not is_17_18_format:
        for i in range(min(5, len(df))):
            if len(df.iloc[i]) >= 4:
                first_col = str(df.iloc[i, 0]).strip()
                if re.match(r"^INF[RD]\d{5}$", first_col):
                    is_17_18_format = True
                    break

    # Find header row
    header_row_idx = None
    for i in range(min(10, len(df))):
        row_text = " ".join(df.iloc[i].astype(str))
        if "Course Code" in row_text and "Mean Course Mark" in row_text:
            header_row_idx = i
            break

    # Process data
    data_df = (
        df.iloc[header_row_idx + 1 :].reset_index(drop=True)
        if header_row_idx is not None
        else df
    )

    if len(data_df.columns) >= 4:
        for _, row in data_df.iterrows():
            if is_17_18_format:
                # 17-18: Course Code | Course Title | Mean | StdDev
                course_code = str(row.iloc[0]).strip()
                course_name = str(row.iloc[1]).strip()
                mean_mark = str(row.iloc[2]).strip()
                std_dev = str(row.iloc[3]).strip()
            else:
                # 18-19: Course Name | Course Code | Mean | Standard Deviation
                course_name = str(row.iloc[0]).strip()
                course_code = str(row.iloc[1]).strip()
                mean_mark = str(row.iloc[2]).strip()
                std_dev = str(row.iloc[3]).strip()

            # Validate and add
            if (
                course_name not in ["nan", "", "Course URL", "Course Title"]
                and course_code not in ["nan", "", "Course Code"]
                and mean_mark not in ["nan", "", "Mean Course Mark"]
                and len(course_name) > 3
                and re.match(r"^INF[RD]\d{5}$", course_code)
                and re.match(r"^\d+\.?\d*$", mean_mark)
            ):
                courses.append(
                    {
                        "Course Name": course_name,
                        "Course Code": course_code,
                        "Mean Course Mark": mean_mark,
                        "Standard Deviation": std_dev,
                    }
                )

    return courses


def smart_column_detection(df):
    """Detect column roles for complex table formats"""
    column_roles = {}

    for col_idx, col in enumerate(df.columns):
        col_data = df[col].astype(str).str.strip()
        non_empty = col_data[col_data.notna() & (col_data != "") & (col_data != "nan")]
        if len(non_empty) == 0:
            continue

        sample_values = non_empty.head(10).tolist()

        # Course code: INFR pattern
        if any(re.match(r"^INF[RD]\d{5}$", val) for val in sample_values):
            column_roles["course_code"] = col_idx

        # Level + delivery patterns
        elif any(
            re.match(r"^\d{1,2}\s+(S[12]|YR|FLEX)$", val) for val in sample_values
        ):
            column_roles["level_delivery"] = col_idx

        # Numeric columns for mean and std dev
        elif any(
            re.match(r"^\d+\.?\d*$", val) for val in sample_values if val != "nan"
        ):
            if "mean" not in column_roles:
                column_roles["mean"] = col_idx
            elif "std_dev" not in column_roles:
                column_roles["std_dev"] = col_idx

        # Course names
        elif any(
            len(val) > 10 and not any(char.isdigit() for char in val[:5])
            for val in sample_values
        ):
            if "course_name" not in column_roles:
                column_roles["course_name"] = col_idx

    return column_roles


def extract_standardized_data(df):
    """Extract standardized course data for complex formats"""
    column_roles = smart_column_detection(df)
    standardized_rows = []

    for _, row in df.iterrows():
        course_name = ""
        course_code = ""
        mean_mark = ""
        std_dev = ""

        if "course_name" in column_roles:
            course_name = str(row.iloc[column_roles["course_name"]]).strip()
        if "course_code" in column_roles:
            course_code = str(row.iloc[column_roles["course_code"]]).strip()
        if "mean" in column_roles:
            mean_val = str(row.iloc[column_roles["mean"]]).strip()
            if mean_val != "nan" and mean_val != "":
                mean_mark = mean_val
        if "std_dev" in column_roles:
            std_val = str(row.iloc[column_roles["std_dev"]]).strip()
            if std_val != "nan" and std_val != "" and std_val != "N/A":
                std_dev = std_val

        if course_name and course_code and mean_mark:
            standardized_rows.append(
                {
                    "Course Name": course_name,
                    "Course Code": course_code,
                    "Mean Course Mark": mean_mark,
                    "Standard Deviation": std_dev,
                }
            )

    return standardized_rows if standardized_rows else None


def process_pdf_simple_table(pdf_path):
    """Process PDFs with simple single-table format (17-18, 18-19)"""
    year = extract_year_from_filename(pdf_path)
    tables = camelot.read_pdf(pdf_path, pages="all", flavor="lattice")
    all_courses = []

    for i, table in enumerate(tables):
        df = table.df
        if len(df) < 5:
            continue

        courses = extract_simple_table_courses(df)
        if courses:
            for course in courses:
                course["Academic Year"] = year
            all_courses.extend(courses)

    return all_courses


def process_pdf_complex_tables(pdf_path):
    """Process PDFs with multiple level tables (19-22)"""
    year = extract_year_from_filename(pdf_path)
    tables = camelot.read_pdf(pdf_path, pages="all", flavor="lattice")
    all_courses = []

    for i, table in enumerate(tables):
        df = table.df
        if len(df) < 3:
            continue

        # Try to clean and extract standardized data
        courses = extract_standardized_data(df)
        if courses:
            for course in courses:
                course["Academic Year"] = year
            all_courses.extend(courses)

    return all_courses


def process_dual_year_csv(csv_path):
    """Process the dual-year CSV format (23-24 and 24-25)"""
    df = pd.read_csv(csv_path)
    standardized_courses = []

    for _, row in df.iterrows():
        course_name = str(row.iloc[0]).strip()
        course_code = str(row.iloc[1]).strip()

        if (
            course_name in ["nan", "", "Course Name"]
            or course_code in ["nan", "", "Code"]
            or len(course_name) < 3
            or not re.match(r"^INF[RD]\d{5}$", course_code)
        ):
            continue

        # Extract 2023-24 data
        mean_2023_24 = str(row.iloc[4]).strip()
        std_2023_24 = str(row.iloc[5]).strip()

        if mean_2023_24 not in [
            "nan",
            "",
            "Mean Course Mark",
            "Not available (Pass / Fail course)",
        ] and re.match(r"^\d+\.?\d*$", mean_2023_24):
            std_val_2023_24 = (
                std_2023_24
                if std_2023_24 not in ["nan", "", "-", "Standard Deviation"]
                else ""
            )
            standardized_courses.append(
                {
                    "Academic Year": "2023-24",
                    "Course Name": course_name,
                    "Course Code": course_code,
                    "Mean Course Mark": mean_2023_24,
                    "Standard Deviation": std_val_2023_24,
                }
            )

        # Extract 2024-25 data
        if len(row) > 7:
            mean_2024_25 = str(row.iloc[7]).strip()
            std_2024_25 = str(row.iloc[8]).strip() if len(row) > 8 else ""

            if mean_2024_25 not in [
                "nan",
                "",
                "Mean Course Mark",
                "Not available (Pass / Fail course)",
            ] and re.match(r"^\d+\.?\d*$", mean_2024_25):
                std_val_2024_25 = (
                    std_2024_25
                    if std_2024_25 not in ["nan", "", "-", "Standard Deviation"]
                    else ""
                )
                standardized_courses.append(
                    {
                        "Academic Year": "2024-25",
                        "Course Name": course_name,
                        "Course Code": course_code,
                        "Mean Course Mark": mean_2024_25,
                        "Standard Deviation": std_val_2024_25,
                    }
                )

    return standardized_courses


def main():
    """Main function to process all data sources and create unified dataset"""
    print("=== UNIFIED COURSE DATA EXTRACTION ===\n")

    all_courses = []

    # Process different data sources
    files_to_process = [
        ("17-18-stats.pdf", "simple"),
        ("18-19-stats.pdf", "simple"),
        ("19-20-stats.pdf", "complex"),
        ("20-21-stats.pdf", "complex"),
        ("21-22-stats.pdf", "complex"),
        ("22-23-stats.pdf", "complex"),
        ("23-24 and 24-25.csv", "dual_csv"),
    ]

    for filename, file_type in files_to_process:
        if not os.path.exists(filename):
            print(f"❌ {filename} not found, skipping...")
            continue

        print(f"📄 Processing {filename} ({file_type} format)...")

        try:
            if file_type == "simple":
                courses = process_pdf_simple_table(filename)
            elif file_type == "complex":
                courses = process_pdf_complex_tables(filename)
            elif file_type == "dual_csv":
                courses = process_dual_year_csv(filename)

            if courses:
                all_courses.extend(courses)
                print(f"   ✅ Extracted {len(courses)} courses")
            else:
                print(f"   ⚠️  No courses extracted")

        except Exception as e:
            print(f"   ❌ Error processing {filename}: {e}")

    # Create final unified dataset
    if all_courses:
        print(f"\n=== CREATING UNIFIED DATASET ===")
        unified_df = pd.DataFrame(all_courses)

        # Clean up data
        print(f"🧹 Cleaning data...")

        # Remove header rows that got extracted as data
        before_count = len(unified_df)
        unified_df = unified_df[
            ~unified_df["Course Code"].isin(["Course Code", "EUCLID Code"])
        ]
        removed_headers = before_count - len(unified_df)
        if removed_headers > 0:
            print(f"   ❌ Removed {removed_headers} header rows")

        # Handle duplicate course codes in same academic year
        duplicates = unified_df.groupby(["Course Code", "Academic Year"]).size()
        duplicates = duplicates[duplicates > 1]

        if len(duplicates) > 0:
            print(
                f"   🔄 Found {len(duplicates)} duplicate course code + year combinations:"
            )
            for (course_code, year), count in duplicates.items():
                print(f"      {course_code} in {year}: {count} entries")

                # Get the duplicate entries
                mask = (unified_df["Course Code"] == course_code) & (
                    unified_df["Academic Year"] == year
                )
                duplicate_entries = unified_df[mask].copy()

                # Calculate averages for numeric columns
                avg_mean = (
                    duplicate_entries["Mean Course Mark"]
                    .replace("", pd.NA)
                    .replace("N/A", pd.NA)
                    .replace("Not available", pd.NA)
                    .astype(float)
                    .mean()
                )
                avg_std = (
                    duplicate_entries["Standard Deviation"]
                    .replace("", pd.NA)
                    .replace("N/A", pd.NA)
                    .replace("Not available", pd.NA)
                    .astype(float)
                    .mean()
                )

                # Create merged entry with averaged values
                merged_entry = {
                    "Course Name": f"{duplicate_entries.iloc[0]['Course Name']} (Combined UG/PG)",
                    "Course Code": course_code,
                    "Mean Course Mark": round(avg_mean, 2)
                    if pd.notna(avg_mean)
                    else "N/A",
                    "Standard Deviation": round(avg_std, 2)
                    if pd.notna(avg_std)
                    else "N/A",
                    "Academic Year": year,
                }

                # Remove duplicate entries and add merged entry
                unified_df = unified_df[~mask]
                unified_df = pd.concat(
                    [unified_df, pd.DataFrame([merged_entry])], ignore_index=True
                )

                print(f"      ✅ Merged into single entry with averaged marks")

        # Sort by year and course name
        unified_df = unified_df.sort_values(
            ["Academic Year", "Course Name"]
        ).reset_index(drop=True)

        # Save to CSV
        output_file = "unified_course_data.csv"
        unified_df.to_csv(output_file, index=False)

        print(f"📊 Total courses after cleaning: {len(unified_df)}")
        print(f"📁 Saved to: {output_file}")

        # Show breakdown by year
        print(f"\n📈 Breakdown by academic year:")
        year_counts = unified_df["Academic Year"].value_counts().sort_index()
        for year, count in year_counts.items():
            print(f"   {year}: {count} courses")

        # Show sample data
        print(f"\n📋 Sample data:")
        print(unified_df.head(10).to_string(index=False))

        return unified_df
    else:
        print("❌ No courses could be extracted from any files!")
        return None


def merge_course_organisers(
    unified_csv="unified_course_data.csv", organisers_csv="course_organisers.csv"
):
    """
    Merge course organiser data with unified course data.

    Args:
        unified_csv: Path to unified course data CSV
        organisers_csv: Path to course organisers CSV

    Returns:
        DataFrame with merged data
    """
    print("\n=== MERGING COURSE ORGANISER DATA ===\n")

    try:
        # Load both datasets
        print(f"📖 Loading {unified_csv}...")
        unified_df = pd.read_csv(unified_csv)
        print(f"   ✅ Loaded {len(unified_df)} course records")

        print(f"📖 Loading {organisers_csv}...")
        organisers_df = pd.read_csv(organisers_csv)
        print(f"   ✅ Loaded {len(organisers_df)} organiser records")
        print()

        # Merge on Course Code and Academic Year
        print("🔄 Merging datasets...")
        merged_df = unified_df.merge(
            organisers_df,
            on=["Course Code", "Academic Year"],
            how="left",  # Keep all unified records, even if no organiser found
        )

        # Show merge statistics
        records_with_organiser = merged_df["Course Organiser"].notna().sum()
        records_without_organiser = merged_df["Course Organiser"].isna().sum()

        print(f"   ✅ Merge complete!")
        print(f"   📊 {records_with_organiser} records have course organiser")
        print(f"   ⚠️  {records_without_organiser} records missing course organiser")
        print()

        # Reorder columns to put Course Organiser after Course Name
        cols = list(merged_df.columns)
        if "Course Organiser" in cols:
            cols.remove("Course Organiser")
            # Insert after Course Name
            name_idx = cols.index("Course Name")
            cols.insert(name_idx + 1, "Course Organiser")
            merged_df = merged_df[cols]

        # Save merged data
        output_file = "unified_course_data.csv"
        merged_df.to_csv(output_file, index=False)
        print(f"💾 Saved merged data to: {output_file}")
        print()

        # Show sample
        print("📋 Sample merged data:")
        print(merged_df.head(10).to_string(index=False))

        return merged_df

    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        print(
            "   Make sure both unified_course_data.csv and course_organisers.csv exist."
        )
        print("   Run unified_extract.py first, then scrape_course_organisers.py")
        return None
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return None


if __name__ == "__main__":
    result = main()

    # Optionally merge course organisers if the file exists
    import os

    if os.path.exists("course_organisers.csv") and result is not None:
        print("\n" + "=" * 80)
        merged = merge_course_organisers()
        if merged is not None:
            print("\n✅ Course data extraction and organiser merge complete!")
    elif result is not None:
        print(
            "\n💡 Tip: Run 'python scrape_course_organisers.py' to add course organiser data!"
        )
