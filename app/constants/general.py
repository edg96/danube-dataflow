"""
Module responsible for storing general constants used across the application.
"""

# Mapping of Romanian Senate political groups to their abbreviations
SENATORS_POLITICAL_PARTIES = {
    "Grupul parlamentar al Partidului Social Democrat": "PSD",
    "Grupul parlamentar Alianta pentru Unirea Romanilor": "AUR",
    "Grupul parlamentar al Partidului National Liberal": "PNL",
    "Grupul parlamentar al Uniunii Salvati Romania": "USR",
    "Grupul parlamentar PACE - Intai Romania": "PACE",
    "Grupul parlamentar al Uniunii Democrate Maghiare din Romania": "UDMR",
    "Senatori neafiliati": "Neafiliat",
}

# Mapping of Romanian month names to their English equivalents for date parsing
ROMANIAN_MONTHS = {
    "ianuarie": "January",
    "februarie": "February",
    "martie": "March",
    "aprilie": "April",
    "mai": "May",
    "iunie": "June",
    "iulie": "July",
    "august": "August",
    "septembrie": "September",
    "octombrie": "October",
    "noiembrie": "November",
    "decembrie": "December",
}

# Mapping of Romanian parliamentary bodies to their official titles
BODY_SECTION_TITLES = {
    "chamber_of_deputies": "Camera Deputaților",
    "senate": "Senatul României",
}

# Mapping of Romanian parliamentary bodies to the labels used for mentioned people in summaries
BODY_PEOPLE_LABELS = {
    "chamber_of_deputies": "Deputați menționați",
    "senate": "Senatori menționați",
}

# Default limit for scanning YouTube channels with yt-dlp
DEFAULT_YTDLP_SCAN_LIMIT = 400

# Date formats to try when parsing session dates from video titles or other sources
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y")
LOCAL_ENVS = {"dev", "local", "test"}
