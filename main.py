import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from datetime import date, timedelta
from tge_scraper.scraper import scrape_range


def main():
    today = date.today()
    start_date = today - timedelta(days=30)

    # Scrape from 30 days ago up to today (inclusive)
    scrape_range(start_date, today)


if __name__ == "__main__":
    main()