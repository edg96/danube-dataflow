"""
Module responsible for scraping data about the Senate from the official website of the Romanian Government.

Functions:
- scrape_senators_data: Scrape data from the official website of the Romanian Government where all the details about 
    Senate is presented (the list of senators is available on the page as a table).
- extract_political_party: Extracts the political party from a given HTML card element.
- capitalize_names: Capitalizes the first letter of each word in a string, while keeping the rest of the letters in lowercase.
- _is_circumscriptie_text: Helper function to identify if a given text contains the phrase "Circumscripţia electorală",
    which indicates that the text is related to an electoral district.
"""

import re
from datetime import datetime, UTC

from bs4 import BeautifulSoup, Tag
from unidecode import unidecode

from app.domain.senators.schemas import SenatorRecord
from app.constants.urls import SENATORS_URL
from app.constants.general import SENATORS_POLITICAL_PARTIES
from app.utils.helpers import (
    find_required_element,
    find_required_elements,
    receive_custom_session,
)


def scrape_senators_data() -> list[SenatorRecord]:
    """
    Scrape data from the official website of the Romanian Government where all the details
    about Senate is presented (the list of senators is available on the page as a table).

    Returns:
        A list of objects representing the senators, each senator containing its name, district and
            political party.

    Raises:
        AttributeError: If the expected HTML structure is not found during parsing.
        ValueError: If there is an issue with extracting or processing the senator data.
        IndexError: If there is an issue with accessing elements in the HTML structure.
    """

    session = receive_custom_session()
    response = session.get(SENATORS_URL, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")
    senators: list[SenatorRecord] = []

    container = find_required_element(soup, "div", id="ctl00_B_Center_updGrupuri")
    tab_content_div = find_required_element(container, "div", class_="tab-content")
    row_div = find_required_element(tab_content_div, "div", class_="row")
    cards = find_required_elements(row_div, "div", class_=["col-md-6", "col-lg-4"])
    circumscriptii = find_required_elements(
        container,
        "p",
        string=_is_circumscriptie_text,
    )

    for card, circumscriptie in zip(cards, circumscriptii):
        try:
            name_tag = find_required_element(card, "a")

            if not name_tag:
                continue

            extracted_name = name_tag.get_text(strip=True)
            formatted_name = capitalize_names(extracted_name)

            text = circumscriptie.get_text()
            numbers = re.findall(r"\d+", text)
            district_number = int(numbers[0]) if numbers else None
            district_name = unidecode(text.split()[-1]) if text.split() else None

            senator = SenatorRecord(
                name=unidecode(formatted_name),
                electoral_district_number=district_number,
                electoral_district_name=district_name,
                political_party=extract_political_party(card),
                scraped_at=datetime.now(UTC),
            )

            senators.append(senator)

        except (AttributeError, ValueError, IndexError) as e:
            print(e)

    return senators


def extract_political_party(card: Tag) -> str | None:
    """
    Extracts the political party from a given HTML card element.

    Args:
        card: A BeautifulSoup Tag object representing the HTML card containing senator information.

    Returns:
        A string representing the political party of the senator, or None if it cannot be determined.
    """

    p_tags = find_required_elements(card, "p")
    if not p_tags:
        return None

    political_party_text = p_tags[-1].get_text(strip=True).replace("–", "-").strip()
    return SENATORS_POLITICAL_PARTIES.get(unidecode(political_party_text))


def capitalize_names(full_name: str) -> str:
    """
    Capitalizes the first letter of each word in a string, while keeping the rest of the letters
    in lowercase.

    Args:
        full_name: A string representing a person's full name, which may contain multiple words.

    Returns:
        A string with the first letter of each word capitalized and the rest in lowercase.
    """

    return re.sub(
        r"[^\s-]+", lambda m: m.group()[0].upper() + m.group()[1:].lower(), full_name
    )


def _is_circumscriptie_text(text: str | None) -> bool:
    """
    Helper function to identify if a given text contains the phrase "Circumscripţia electorală",
    which indicates that the text is related to an electoral district.
    """

    return text is not None and "Circumscripţia electorală" in text
