"""CORE-04: shared e-mail layout (header with the logo, body blocks, footer, preheader)."""

import re

import pytest

from src.core.config import get_settings
from src.core.email.layout import (
    BRAND_COLOR,
    MUTED_COLOR,
    EmailBrand,
    Highlight,
    Paragraph,
    compose_email,
    get_email_brand,
)
from src.core.email import Button, app_url

RECIPIENT = "helena@restaurante-exemplo.com"
SUBJECT = "Código para redefinir sua senha — RistoApp"
PREHEADER = "Use o código para criar uma nova senha. Ele vale por 15 minutos."
SUPPORT = "suporte@exemplo.com"
LOGO = "https://app.exemplo.com/email/logo.png"

NO_BRAND = EmailBrand(reply_to=None, logo_url=None)
FULL_BRAND = EmailBrand(reply_to=SUPPORT, logo_url=LOGO)

FOOTER_TAGLINE = "RistoApp — gestão de estoque e CMV para restaurantes."
FOOTER_NO_REPLY = "Este é um e-mail automático. Não responda."
FOOTER_REPLY = f"Precisa de ajuda? Responda este e-mail ou escreva para {SUPPORT}."


def _compose(blocks, *, brand=NO_BRAND, subject=SUBJECT, preheader=PREHEADER):
    return compose_email(to=RECIPIENT, subject=subject, preheader=preheader, blocks=blocks, brand=brand)


def test_text_has_the_blocks_separated_by_a_blank_line_then_the_footer():
    """CORE-04 · case 01."""
    message = _compose([Paragraph("Olá, Helena."), Paragraph("Segundo parágrafo.")])

    assert message.text == (
        f"Olá, Helena.\n\nSegundo parágrafo.\n\n--\n{FOOTER_NO_REPLY}\n{FOOTER_TAGLINE}"
    )
    assert message.to == RECIPIENT
    assert message.subject == SUBJECT


def test_preheader_is_in_the_hidden_div_of_the_html_but_not_in_the_text():
    """CORE-04 · case 02."""
    message = _compose([Paragraph("Olá.")])

    assert message.html is not None
    hidden = re.search(r'<div style="display:none;[^"]*">([^<]*)</div>', message.html)
    assert hidden is not None
    assert hidden.group(1) == PREHEADER
    assert PREHEADER not in message.text


def test_highlight_is_on_its_own_line_in_the_text_and_large_in_the_html():
    """CORE-04 · case 03."""
    message = _compose([Paragraph("Use este código:"), Highlight("482913"), Paragraph("Depois.")])

    assert "\n\n482913\n\n" in message.text
    assert message.html is not None
    span = re.search(r'<span style="([^"]*)">482913</span>', message.html)
    assert span is not None
    assert "font-size:32px" in span.group(1)
    assert f"color:{BRAND_COLOR}" in span.group(1)


def test_muted_paragraph_uses_the_muted_color():
    """CORE-04 · case 04."""
    message = _compose([Paragraph("Normal."), Paragraph("Discreto.", muted=True)])

    assert message.html is not None
    muted = re.search(r'<p style="([^"]*)">Discreto\.</p>', message.html)
    normal = re.search(r'<p style="([^"]*)">Normal\.</p>', message.html)
    assert muted is not None and normal is not None
    assert f"color:{MUTED_COLOR}" in muted.group(1)
    assert MUTED_COLOR not in normal.group(1)


def test_block_text_is_escaped_in_the_html_and_plain_in_the_text():
    """CORE-04 · case 05."""
    message = _compose([Paragraph("<script>alert(1)</script>"), Highlight("<b>1</b>")])

    assert message.html is not None
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in message.html
    assert "<script>" not in message.html
    assert "&lt;b&gt;1&lt;/b&gt;" in message.html
    assert "<script>alert(1)</script>" in message.text


def test_subject_and_preheader_are_escaped_in_the_html():
    """CORE-04 · case 06."""
    message = _compose([Paragraph("Olá.")], subject="Assunto <b>forte</b>", preheader="Prévia <b>forte</b>")

    assert message.html is not None
    assert "<title>Assunto &lt;b&gt;forte&lt;/b&gt;</title>" in message.html
    assert "Prévia &lt;b&gt;forte&lt;/b&gt;</div>" in message.html
    assert "<b>" not in message.html


def test_reply_to_brand_points_the_footer_to_the_support_mailbox():
    """CORE-04 · case 07."""
    message = _compose([Paragraph("Olá.")], brand=EmailBrand(reply_to=SUPPORT, logo_url=None))

    assert message.text.endswith(f"--\n{FOOTER_REPLY}\n{FOOTER_TAGLINE}")
    assert message.html is not None
    assert FOOTER_REPLY in message.html
    assert FOOTER_NO_REPLY not in message.html
    assert message.reply_to == SUPPORT


def test_brand_without_reply_to_says_do_not_reply():
    """CORE-04 · case 08."""
    message = _compose([Paragraph("Olá.")])

    assert FOOTER_NO_REPLY in message.text
    assert message.html is not None
    assert FOOTER_NO_REPLY in message.html
    assert "Precisa de ajuda?" not in message.html
    assert message.reply_to is None


def test_reply_to_with_markup_in_the_display_name_is_escaped():
    """CORE-04 · case 09."""
    reply_to = '"Suporte <x>" <suporte@exemplo.com>'
    message = _compose([Paragraph("Olá.")], brand=EmailBrand(reply_to=reply_to, logo_url=None))

    assert message.html is not None
    assert "&quot;Suporte &lt;x&gt;&quot; &lt;suporte@exemplo.com&gt;" in message.html
    assert "<x>" not in message.html
    assert message.reply_to == reply_to


def test_logo_url_shows_the_logo_image_in_the_header():
    """CORE-04 · case 10."""
    message = _compose([Paragraph("Olá.")], brand=FULL_BRAND)

    assert message.html is not None
    img = re.search(r"<img [^>]*>", message.html)
    assert img is not None
    assert f'src="{LOGO}"' in img.group(0)
    assert 'width="166"' in img.group(0)
    assert 'alt="RistoApp"' in img.group(0)


def test_without_logo_url_the_header_shows_the_name_as_text():
    """CORE-04 · case 11."""
    message = _compose([Paragraph("Olá.")])

    assert message.html is not None
    assert "<img" not in message.html
    header = re.search(r'<td style="[^"]*border-bottom:4px solid [^"]*">(.*?)</td>', message.html, re.DOTALL)
    assert header is not None
    assert "RistoApp" in header.group(1)
    assert "font-size:22px" in header.group(1)
    assert BRAND_COLOR in header.group(1)


def test_logo_url_with_quotes_is_escaped_in_the_src_attribute():
    """CORE-04 · case 12."""
    logo = 'https://app.exemplo.com/logo.png" onerror="alert(1)'
    message = _compose([Paragraph("Olá.")], brand=EmailBrand(reply_to=None, logo_url=logo))

    assert message.html is not None
    assert 'src="https://app.exemplo.com/logo.png&quot; onerror=&quot;alert(1)"' in message.html
    assert 'onerror="' not in message.html


def test_html_is_a_full_document_with_language_charset_and_color_scheme():
    """CORE-04 · case 13."""
    message = _compose([Paragraph("Olá.")])

    assert message.html is not None
    assert message.html.startswith("<!DOCTYPE html>")
    assert '<html lang="pt-BR">' in message.html
    assert '<meta charset="utf-8">' in message.html
    assert '<meta name="color-scheme" content="light">' in message.html
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in message.html


@pytest.mark.parametrize("brand", [NO_BRAND, FULL_BRAND])
def test_the_code_is_the_only_six_digit_sequence_in_the_text(brand):
    """CORE-04 · case 14 (the auth tests find the code with this pattern)."""
    message = _compose(
        [Paragraph("Olá, Helena."), Highlight("482913"), Paragraph("Ele vale por 15 minutos.")], brand=brand
    )

    assert re.findall(r"\b(\d{6})\b", message.text) == ["482913"]


@pytest.fixture
def fresh_brand():
    get_settings.cache_clear()
    get_email_brand.cache_clear()
    yield
    get_settings.cache_clear()
    get_email_brand.cache_clear()


def test_without_brand_the_settings_are_used(fresh_brand):
    """CORE-04 · case 15 (test settings: no reply-to, no logo)."""
    assert get_email_brand() == EmailBrand(reply_to=None, logo_url=None)

    message = compose_email(to=RECIPIENT, subject=SUBJECT, preheader=PREHEADER, blocks=[Paragraph("Olá.")])

    assert message.reply_to is None
    assert message.html is not None
    assert "<img" not in message.html
    assert FOOTER_NO_REPLY in message.text


def test_app_url_joins_the_public_address_the_path_and_the_fragment(fresh_brand):
    """CORE-06 · case 11 (test settings: http://localhost:5173)."""
    assert app_url("/definir-senha", fragment="token=abc") == (
        "http://localhost:5173/definir-senha#token=abc"
    )
    assert app_url("/definir-senha") == "http://localhost:5173/definir-senha"


LINK = "http://localhost:5173/definir-senha#token=abc"
FALLBACK = "Se o botão não funcionar, copie este endereço e cole no navegador:"


def test_button_is_a_link_with_the_label_and_the_address_below_in_plain_text():
    """CORE-06 · case 07."""
    message = _compose([Button("Definir senha", LINK)])

    assert message.html is not None
    anchor = re.search(r'<a href="([^"]*)" style="([^"]*)">Definir senha</a>', message.html)
    assert anchor is not None
    assert anchor.group(1) == LINK
    for declaration in (
        f"background-color:{BRAND_COLOR}",
        "color:#ffffff",
        "font-size:16px",
        "font-weight:700",
        "padding:14px 28px",
        "border-radius:8px",
        "text-decoration:none",
    ):
        assert declaration in anchor.group(2)
    fallback = re.search(
        rf'<p style="([^"]*)">{FALLBACK}<br><span style="([^"]*)">([^<]*)</span></p>', message.html
    )
    assert fallback is not None
    assert f"color:{MUTED_COLOR}" in fallback.group(1)
    assert "word-break:break-all" in fallback.group(2)
    assert fallback.group(3) == LINK


def test_button_address_is_alone_on_its_line_in_the_text():
    """CORE-06 · case 08."""
    message = _compose([Paragraph("Olá."), Button("Definir senha", LINK), Paragraph("Depois.")])

    assert f"\n\nDefinir senha:\n{LINK}\n\n" in message.text
    assert LINK in message.text.splitlines()


def test_button_label_and_address_are_escaped_in_the_html():
    """CORE-06 · case 09."""
    url = 'https://app.exemplo.com/x?a=1&b="<c>'
    message = _compose([Button('Abrir "<agora>" & já', url)])

    escaped_url = "https://app.exemplo.com/x?a=1&amp;b=&quot;&lt;c&gt;"
    assert message.html is not None
    assert f'href="{escaped_url}"' in message.html
    assert ">Abrir &quot;&lt;agora&gt;&quot; &amp; já</a>" in message.html
    assert f">{escaped_url}</span>" in message.html
    assert url in message.text.splitlines()


@pytest.mark.parametrize("url", ["http://app.exemplo.com/x", "HTTPS://app.exemplo.com/x"])
def test_button_accepts_web_addresses(url):
    """CORE-06 · case 10 (complement: the scheme is case-insensitive)."""
    assert Button("Abrir", url).url == url


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert('segredo')",
        "data:text/html,segredo",
        "//app.exemplo.com/segredo",
        "/definir-senha#token=segredo",
        " https://app.exemplo.com/segredo",
    ],
)
def test_button_rejects_other_addresses_without_repeating_them(url):
    """CORE-06 · case 10 (the address may carry a token: never in the message)."""
    with pytest.raises(ValueError) as error:
        Button("Abrir", url)

    assert str(error.value) == "Button url must start with http:// or https://."
    assert "segredo" not in repr(error.value)
