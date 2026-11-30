"""
M21.2 Notification Service — Email & Slack (V-65).

Email notifications via smtplib (stdlib) and Slack webhook via httpx.
Daily/weekly digest formatting. All external calls are optional
and fail gracefully with logging.

v2_modules_spec.md §21.2.
"""
from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, List, Optional, Sequence

from contracts.v2_schemas import AlertEventSchema

logger = logging.getLogger(__name__)


class EmailNotifier:
    """
    Sends email notifications via SMTP.
    Configured from environment/config; no-ops when unconfigured.
    """

    def __init__(
        self,
        smtp_host: str = "",
        smtp_port: int = 587,
        smtp_user: str = "",
        smtp_password: str = "",
        from_address: str = "",
        use_tls: bool = True,
    ) -> None:
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_address = from_address or smtp_user
        self.use_tls = use_tls
        self._configured = bool(smtp_host and smtp_user)

    @property
    def is_configured(self) -> bool:
        """Check if email is properly configured."""
        return self._configured

    def send(
        self,
        to_addresses: Sequence[str],
        subject: str,
        body_html: str,
        body_text: str = "",
    ) -> bool:
        """
        Send an email. Returns True on success, False on failure.
        Fails gracefully (logs error, no exception) when unconfigured.
        """
        if not self._configured:
            logger.warning("EmailNotifier not configured; skipping send.")
            return False

        if not to_addresses:
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.from_address
            msg["To"] = ", ".join(to_addresses)

            if body_text:
                msg.attach(MIMEText(body_text, "plain"))
            msg.attach(MIMEText(body_html, "html"))

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.from_address, list(to_addresses), msg.as_string())

            logger.info("Email sent to %s: %s", to_addresses, subject)
            return True
        except Exception as exc:
            logger.error("Failed to send email: %s", exc)
            return False


class SlackNotifier:
    """
    Sends Slack webhook notifications via httpx.
    Fails gracefully when webhook URL is not configured.
    """

    def __init__(self, webhook_url: str = "") -> None:
        self.webhook_url = webhook_url
        self._configured = bool(webhook_url)

    @property
    def is_configured(self) -> bool:
        """Check if Slack webhook is configured."""
        return self._configured

    def send(
        self,
        text: str,
        channel: str = "",
        username: str = "Bug Slayers SEO Bot",
        icon_emoji: str = ":mag:",
    ) -> bool:
        """
        Post a message to Slack via webhook.
        Returns True on success, False on failure.
        """
        if not self._configured:
            logger.warning("SlackNotifier not configured; skipping send.")
            return False

        try:
            import httpx

            payload: Dict = {"text": text, "username": username, "icon_emoji": icon_emoji}
            if channel:
                payload["channel"] = channel

            resp = httpx.post(self.webhook_url, json=payload, timeout=10.0)
            success = resp.status_code == 200
            if success:
                logger.info("Slack message sent.")
            else:
                logger.warning("Slack webhook returned %d: %s", resp.status_code, resp.text)
            return success
        except Exception as exc:
            logger.error("Failed to send Slack message: %s", exc)
            return False


class DigestFormatter:
    """
    Formats alerts and metrics into daily/weekly digest content
    for email and Slack notifications.
    """

    @staticmethod
    def format_alert_digest(
        alerts: Sequence[AlertEventSchema],
        format_type: str = "html",
    ) -> str:
        """
        Format a list of alerts into a digest string.

        Parameters
        ----------
        alerts : alert events to include
        format_type : "html" for email, "text" for Slack/plain

        Returns
        -------
        Formatted digest string.
        """
        if not alerts:
            if format_type == "html":
                return "<p>No alerts this period. All metrics within normal range. ✅</p>"
            return "No alerts this period. All metrics within normal range. ✅"

        lines: List[str] = []

        if format_type == "html":
            lines.append("<h2>🚨 SEO Audit Alert Digest</h2>")
            lines.append("<table border='1' cellpadding='4' cellspacing='0'>")
            lines.append(
                "<tr><th>Metric</th><th>Delta</th><th>Detector</th>"
                "<th>Summary</th></tr>"
            )
            for alert in alerts:
                lines.append(
                    f"<tr><td>{alert.metric_name}</td>"
                    f"<td>{alert.delta_points:+.1f}</td>"
                    f"<td>{alert.detector_agreed}</td>"
                    f"<td>{alert.likely_cause_summary}</td></tr>"
                )
            lines.append("</table>")
        else:
            lines.append("🚨 *SEO Audit Alert Digest*")
            for alert in alerts:
                lines.append(
                    f"• *{alert.metric_name}*: {alert.delta_points:+.1f} pts "
                    f"({alert.detector_agreed}) — {alert.likely_cause_summary}"
                )

        return "\n".join(lines)

    @staticmethod
    def format_weekly_summary(
        target_url: str,
        metrics: Dict[str, float],
        alerts_count: int,
    ) -> str:
        """Format a weekly summary for Slack."""
        lines = [
            f"📊 *Weekly SEO Summary for {target_url}*",
            "",
        ]
        for name, value in metrics.items():
            lines.append(f"  • {name}: {value:.1f}")
        lines.append("")
        if alerts_count > 0:
            lines.append(f"⚠️ {alerts_count} alert(s) triggered this week.")
        else:
            lines.append("✅ No alerts this week.")
        return "\n".join(lines)

