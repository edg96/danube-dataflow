"""
Module responsible for sending the daily parliamentary intelligence report via email.
This includes building the email subject and HTML body using Jinja2 templates and sending the email using SMTP with the configured settings. 
The report includes summaries of recent parliamentary sessions and tables of current deputies and senators. 
For summaries if none are available, the email will still be sent with a placeholder message indicating that no new sessions were found.

Functions:
- send_daily_report: Main function to send the daily report email, which builds the subject and HTML body and sends the email to the configured recipients.
- _build_subject: Helper function to build the email subject line, including session dates if available.
- _build_html: Helper function to build the HTML body of the email using Jinja2 templates, including sections for session summaries, deputies, and senators.
- _render_summaries: Helper function to render the session summaries section of the email, or a placeholder if no summaries are available.
- _render_members_table: Helper function to render an HTML table for a list of parliamentary members, or a placeholder if the list is empty.
- _format_summary: Helper function to format the summary text by splitting it into paragraphs and wrapping them in <p> tags for HTML rendering.
- _items_to_html: Helper function to convert a list of strings into an HTML unordered list, or return a placeholder if the list is empty.
"""

import logging
import smtplib
from typing import Optional
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.config import settings
from app.constants.general import BODY_SECTION_TITLES, BODY_PEOPLE_LABELS
from app.domain.deputies.schemas import DeputyRecord
from app.domain.senators.schemas import SenatorRecord
from app.youtube.schemas import SessionSummary

logger = logging.getLogger(__name__)

_env = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=select_autoescape(["html"]),
)


def send_daily_report(
    deputies: list[DeputyRecord],
    senators: list[SenatorRecord],
    summaries: list[SessionSummary],
    recipients: Optional[list[str]] = None,
) -> None:
    """
    Send the daily parliamentary intelligence report by email.

    Args:
        deputies: Current list of deputies from the scraper.
        senators: Current list of senators from the scraper.
        summaries: AI summaries of recent YouTube sessions.
        recipients: Override the default recipient list from settings.
    """

    to_list = recipients or settings.recipient_list
    if not to_list:
        logger.warning("No email recipients configured — skipping send")
        return

    subject = _build_subject(summaries)
    html_body = _build_html(deputies, senators, summaries)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.email_from
    msg["To"] = ", ".join(to_list)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.sendmail(settings.email_from, to_list, msg.as_string())
        logger.info(
            "🔵 Daily report sent to %d recipient(s): %s",
            len(to_list),
            settings.email_recipients,
        )
    except smtplib.SMTPException as exc:
        logger.error("🔴 Failed to send email: %s", exc)
        raise


# Builder functions for email content

def _build_subject(summaries: list[SessionSummary]) -> str:
    """
    Build the email subject line, including session dates if available.
    
    Args:
        summaries: List of session summaries to extract dates from for the subject.
    
    Returns: 
        A formatted subject string.
    """

    date_str = datetime.now(ZoneInfo("Europe/Bucharest")).strftime("%d.%m.%Y")
    if summaries:
        dates = ", ".join(
            s.session_date.strftime("%d.%m.%Y") for s in summaries if s.session_date
        )
        return f"Raport Parlamentar Zilnic — {date_str} | Ședințe: {dates}"
    return f"Raport Parlamentar Zilnic — {date_str}"


def _build_html(
    deputies: list[DeputyRecord],
    senators: list[SenatorRecord],
    summaries: list[SessionSummary],
) -> str:
    """
    Build the HTML body of the email using Jinja2 templates.
    
    Args:
        deputies: List of deputy records to include in the report.
        senators: List of senator records to include in the report.
        summaries: List of session summaries to include in the report.
    
    Returns:
        A rendered HTML string for the email body.
    """

    template = _env.get_template("report.html")

    return template.render(
        generated_at=datetime.now(ZoneInfo("Europe/Bucharest")).strftime("%d %B %Y, %H:%M Romania time"),
        summaries_html=_render_summaries(summaries),
        deputies_html=_render_members_table(deputies, "Deputați"),
        senators_html=_render_members_table(senators, "Senatori"),
    )


# Helpers for building email content

def _render_summaries(summaries: list[SessionSummary]) -> str:
    """
    Render the session summaries section of the email, or a placeholder if no summaries are available.
    
    Args:
        summaries: List of session summaries to render.
    Returns:
        An HTML string representing the summaries section of the email.
    """

    if not summaries:
        return """
        <div class="section">
            <h2>📹 Rezumate Ședințe</h2>
            <p style="color:#64748b">Nu au fost găsite ședințe noi pentru ziua de ieri.</p>
        </div>
        """

    sections = ['<div class="section"><h2>📹 Rezumate Ședințe</h2>']

    for index, summary in enumerate(summaries, 1):
        institution_label = BODY_SECTION_TITLES.get(summary.body, "Parlament")
        people_label = BODY_PEOPLE_LABELS.get(summary.body, "Participanți menționați")
        date_label = (
            summary.session_date.strftime("%d.%m.%Y")
            if summary.session_date
            else "Dată necunoscută"
        )

        
        summary_html = _format_summary(summary.summary)

        sections.append(
            f"""
            <div class="summary-card">

                <div style="margin-bottom:18px;">
                    <div style="font-size:12px; color:#0f766e; font-weight:700; text-transform:uppercase;">
                        Ședință parlamentară #{index}
                    </div>

                    <h3 style="font-size:20px; color:#0f766e; margin:6px 0 2px;">
                        {institution_label}
                    </h3>

                    <div style="font-size:13px; color:#64748b;">
                        Data ședinței: <strong>{date_label}</strong>
                    </div>
                </div>

                <!-- SUMMARY -->
                <div style="background:#ffffff; padding:14px; border-radius:8px; border:1px solid #e5e7eb;">
                    <h3 style="color:#0f766e; margin-bottom:10px;">Rezumat general</h3>
                    <div class="summary-body">{summary_html}</div>
                </div>

                <!-- KEY TOPICS -->
                <div style="margin-top:18px;">
                    <h3 style="color:#0f766e;">Teme cheie</h3>
                    {_items_to_html(summary.key_topics)}
                </div>

                <!-- DECISIONS -->
                <div style="margin-top:18px;">
                    <h3 style="color:#0f766e;">Decizii și voturi</h3>
                    {_items_to_html(summary.decisions_made)}
                </div>

                <!-- PEOPLE -->
                <div style="margin-top:18px;">
                    <h3 style="color:#0f766e;">{people_label}</h3>
                    {_items_to_html(summary.deputies_mentioned)}
                </div>

            </div>
            """
        )

    sections.append("</div>")
    return "".join(sections)


def _render_members_table(
    records: list[DeputyRecord] | list[SenatorRecord],
    label: str,
) -> str:
    """
    Render an HTML table for a list of parliamentary members, or a placeholder if the list is empty.
    
    Args:
        records: List of DeputyRecord or SenatorRecord to render in the table.
        label: The label to use in the section header ("Deputați" or "Senatori").
    
    Returns:
        An HTML string representing the members table or a placeholder message if no records are available.
    """

    if not records:
        return f'<div class="section"><h2>{label}</h2><p style="color:#888">Date indisponibile.</p></div>'

    rows = ""
    for i, r in enumerate(records, 1):
        rows += (
            f"<tr><td>{i}</td><td>{r.name}</td>"
            f"<td>{r.electoral_district_number or '—'}</td>"
            f"<td>{r.electoral_district_name or '—'}</td>"
            f"<td>{r.political_party or '—'}</td></tr>"
        )

    return f"""
    <div class="section">
    <h2>👥 Lista {label} ({len(records)} total)</h2>
    <table>
        <thead>
        <tr>
            <th>#</th><th>Nume</th><th>Nr. Circumscripție</th>
            <th>Circumscripție</th><th>Partid</th>
        </tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    </div>"""


# Helpers for rendering HTML sections

def _format_summary(text: str) -> str:
    """
    Format the summary text by splitting it into paragraphs and wrapping them in <p> tags for HTML rendering.

    Args:
        text: The raw summary text to format.

    Returns:
        A formatted HTML string with paragraphs.
    """
    
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    return "".join(f'<p style="margin-bottom:10px;">{p}</p>' for p in paragraphs)


def _items_to_html(items: list[str]) -> str:
    """
    Convert a list of strings into an HTML unordered list.

    Args:
        items: List of strings to render.

    Returns:
        HTML string representing the list or a placeholder if empty.
    """

    if not items:
        return '<p style="color:#64748b; margin:6px 0;">Nu există date clare.</p>'

    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"
