from pathlib import Path
from itertools import product


# Límite preventivo por defecto:
# 500 MB estimados
DEFAULT_SAFE_LIMIT_BYTES = 500 * 1024 * 1024


def validate_parameters(
    minimum: int,
    maximum: int,
    charset: str,
) -> None:

    if minimum < 1:
        raise ValueError(
            "La longitud mínima debe ser mayor que 0."
        )

    if maximum < minimum:
        raise ValueError(
            "La longitud máxima no puede ser menor que la mínima."
        )

    if not charset:
        raise ValueError(
            "El conjunto de caracteres no puede estar vacío."
        )

    if len(set(charset)) != len(charset):
        raise ValueError(
            "El conjunto de caracteres contiene caracteres duplicados."
        )


def estimate_combinations(
    minimum: int,
    maximum: int,
    charset: str,
) -> int:

    validate_parameters(
        minimum,
        maximum,
        charset,
    )

    size = len(charset)

    return sum(
        size ** length
        for length in range(
            minimum,
            maximum + 1,
        )
    )


def estimate_size_bytes(
    minimum: int,
    maximum: int,
    charset: str,
) -> int:

    validate_parameters(
        minimum,
        maximum,
        charset,
    )

    charset_size = len(charset)

    return sum(
        (charset_size ** length) * (length + 1)
        for length in range(
            minimum,
            maximum + 1,
        )
    )


def human_size(size: int) -> str:

    units = [
        "B",
        "KB",
        "MB",
        "GB",
        "TB",
        "PB",
    ]

    value = float(size)

    for unit in units:

        if value < 1024 or unit == units[-1]:
            return f"{value:,.2f} {unit}"

        value /= 1024

    return f"{size:,} B"


def generate_wordlist(
    minimum: int,
    maximum: int,
    charset: str,
    output: str,
) -> dict:

    total = estimate_combinations(
        minimum,
        maximum,
        charset,
    )

    estimated_size = estimate_size_bytes(
        minimum,
        maximum,
        charset,
    )

    output_path = (
        Path(output)
        .expanduser()
        .resolve()
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    written = 0

    with output_path.open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file:

        for length in range(
            minimum,
            maximum + 1,
        ):

            for chars in product(
                charset,
                repeat=length,
            ):

                file.write(
                    "".join(chars)
                )

                file.write("\n")

                written += 1

    return {
        "output": str(output_path),
        "combinations": total,
        "written": written,
        "minimum": minimum,
        "maximum": maximum,
        "charset": charset,
        "charset_size": len(charset),
        "estimated_size": estimated_size,
        "file_size": output_path.stat().st_size,
    }
