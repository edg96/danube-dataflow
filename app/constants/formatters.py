import re
from typing import Any

from app.youtube.schemas import SessionBody


BODY_CONFIG: dict[SessionBody, dict[str, Any]] = {
    "chamber_of_deputies": {
        "channel_url": "https://www.youtube.com/@camdeputatilor/videos",
        "label": "Camera Deputaților",
        "title_patterns": [
            re.compile(
                r"[SsŞşȘș]edin[tTŢţȚț]a(?:\s+(?:de|în)\s+plen)?\s+(?:a\s+)?Camerei\s+Deputa[tTŢţȚț]ilor(?:\s+României)?"
                r"(?:\s+din\s+data\s+de|\s+din)\s+"
                r"(\d{2}\.\d{2}\.\d{4}|\d{1,2}[\s.]?[A-Za-zĂÂÎȘŞȚŢăâîșşțţ]+[\s.]\d{4})",
                re.IGNORECASE | re.UNICODE,
            ),
            re.compile(
                r"Meeting\s+of\s+the\s+Chamber\s+of\s+Deputies(?:\s+of\s+Romania)?\s+(?:on|of)\s+"
                r"([A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{2}\.\d{2}\.\d{4})",
                re.IGNORECASE | re.UNICODE,
            ),
        ],
        "date_formats": ["%d.%m.%Y", "%d %B %Y", "%B %d, %Y"],
    },
    "senate": {
        "channel_url": "https://www.youtube.com/@SenatulRomaniei/streams",
        "label": "Senatul României",
        "title_patterns": [
            re.compile(
                r"[SsŞşȘș]edin[tTŢţȚț]a(?:\s+de\s+plen)?\s+(?:a\s+)?Senatului(?:\s+României)?\s+din\s+data\s+de\s+"
                r"(\d{1,2}[\s.]?[A-Za-zĂÂÎȘŞȚŢăâîșşțţ]+[\s.]\d{4}|\d{1,2}\.\d{1,2}\.\d{4})",
                re.IGNORECASE | re.UNICODE,
            ),
            re.compile(
                r"Meeting\s+of\s+the\s+Senate\s+of\s+Romania\s+on\s+"
                r"([A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{2}\.\d{2}\.\d{4})",
                re.IGNORECASE | re.UNICODE,
            ),
        ],
        "date_formats": ["%d.%m.%Y", "%d %B %Y", "%B %d, %Y"],
    },
}