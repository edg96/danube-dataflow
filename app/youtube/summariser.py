"""
Module responsible for summarising parliamentary session videos using the Anthropic API.

Functions:
- summarise_session: Main function to generate a summary of a session video based on its transcript.
- _generate_anthropic_response: Internal function to call the Anthropic API with a constructed prompt.
- _build_user_prompt: Internal function to build the user prompt for Anthropic based on the video metadata and transcript.
- _get_system_prompt: Internal function to get the appropriate system prompt for Anthropic based on the video body.
- _get_institution_label: Internal function to get the human-readable label of the parliamentary institution based on the video body.
- _extract_json: Internal function to extract and clean JSON from Anthropic's response.
- _extract_people_mentioned: Internal function to extract the list of political actors mentioned from the Anthropic response payload.
- _format_political_actor: Internal function to format a political actor's information into a readable string.
- _as_string_list: Internal function to safely convert a value to a list of strings, filtering out non-string items and empty values.
"""

import json
import logging
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import cast

import anthropic

from app.config import settings
from app.constants.prompts import CHAMBER_SYSTEM_PROMPT, SENATE_SYSTEM_PROMPT
from app.youtube.schemas import SessionSummary, SessionVideo

logger = logging.getLogger(__name__)

JsonObject = dict[str, object]


def summarise_session(video: SessionVideo, transcript: str) -> SessionSummary | None:
    """
    Summarise a parliamentary session video using the Anthropic API.
    """

    if not transcript.strip():
        logger.warning("Empty transcript for video %s", video.video_id)
        return None

    if not settings.anthropic_api_key:
        logger.warning(
            "Anthropic API key is not configured correctly. Summarisation skipped for video %s",
            video.video_id,
        )
        return None

    try:
        raw_text = _generate_anthropic_response(video, transcript)

        if not raw_text:
            logger.warning("Empty Anthropic response for video %s", video.video_id)
            return None

        payload = _extract_json(raw_text)

        logger.info(
            "Anthropic JSON keys for video %s: %s",
            video.video_id,
            list(payload.keys()),
        )

        summary_text = str(payload.get("summary", "")).strip()
        if not summary_text:
            logger.warning(
                "Anthropic returned JSON without usable 'summary' for video %s. Keys: %s",
                video.video_id,
                list(payload.keys()),
            )
            return None

        return SessionSummary(
            video_id=video.video_id,
            body=video.body,
            session_date=video.session_date,
            summary=summary_text,
            key_topics=_as_string_list(payload.get("key_topics")),
            deputies_mentioned=_extract_people_mentioned(payload),
            decisions_made=_as_string_list(payload.get("decisions_made")),
            generated_at=datetime.now(timezone.utc),
        )

    except json.JSONDecodeError as exc:
        logger.exception(
            "Anthropic returned invalid JSON for video %s: %s",
            video.video_id,
            exc,
        )
        return None

    except ValueError as exc:
        logger.exception(
            "Anthropic returned unusable JSON for video %s: %s",
            video.video_id,
            exc,
        )
        return None

    except Exception as exc:
        logger.exception(
            "Failed to summarise video %s with Anthropic: %s",
            video.video_id,
            exc,
        )
        return None


def _generate_anthropic_response(video: SessionVideo, transcript: str) -> str:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=4000,
        temperature=0.2,
        system=_get_system_prompt(video.body),
        messages=[
            {
                "role": "user",
                "content": _build_user_prompt(video, transcript),
            }
        ],
    )

    text_blocks: list[str] = []
    for block in response.content:
        if getattr(block, "type", None) == "text":
            text = getattr(block, "text", "")
            if text:
                text_blocks.append(text)

    return "\n".join(text_blocks).strip()


def _build_user_prompt(video: SessionVideo, transcript: str) -> str:
    institution_label = _get_institution_label(video.body)
    session_date_label = (
        video.session_date.strftime("%d.%m.%Y") if video.session_date else "necunoscută"
    )
    system_prompt = _get_system_prompt(video.body)

    return f"""
{system_prompt}

Instituția ședinței: {institution_label}
Titlul videoclipului: {video.title}
Data ședinței: {session_date_label}

Returnează STRICT un obiect JSON valid, fără markdown, fără explicații, cu exact aceste chei:

{{
  "summary": "rezumat general amplu și informativ în română, proporțional cu densitatea reală a transcriptului, fără secțiuni separate pentru teme, decizii sau persoane",
  "key_topics": ["temă 1", "temă 2"],
  "decisions_made": ["decizie 1", "decizie 2"],
  "political_actors": [
    {{
      "name": "nume persoană",
      "role_or_party": "partid/funcție, dacă apare în transcript",
      "relevance": "de ce a fost menționată sau ce intervenție a avut"
    }}
  ]
}}

Reguli:
- Rezumatul trebuie să fie proporțional cu conținutul real al ședinței.
- Dacă ședința este scurtă sau procedurală, rezumatul trebuie să fie concis, dar complet.
- Dacă ședința conține dezbateri dense, declarații politice importante sau voturi numeroase, rezumatul trebuie să fie mai amplu și contextual.
- Nu adăuga paragrafe doar pentru volum.
- Nu repeta aceeași idee în forme diferite.
- Prioritizează informațiile cu miză politică, legislativă, instituțională sau socială.
- Explică pe scurt de ce subiectele importante contează.
- Menționează tensiunile, controversele sau diferențele de poziție doar dacă apar clar în transcript.
- Nu inventa context care nu reiese din transcript.
- "key_topics" și "decisions_made" trebuie să fie cât mai complete, dar fără elemente inventate sau redundante.
- Nu returna o listă simplă de nume.
- Pentru fiecare persoană politică menționată, explică pe scurt rolul ei în ședință.
- Include doar persoane cu o intervenție, propunere, critică, vot, rol procedural sau mențiune clar relevantă.
- Nu include persoane doar pentru că apar accidental în transcript.
- Dacă nu se poate stabili relevanța persoanei, nu o include.
- "political_actors" trebuie să conțină obiecte cu "name", "role_or_party" și "relevance".

Transcript:
{transcript}
""".strip()


def _get_system_prompt(body: str) -> str:
    if body == "chamber_of_deputies":
        return CHAMBER_SYSTEM_PROMPT

    if body == "senate":
        return SENATE_SYSTEM_PROMPT

    raise ValueError(f"Unsupported parliamentary body: {body}")


def _get_institution_label(body: str) -> str:
    if body == "chamber_of_deputies":
        return "Camera Deputaților"

    if body == "senate":
        return "Senatul României"

    raise ValueError(f"Unsupported parliamentary body: {body}")


def _extract_json(text: str) -> JsonObject:
    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    loaded = json.loads(cleaned)

    if not isinstance(loaded, dict):
        raise ValueError("Anthropic response JSON must be an object.")

    return cast(JsonObject, loaded)


def _extract_people_mentioned(payload: JsonObject) -> list[str]:
    actors = payload.get("political_actors")

    if isinstance(actors, list):
        actor_items = cast(list[object], actors)
        people: list[str] = []

        for actor in actor_items:
            formatted_actor = _format_political_actor(actor)
            if formatted_actor:
                people.append(formatted_actor)

        return people

    fallback_people = payload.get("deputies_mentioned") or payload.get(
        "senators_mentioned"
    )
    return _as_string_list(fallback_people)


def _format_political_actor(actor: object) -> str | None:
    if not isinstance(actor, Mapping):
        return None

    actor_data = cast(Mapping[str, object], actor)

    name = str(actor_data.get("name", "")).strip()
    role = str(actor_data.get("role_or_party", "")).strip()
    relevance = str(actor_data.get("relevance", "")).strip()

    if not name or not relevance:
        return None

    if role:
        return f"{name} — {role}: {relevance}"

    return f"{name}: {relevance}"


def _as_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []

    items = cast(list[object], value)
    result: list[str] = []

    for item in items:
        if item is None:
            continue

        text = str(item).strip()
        if text:
            result.append(text)

    return result
