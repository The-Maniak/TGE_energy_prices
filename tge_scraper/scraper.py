import logging
from datetime import date, timedelta
from typing import Optional

import requests
from bs4 import BeautifulSoup

from .config import (
    BASE_URL,
    PARENT_DIR,
    FIXING_DIR,
    BASE_H_DIR,
    BASE_D_DIR,
    REQUEST_TIMEOUT,
)
from .parsing import (
    extract_page_data,
    parse_fixing_table,
    parse_base_h_table,
    parse_base_d_table,
)
from .storage import ensure_dir, file_exists


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def format_tge_url(d: date) -> str:
    dt_str = d.strftime("%d-%m-%Y")
    return f"{BASE_URL}?dateShow={dt_str}&dateAction=next"


def scrape_day(d: date, session: Optional[requests.Session] = None) -> None:
    """
    Scrape and save data for a single day, skipping existing files.
    """
    session = session or requests.Session()
    url = format_tge_url(d)
    logging.info("Fetching main page for %s: %s", d, url)

    resp = session.get(url, timeout=REQUEST_TIMEOUT)
    if resp.status_code != 200:
        logging.warning("Failed to retrieve %s: HTTP %s", url, resp.status_code)
        return

    page_data = extract_page_data(resp.text)
    if page_data is None:
        logging.warning("Failed to parse page for %s", d)
        return

    year, month, day = page_data.year, page_data.month, page_data.day

    # ---------- Fixing ----------
    if page_data.fixing_table_html:
        fixing_dir = PARENT_DIR / FIXING_DIR / year / month
        ensure_dir(fixing_dir)
        fixing_path = fixing_dir / f"{year}-{month}-{day}.csv"

        if not file_exists(fixing_path):
            df_fixing = parse_fixing_table(page_data.fixing_table_html)
            df_fixing.to_csv(fixing_path, index=False, encoding="utf-8-sig")
            logging.info("Saved Fixing data to: %s", fixing_path)
    else:
        logging.info("No Fixing table found for %s", d)

    # ---------- Base_h ----------
    if page_data.base_h_url:
        logging.info("Fetching Base_h page: %s", page_data.base_h_url)
        base_h_resp = session.get(page_data.base_h_url, timeout=REQUEST_TIMEOUT)

        if base_h_resp.status_code == 200:
            base_h_soup = BeautifulSoup(base_h_resp.text, "lxml")
            base_h_table = base_h_soup.find("table", id="footable_kontrakty_godzinowe")

            if base_h_table:
                base_h_dir = PARENT_DIR / BASE_H_DIR / year / month
                ensure_dir(base_h_dir)
                base_h_path = base_h_dir / f"{year}-{month}-{day}.csv"

                if not file_exists(base_h_path):
                    df_base_h = parse_base_h_table(
                        str(base_h_table), page_data.extracted_date
                    )
                    df_base_h.to_csv(base_h_path, index=False, encoding="utf-8-sig")
                    logging.info("Saved Base_h data to: %s", base_h_path)
            else:
                logging.info("No Base_h table found for %s", d)
        else:
            logging.warning(
                "Failed to retrieve Base_h page %s: HTTP %s",
                page_data.base_h_url,
                base_h_resp.status_code,
            )
    else:
        logging.info("No Base_h link found for %s", d)

    # ---------- Base_D ----------
    if page_data.base_d_table_html:
        base_d_dir = PARENT_DIR / BASE_D_DIR / year / month
        ensure_dir(base_d_dir)
        base_d_path = base_d_dir / f"TGE_base_D_{year}-{month}-{day}.csv"

        if not file_exists(base_d_path):
            df_base_d = parse_base_d_table(
                page_data.base_d_table_html, page_data.extracted_date
            )
            df_base_d.to_csv(base_d_path, index=False, encoding="utf-8-sig")
            logging.info("Saved Base_D data to: %s", base_d_path)
    else:
        logging.info("No Base_D table found for %s", d)


def scrape_range(start: date, end: date) -> None:
    """
    Scrape from start to end inclusive.
    """
    session = requests.Session()
    current = start
    while current <= end:
        scrape_day(current, session=session)
        current += timedelta(days=1)