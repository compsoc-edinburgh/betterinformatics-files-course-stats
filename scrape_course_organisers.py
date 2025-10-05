import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm
import sys
from pathlib import Path

# Academic years to scrape
ACADEMIC_YEARS = [
    "17-18", "18-19", "19-20", "20-21",
    "21-22", "22-23", "23-24", "24-25"
]

def scrape_course_organiser(course_code, academic_year):
    """
    Scrape course organiser for a specific course and academic year from DRPS.

    Args:
        course_code: Euclid code (e.g., "INFR10052")
        academic_year: Academic year in format "YY-YY" (e.g., "25-26")

    Returns:
        dict with course_code, academic_year, and organiser name, or None if not found
    """
    # Construct URL
    url = f"http://www.drps.ed.ac.uk/{academic_year}/dpt/cx{course_code.lower()}.htm"

    try:
        # Add 1 second delay to be respectful to DRPS server
        time.sleep(1)

        # Fetch page
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.text, 'html.parser')

        # Find the "Course organiser" row
        organiser_cell = soup.find('td', class_='rowhead1', string='Course organiser')

        if organiser_cell:
            # Get the next sibling td which contains the organiser name
            organiser_value_cell = organiser_cell.find_next_sibling('td')

            if organiser_value_cell:
                # Extract text before <br> tag
                organiser_text = organiser_value_cell.get_text(separator='\n', strip=True)
                # Take first line (name is before the br/contact info)
                organiser_name = organiser_text.split('\n')[0].strip()

                if organiser_name:
                    return {
                        'Course Code': course_code,
                        'Academic Year': f"20{academic_year}",
                        'Course Organiser': organiser_name
                    }

        return None

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            # Course doesn't exist for this year - this is expected
            return None
        else:
            print(f"  ⚠️  HTTP error for {course_code} ({academic_year}): {e}", file=sys.stderr)
            return None
    except requests.exceptions.RequestException as e:
        print(f"  ⚠️  Request error for {course_code} ({academic_year}): {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  ⚠️  Unexpected error for {course_code} ({academic_year}): {e}", file=sys.stderr)
        return None

def scrape_worker(args):
    """Worker function for parallel processing"""
    course_code, academic_year = args
    return scrape_course_organiser(course_code, academic_year)

def load_course_codes(filename='unique_euclid_codes.txt'):
    """Load course codes from file"""
    with open(filename, 'r') as f:
        codes = [line.strip() for line in f if line.strip()]
    return codes

def main():
    """Main function to scrape all course organisers"""
    print("=" * 80)
    print("📚 DRPS COURSE ORGANISER SCRAPER")
    print("=" * 80)
    print()

    # Load course codes
    print("📖 Loading course codes...")
    try:
        course_codes = load_course_codes()
        print(f"   ✅ Loaded {len(course_codes)} course codes")
    except FileNotFoundError:
        print("   ❌ Error: unique_euclid_codes.txt not found!")
        return

    # Generate all (course_code, year) combinations
    tasks = [(code, year) for code in course_codes for year in ACADEMIC_YEARS]
    total_tasks = len(tasks)

    print(f"📊 Total requests to make: {total_tasks}")
    print(f"⚙️  Using 6 parallel workers, ~1 request/second per worker")
    print(f"⏱️  Estimated time: ~{total_tasks // 6 // 60} minutes")
    print()

    # Scrape with parallel processing
    all_results = []
    num_workers = 6

    print("🔍 Scraping DRPS...")
    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        # Submit all tasks
        futures = {executor.submit(scrape_worker, task): task for task in tasks}

        # Process results as they complete
        with tqdm(total=total_tasks, desc="Progress", unit="request") as pbar:
            for future in as_completed(futures):
                result = future.result()
                if result:
                    all_results.append(result)
                pbar.update(1)

    print()
    print(f"✅ Scraping complete!")
    print(f"   Found {len(all_results)} course organiser records")
    print(f"   ({total_tasks - len(all_results)} courses not found - expected for courses not running in all years)")
    print()

    # Save to CSV
    if all_results:
        df = pd.DataFrame(all_results)
        # Sort by academic year and course code
        df = df.sort_values(['Academic Year', 'Course Code']).reset_index(drop=True)

        output_file = 'course_organisers.csv'
        df.to_csv(output_file, index=False)

        print(f"💾 Saved to: {output_file}")
        print()

        # Show statistics
        print("📈 Statistics by academic year:")
        year_counts = df['Academic Year'].value_counts().sort_index()
        for year, count in year_counts.items():
            print(f"   {year}: {count} courses")
        print()

        # Show sample data
        print("📋 Sample data (first 10 records):")
        print(df.head(10).to_string(index=False))
        print()

        # Show unique organisers
        unique_organisers = df['Course Organiser'].nunique()
        print(f"👥 Found {unique_organisers} unique course organisers")

        return df
    else:
        print("❌ No course organiser data could be scraped!")
        return None

if __name__ == "__main__":
    result = main()
