import string


PRESETS = {
    "digits": string.digits,
    "lowercase": string.ascii_lowercase,
    "uppercase": string.ascii_uppercase,
    "alpha": string.ascii_lowercase + string.ascii_uppercase,
    "alnum": (
        string.ascii_lowercase
        + string.ascii_uppercase
        + string.digits
    ),
    "symbols": string.punctuation,
}


def get_preset(name: str) -> str:
    """
    Return the charset associated with a preset.
    """

    normalized = name.strip().lower()

    if normalized not in PRESETS:
        available = ", ".join(PRESETS.keys())

        raise ValueError(
            f"Preset desconocido: {name}. "
            f"Disponibles: {available}"
        )

    return PRESETS[normalized]


def list_presets() -> dict:
    """
    Return all available presets.
    """

    return PRESETS.copy()
