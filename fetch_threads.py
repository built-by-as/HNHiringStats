"""
Script to fetch all HackerNews "Who's Hiring" threads from January 2010 to November 2025.
Uses HN Algolia API to search for threads and Playwright to get comment counts.
"""

import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from playwright.sync_api import sync_playwright


def search_hn_threads(query, start_date, end_date, author=None):
    """
    Search HackerNews using Algolia API for threads matching the query.
    """
    base_url = "https://hn.algolia.com/api/v1/search"
    
    tags = "story"
    if author:
        tags += f",author_{author}"
    
    params = {
        "query": query,
        "tags": tags,
        "numericFilters": f"created_at_i>={start_date},created_at_i<={end_date}",
        "hitsPerPage": 1000
    }
    
    response = requests.get(base_url, params=params)
    response.raise_for_status()
    
    return response.json()


def extract_month_year_from_title(title):
    """
    Extract month and year from thread title.
    Example: "Ask HN: Who is hiring? (January 2024)" -> ("January", 2024)
    """
    import re

    # Pattern to match month and year in parentheses
    pattern = r'\(([A-Za-z]+)\s+(\d{4})\)'
    match = re.search(pattern, title)
    
    if match:
        month = match.group(1)
        year = int(match.group(2))
        return month, year
    
    return None, None


def get_comment_count_with_playwright(url):
    """
    Use Playwright to get the comment count from a HN thread.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto(url, timeout=30000)
            page.wait_for_load_state("networkidle")
            
            # Find the comment count in the subtext
            subtext = page.query_selector('td.subtext')
            if subtext:
                links = subtext.query_selector_all('a')
                if links:
                    last_link = links[-1]
                    text = last_link.inner_text().strip()
                    
                    # Check if it's a comment link
                    if 'comment' in text.lower() or 'discuss' in text.lower():
                        if 'discuss' in text.lower():
                            count = 0
                        else:
                            # Extract number from "123 comments"
                            import re
                            numbers = re.findall(r'\d+', text)
                            count = int(numbers[0]) if numbers else 0
                        
                        browser.close()
                        return count
            
            browser.close()
            return 0
            
        except Exception as e:
            print(f"Error getting comment count from {url}: {e}")
            browser.close()
            return 0


def fetch_all_hiring_threads():
    """
    Fetch all "Who's Hiring" and "Who Wants to be Hired" threads.
    """
    # Date range: January 2010 to November 2025
    start_timestamp = int(datetime(2010, 1, 1).timestamp())
    end_timestamp = int(datetime(2025, 11, 30, 23, 59, 59).timestamp())
    
    print("Searching for 'Who is hiring' threads by whoishiring user...")
    hiring_results = search_hn_threads("Who is hiring", start_timestamp, end_timestamp, author="whoishiring")
    
    print("Searching for 'Who wants to be hired' threads by whoishiring user...")
    wants_results = search_hn_threads("Who wants to be hired", start_timestamp, end_timestamp, author="whoishiring")
    
    # Filter and organize results
    hiring_threads = {}
    wants_threads = {}
    
    # Process "Who is hiring" threads
    for hit in hiring_results.get('hits', []):
        title = hit.get('title', '')
        title_lower = title.lower()
        
        # Only match "Who is hiring?" posts, not "Who Is Hiring Remote Works?" etc.
        # Look for the pattern "who is hiring?" or "who's hiring?" followed by month/year
        if ('who is hiring?' in title_lower or 'who\'s hiring?' in title_lower):
            # Exclude remote-specific or other specialized hiring posts
            if 'remote' not in title_lower and 'freelancer' not in title_lower:
                month, year = extract_month_year_from_title(title)
                if month and year:
                    object_id = hit.get('objectID')
                    url = f"https://news.ycombinator.com/item?id={object_id}"
                    num_comments = hit.get('num_comments', 0)
                    
                    key = (year, month)
                    hiring_threads[key] = {
                        'url': url,
                        'comments': num_comments,
                        'title': title
                    }
    
    # Process "Who wants to be hired" threads
    for hit in wants_results.get('hits', []):
        title = hit.get('title', '')
        title_lower = title.lower()
        
        if 'who wants to be hired?' in title_lower:
            # Exclude specialized posts
            if 'remote' not in title_lower and 'freelancer' not in title_lower:
                month, year = extract_month_year_from_title(title)
                if month and year:
                    object_id = hit.get('objectID')
                    url = f"https://news.ycombinator.com/item?id={object_id}"
                    num_comments = hit.get('num_comments', 0)
                    
                    key = (year, month)
                    wants_threads[key] = {
                        'url': url,
                        'comments': num_comments,
                        'title': title
                    }
    
    print(f"\nFound {len(hiring_threads)} 'Who is hiring' threads")
    print(f"Found {len(wants_threads)} 'Who wants to be hired' threads")
    
    return hiring_threads, wants_threads


def create_csv_from_threads(hiring_threads, wants_threads, output_path):
    """
    Create a CSV file from the fetched threads.
    """
    # Month name to number mapping for proper sorting
    month_map = {
        'January': 1, 'February': 2, 'March': 3, 'April': 4,
        'May': 5, 'June': 6, 'July': 7, 'August': 8,
        'September': 9, 'October': 10, 'November': 11, 'December': 12
    }
    
    # Get all unique (year, month) combinations
    all_keys = set(hiring_threads.keys()) | set(wants_threads.keys())
    
    # Sort by year and month chronologically
    all_keys = sorted(all_keys, key=lambda x: (x[0], month_map.get(x[1], 0)))
    
    # Create data rows
    rows = []
    for year, month in all_keys:
        hiring_data = hiring_threads.get((year, month), {})
        wants_data = wants_threads.get((year, month), {})
        
        row = {
            'year': year,
            'month': month,
            'hackernews_who_is_hiring_url': hiring_data.get('url', ''),
            'hackernews_who_wants_to_be_hired_url': wants_data.get('url', ''),
            'who_is_hiring_comments': hiring_data.get('comments', ''),
            'who_wants_to_be_hired_comments': wants_data.get('comments', '')
        }
        rows.append(row)
    
    # Create DataFrame and save to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    
    print(f"\n✅ Created CSV with {len(rows)} entries at {output_path}")
    print(f"\nPreview of first few rows:")
    print(df.head(10))
    
    return df


def find_missing_months(hiring_threads, wants_threads):
    """
    Find missing months and incomplete entries starting from the first month
    where we have both "Who's hiring" and "Who wants to be hired".
    """
    # Month name to number mapping
    month_map = {
        'January': 1, 'February': 2, 'March': 3, 'April': 4,
        'May': 5, 'June': 6, 'July': 7, 'August': 8,
        'September': 9, 'October': 10, 'November': 11, 'December': 12
    }
    month_names = list(month_map.keys())
    
    # Find all keys that have both threads
    both_keys = set(hiring_threads.keys()) & set(wants_threads.keys())
    
    if not both_keys:
        return [], []
    
    # Sort and find the first month with both
    sorted_both = sorted(both_keys, key=lambda x: (x[0], month_map.get(x[1], 0)))
    first_year, first_month = sorted_both[0]
    
    # Get current date
    current_date = datetime.now()
    current_year = current_date.year
    current_month = current_date.month
    
    # Generate all expected months from first_month to current
    expected_months = []
    year = first_year
    month_idx = month_map[first_month]
    
    while (year < current_year) or (year == current_year and month_idx <= current_month):
        month_name = month_names[month_idx - 1]
        expected_months.append((year, month_name))
        
        month_idx += 1
        if month_idx > 12:
            month_idx = 1
            year += 1
    
    # Find missing months (no threads at all)
    all_keys = set(hiring_threads.keys()) | set(wants_threads.keys())
    missing_months = [m for m in expected_months if m not in all_keys]
    
    # Find incomplete entries (have one but not the other)
    incomplete_entries = []
    for month_key in expected_months:
        has_hiring = month_key in hiring_threads
        has_wants = month_key in wants_threads
        
        if has_hiring and not has_wants:
            incomplete_entries.append((month_key, 'wants'))
        elif has_wants and not has_hiring:
            incomplete_entries.append((month_key, 'hiring'))
    
    return missing_months, incomplete_entries


def search_for_specific_month(year, month, thread_type, author="whoishiring"):
    """
    Search for a specific month's hiring thread.
    thread_type: 'hiring' or 'wants'
    """
    # Create a narrow date range for that specific month
    month_map = {
        'January': 1, 'February': 2, 'March': 3, 'April': 4,
        'May': 5, 'June': 6, 'July': 7, 'August': 8,
        'September': 9, 'October': 10, 'November': 11, 'December': 12
    }
    
    month_num = month_map[month]
    start_date = datetime(year, month_num, 1)
    
    # End date is start of next month
    if month_num == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month_num + 1, 1)
    
    start_timestamp = int(start_date.timestamp())
    end_timestamp = int(end_date.timestamp())
    
    # Determine query
    if thread_type == 'hiring':
        query = "Who is hiring"
    else:
        query = "Who wants to be hired"
    
    try:
        results = search_hn_threads(query, start_timestamp, end_timestamp, author=author)
        
        # Filter results
        for hit in results.get('hits', []):
            title = hit.get('title', '')
            title_lower = title.lower()
            
            # Check if this is the right type of post
            if thread_type == 'hiring':
                if ('who is hiring?' in title_lower or 'who\'s hiring?' in title_lower):
                    if 'remote' not in title_lower and 'freelancer' not in title_lower:
                        extracted_month, extracted_year = extract_month_year_from_title(title)
                        if extracted_month == month and extracted_year == year:
                            object_id = hit.get('objectID')
                            url = f"https://news.ycombinator.com/item?id={object_id}"
                            num_comments = hit.get('num_comments', 0)
                            return {
                                'url': url,
                                'comments': num_comments,
                                'title': title
                            }
            else:  # wants
                if 'who wants to be hired?' in title_lower:
                    if 'remote' not in title_lower and 'freelancer' not in title_lower:
                        extracted_month, extracted_year = extract_month_year_from_title(title)
                        if extracted_month == month and extracted_year == year:
                            object_id = hit.get('objectID')
                            url = f"https://news.ycombinator.com/item?id={object_id}"
                            num_comments = hit.get('num_comments', 0)
                            return {
                                'url': url,
                                'comments': num_comments,
                                'title': title
                            }
        
        return None
    except Exception as e:
        print(f"  Error searching for {month} {year} ({thread_type}): {e}")
        return None


def fill_missing_data(hiring_threads, wants_threads):
    """
    Attempt to fill in missing months and incomplete entries.
    """
    print("\n" + "=" * 60)
    print("Second Pass: Filling Missing Data")
    print("=" * 60)
    
    missing_months, incomplete_entries = find_missing_months(hiring_threads, wants_threads)
    
    if not missing_months and not incomplete_entries:
        print("\nNo missing data found! Dataset is complete.")
        return hiring_threads, wants_threads
    
    print(f"\nFound {len(missing_months)} missing month(s)")
    print(f"Found {len(incomplete_entries)} incomplete entry/entries")
    
    # Try to fill missing months (both threads missing)
    if missing_months:
        print("\nAttempting to fill missing months:")
        for year, month in missing_months:
            print(f"  Searching for {month} {year}...")
            
            # Try to find hiring thread
            hiring_data = search_for_specific_month(year, month, 'hiring')
            if hiring_data:
                hiring_threads[(year, month)] = hiring_data
                print(f"    ✓ Found 'Who is hiring' thread")
            
            # Try to find wants thread
            wants_data = search_for_specific_month(year, month, 'wants')
            if wants_data:
                wants_threads[(year, month)] = wants_data
                print(f"    ✓ Found 'Who wants to be hired' thread")
            
            if not hiring_data and not wants_data:
                print(f"    ✗ No threads found for this month")
    
    # Try to fill incomplete entries
    if incomplete_entries:
        print("\nAttempting to fill incomplete entries:")
        for (year, month), missing_type in incomplete_entries:
            print(f"  Searching for {month} {year} ({missing_type})...")
            
            if missing_type == 'hiring':
                hiring_data = search_for_specific_month(year, month, 'hiring')
                if hiring_data:
                    hiring_threads[(year, month)] = hiring_data
                    print(f"    ✓ Found 'Who is hiring' thread")
                else:
                    print(f"    ✗ 'Who is hiring' thread not found")
            else:  # wants
                wants_data = search_for_specific_month(year, month, 'wants')
                if wants_data:
                    wants_threads[(year, month)] = wants_data
                    print(f"    ✓ Found 'Who wants to be hired' thread")
                else:
                    print(f"    ✗ 'Who wants to be hired' thread not found")
    
    return hiring_threads, wants_threads


def main():
    print("=" * 60)
    print("HackerNews Hiring Threads Fetcher")
    print("Fetching threads from January 2010 to November 2025")
    print("=" * 60)
    print()
    
    # First pass: Fetch threads
    hiring_threads, wants_threads = fetch_all_hiring_threads()
    
    # Second pass: Fill in missing data
    hiring_threads, wants_threads = fill_missing_data(hiring_threads, wants_threads)
    
    # Create CSV
    output_path = Path(__file__).parent / "data.csv"
    df = create_csv_from_threads(hiring_threads, wants_threads, output_path)
    
    # Display summary statistics
    print("\n" + "=" * 60)
    print("Summary Statistics:")
    print("=" * 60)
    
    total_entries = len(df)
    entries_with_both = len(df[(df['hackernews_who_is_hiring_url'] != '') & 
                               (df['hackernews_who_wants_to_be_hired_url'] != '')])
    entries_with_hiring_only = len(df[(df['hackernews_who_is_hiring_url'] != '') & 
                                      (df['hackernews_who_wants_to_be_hired_url'] == '')])
    entries_with_wants_only = len(df[(df['hackernews_who_is_hiring_url'] == '') & 
                                     (df['hackernews_who_wants_to_be_hired_url'] != '')])
    
    print(f"Total entries: {total_entries}")
    print(f"Entries with both threads: {entries_with_both}")
    print(f"Entries with only 'Who is hiring': {entries_with_hiring_only}")
    print(f"Entries with only 'Who wants to be hired': {entries_with_wants_only}")
    
    if len(df) > 0:
        print(f"\nDate range: {df['month'].iloc[0]} {df['year'].iloc[0]} to {df['month'].iloc[-1]} {df['year'].iloc[-1]}")
    
    print("\n✅ Done! You can now run the Streamlit app to visualize the data.")


if __name__ == "__main__":
    main()

