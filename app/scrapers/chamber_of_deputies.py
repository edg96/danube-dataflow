"""
Module responsible for scraping data about the Chamber of Deputies from the official website of the Romanian Government.

Functions:
- scrape_deputies_data: Scrape data from the official website of the Romanian Government where all the details about Chamber of 
    Deputies is presented (the list of deputies is available on the page as a table).
"""

from datetime import datetime, UTC

from bs4 import BeautifulSoup
from unidecode import unidecode

from app.domain.deputies.schemas import DeputyRecord
from app.constants.urls import DEPUTIES_URL
from app.utils.helpers import (
    find_required_element,
    find_required_elements,
    receive_custom_session,
)


def scrape_deputies_data() -> list[DeputyRecord]:
    """
    Scrape data from the official website of the Romanian Government where all the details
    about Chamber of Deputies is presented (the list of deputies is available on the page as a table).

    Returns:
        A list of objects representing the deputies, each deputy containing its name, district and
            political party.

    Raises:
        AttributeError: If the expected HTML structure is not found during parsing.
        ValueError: If there is an issue with extracting or processing the deputy data.
        IndexError: If there is an issue with accessing elements in the HTML structure.
    """

    session = receive_custom_session()
    response = session.get(DEPUTIES_URL, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")
    deputies: list[DeputyRecord] = []

    elements = find_required_element(
        soup,
        "div",
        class_=["grup-parlamentar-list", "grupuri-parlamentare-list"],
    )

    table = find_required_elements(elements, "tr")

    for row in table:
        cells = row.find_all("td")

        if len(cells) < 4:
            continue

        electoral_district = cells[2].get_text(strip=True)

        parts = electoral_district.split("/")
        has_valid_district = len(parts) == 2 and parts[0].strip().isdigit()

        deputy = DeputyRecord(
            name=unidecode(cells[1].get_text(strip=True)),
            electoral_district_number=(
                int(parts[0].strip()) if has_valid_district else None
            ),
            electoral_district_name=(
                unidecode(parts[1].strip().capitalize()) if has_valid_district else None
            ),
            political_party=unidecode(cells[3].get_text(strip=False).strip()),
            scraped_at=datetime.now(UTC),
        )

        deputies.append(deputy)

    return deputies
