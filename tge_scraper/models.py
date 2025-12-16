from dataclasses import dataclass
from typing import Optional


@dataclass
class TGEPageData:
    """
    Holds parsed information from the main TGE day page.
    """
    extracted_date: str           # "dd-mm-yyyy"
    year: str
    month: str
    day: str
    fixing_table_html: Optional[str]
    base_d_table_html: Optional[str]
    base_h_url: Optional[str]