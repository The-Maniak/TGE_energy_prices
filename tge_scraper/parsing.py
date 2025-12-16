import re
from typing import Optional

import pandas as pd
from bs4 import BeautifulSoup

from .models import TGEPageData


def extract_page_data(html: str) -> Optional[TGEPageData]:
    """
    Parse the HTML for one day and return the extracted date,
    the relevant table HTML, and the Base_h URL (if present).
    """
    soup = BeautifulSoup(html, "lxml")

    date_section = soup.find("h4", class_="kontrakt-date")
    if not date_section:
        return None

    date_str = date_section.find("small").get_text(strip=True)
    match = re.search(r"\b\d{1,2}-\d{1,2}-\d{4}\b", date_str)
    if not match:
        return None

    extracted_date = match.group()  # dd-mm-yyyy
    day = extracted_date[0:2]
    month = extracted_date[3:5]
    year = extracted_date[6:]

    fixing_table = soup.find("table", id="rdn")
    base_d_table = soup.find("table", id="footable_indeksy_0")
    base_h_link_element = soup.find("a", class_="more show-indeksy-0")

    base_h_url = None
    if base_h_link_element and base_h_link_element.has_attr("href"):
        href = base_h_link_element["href"]
        if href.startswith("/"):
            base_h_url = f"https://tge.pl{href}"
        else:
            base_h_url = f"https://tge.pl/{href}"

    return TGEPageData(
        extracted_date=extracted_date,
        year=year,
        month=month,
        day=day,
        fixing_table_html=str(fixing_table) if fixing_table else None,
        base_d_table_html=str(base_d_table) if base_d_table else None,
        base_h_url=base_h_url,
    )


def parse_fixing_table(html: str) -> pd.DataFrame:
    dfs = pd.read_html(html, decimal=",", thousands=" ", header=[0, 1])
    df = dfs[0]

    # Flatten multi-level headers
    new_columns = []
    for level_0, level_1 in df.columns:
        if "Unnamed" in str(level_0):
            new_columns.append(level_1)
        else:
            new_columns.append(f"{level_0} {level_1}".strip())
    df.columns = new_columns

    return df


def parse_base_h_table(html: str, extracted_date: str) -> pd.DataFrame:
    dfs = pd.read_html(html, decimal=",", thousands=" ")
    df = dfs[0]
    df.columns = ["Czas", "Kurs [PLN/MWh]", "Wolumen [MWh]"]
    df.insert(0, "Data", extracted_date)
    return df


def parse_base_d_table(html: str, extracted_date: str) -> pd.DataFrame:
    dfs = pd.read_html(html, decimal=",", thousands=" ")
    df = dfs[0]
    df.insert(0, "Data", extracted_date)
    return df