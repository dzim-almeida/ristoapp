"""The cash register product code (sales decision 20)."""


def normalize_product_code(code: str) -> str:
    """The link key: no spaces, no leading zeros, uppercase. "001577" -> "1577", "394o" -> "394O",
    "000" -> "0". Empty stays empty (the row is skipped as MISSING_CODE)."""
    text = "".join(code.split()).upper()
    stripped = text.lstrip("0")
    return stripped or ("0" if text else "")
