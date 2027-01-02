"""Shared layout of every e-mail (CORE-04): header with the logo, body blocks, footer.
Builds the HTML and the plain-text version together. Blocks hold plain text only:
everything is escaped here, no module writes HTML."""

import html
from dataclasses import dataclass
from functools import lru_cache

from src.core.config import get_settings
from src.core.email.message import EmailMessage

BRAND_COLOR = "#d40505"  # logo red (frontend --rs-brand)
TEXT_COLOR = "#0f172a"  # --rs-text
MUTED_COLOR = "#64748b"  # --rs-text-muted
BORDER_COLOR = "#e2e8f0"  # --rs-border
PAGE_COLOR = "#f1f5f9"
FOOTER_COLOR = "#f8fafc"
HIGHLIGHT_BACKGROUND = "#fef2f2"
FONT_STACK = "Arial,Helvetica,sans-serif"
LOGO_WIDTH = 166  # px on screen; the PNG is 2x (frontend/public/email/logo.png)

FOOTER_TAGLINE = "RistoApp — gestão de estoque e CMV para restaurantes."
FOOTER_NO_REPLY = "Este é um e-mail automático. Não responda."
BUTTON_FALLBACK = "Se o botão não funcionar, copie este endereço e cole no navegador:"


@dataclass(frozen=True, slots=True)
class Paragraph:
    text: str
    muted: bool = False


@dataclass(frozen=True, slots=True)
class Highlight:
    """A short value shown large and centered (a code). On its own line in the text version."""

    text: str


@dataclass(frozen=True, slots=True)
class Button:
    """A link shown as a button. The address also goes below it in plain text, for mail
    clients that drop the style, and alone on its own line in the text version."""

    label: str
    url: str

    def __post_init__(self) -> None:
        if not self.url.lower().startswith(("http://", "https://")):
            # Never repeat the address: it may carry a token
            raise ValueError("Button url must start with http:// or https://.")


EmailBlock = Paragraph | Highlight | Button


@dataclass(frozen=True, slots=True)
class EmailBrand:
    reply_to: str | None
    logo_url: str | None


@lru_cache
def get_email_brand() -> EmailBrand:
    settings = get_settings()
    return EmailBrand(reply_to=settings.EMAIL_REPLY_TO, logo_url=settings.EMAIL_LOGO_URL)


def app_url(path: str, *, fragment: str | None = None) -> str:
    """Absolute address of a screen. A secret goes only in the fragment: browsers never send
    it to a server (auth ADR-001). `path` starts with "/"."""
    url = f"{get_settings().APP_BASE_URL}{path}"
    return url if fragment is None else f"{url}#{fragment}"


def compose_email(
    *,
    to: str,
    subject: str,
    preheader: str,
    blocks: list[EmailBlock],
    brand: EmailBrand | None = None,
) -> EmailMessage:
    """`preheader`: the line inbox lists show next to the subject. Like the subject, it is
    shown on a locked phone: never put a code or a secret in it (auth agreement L11)."""
    brand = brand or get_email_brand()
    footer = _footer_lines(brand)
    return EmailMessage(
        to=to,
        subject=subject,
        text=_text(blocks, footer),
        html=_html(subject, preheader, blocks, footer, brand),
        reply_to=brand.reply_to,
    )


def _footer_lines(brand: EmailBrand) -> list[str]:
    if brand.reply_to is None:
        return [FOOTER_NO_REPLY, FOOTER_TAGLINE]
    return [f"Precisa de ajuda? Responda este e-mail ou escreva para {brand.reply_to}.", FOOTER_TAGLINE]


def _text(blocks: list[EmailBlock], footer: list[str]) -> str:
    # The preheader stays out: the text starts with the content, and the auth tests find
    # the code as the first six-digit sequence
    body = "\n\n".join(_block_text(block) for block in blocks)
    return f"{body}\n\n--\n" + "\n".join(footer)


def _block_text(block: EmailBlock) -> str:
    match block:
        case Button(label=label, url=url):
            return f"{label}:\n{url}"
        case Highlight(text=text) | Paragraph(text=text):
            return text


def _escape(value: str) -> str:
    return html.escape(value, quote=True)


def _block_html(block: EmailBlock) -> str:
    match block:
        case Button(label=label, url=url):
            return (
                '<p style="margin:0 0 16px;text-align:center;">'
                f'<a href="{_escape(url)}" style="display:inline-block;padding:14px 28px;'
                f"background-color:{BRAND_COLOR};border-radius:8px;color:#ffffff;"
                f'font-size:16px;font-weight:700;text-decoration:none;">{_escape(label)}</a></p>'
                f'<p style="margin:0 0 16px;font-size:14px;line-height:20px;color:{MUTED_COLOR};">'
                f"{BUTTON_FALLBACK}<br>"
                f'<span style="word-break:break-all;">{_escape(url)}</span></p>'
            )
        case Highlight(text=text):
            return (
                '<p style="margin:0 0 16px;text-align:center;">'
                '<span style="display:inline-block;padding:12px 24px;'
                f"background-color:{HIGHLIGHT_BACKGROUND};border-radius:8px;"
                "font-size:32px;line-height:40px;font-weight:700;letter-spacing:8px;"
                f'color:{BRAND_COLOR};">{_escape(text)}</span></p>'
            )
        case Paragraph(text=text, muted=True):
            return (
                f'<p style="margin:0 0 16px;font-size:14px;line-height:20px;color:{MUTED_COLOR};">'
                f"{_escape(text)}</p>"
            )
        case Paragraph(text=text):
            return f'<p style="margin:0 0 16px;">{_escape(text)}</p>'


def _header_html(brand: EmailBrand) -> str:
    if brand.logo_url is not None:
        return (
            f'<img src="{_escape(brand.logo_url)}" width="{LOGO_WIDTH}" alt="RistoApp" '
            'style="display:block;border:0;">'
        )
    # Never a broken image: without the logo URL the name is plain text
    return (
        f'<span style="font-family:{FONT_STACK};font-size:22px;line-height:28px;'
        f'font-weight:700;color:{BRAND_COLOR};">RistoApp</span>'
    )


def _html(
    subject: str, preheader: str, blocks: list[EmailBlock], footer: list[str], brand: EmailBrand
) -> str:
    # Tables and inline CSS: Gmail and Outlook drop external <style> and flexbox
    body = "".join(_block_html(block) for block in blocks)
    footer_html = "<br>".join(_escape(line) for line in footer)
    return (
        "<!DOCTYPE html>"
        '<html lang="pt-BR">'
        "<head>"
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="light">'
        '<meta name="supported-color-schemes" content="light">'
        f"<title>{_escape(subject)}</title>"
        "</head>"
        f'<body style="margin:0;padding:0;background-color:{PAGE_COLOR};">'
        f'<div style="display:none;max-height:0;overflow:hidden;">{_escape(preheader)}</div>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="background-color:{PAGE_COLOR};">'
        '<tr><td align="center" style="padding:32px 16px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f"style=\"max-width:600px;background-color:#ffffff;border:1px solid {BORDER_COLOR};"
        'border-radius:12px;border-collapse:separate;">'
        f'<tr><td style="padding:24px 32px;border-bottom:4px solid {BRAND_COLOR};">'
        f"{_header_html(brand)}</td></tr>"
        f'<tr><td style="padding:32px;font-family:{FONT_STACK};font-size:16px;line-height:24px;'
        f'color:{TEXT_COLOR};">{body}</td></tr>'
        f'<tr><td style="padding:20px 32px;background-color:{FOOTER_COLOR};'
        f"border-top:1px solid {BORDER_COLOR};border-radius:0 0 12px 12px;"
        f'font-family:{FONT_STACK};font-size:12px;line-height:18px;color:{MUTED_COLOR};">'
        f"{footer_html}</td></tr>"
        "</table>"
        "</td></tr>"
        "</table>"
        "</body>"
        "</html>"
    )
