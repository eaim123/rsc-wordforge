from itertools import product
from pathlib import Path

from rscwordforge.core.generator import human_size


LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
UPPERCASE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/"

PATTERN_MAP = {
    "@": LOWERCASE,
    ",": UPPERCASE,
    "%": DIGITS,
    "^": SYMBOLS,
}


def analyze_pattern(template: str) -> dict:
    if not template:
        raise ValueError(
            "El patrón no puede estar vacío."
        )

    positions = []
    variable_positions = 0
    combinations = 1

    for char in template:
        if char in PATTERN_MAP:
            charset = PATTERN_MAP[char]

            positions.append(
                {
                    "type": "variable",
                    "symbol": char,
                    "charset": charset,
                }
            )

            variable_positions += 1
            combinations *= len(charset)

        else:
            positions.append(
                {
                    "type": "literal",
                    "value": char,
                }
            )

    line_length = len(template)

    estimated_size = (
        combinations * (line_length + 1)
    )

    return {
        "template": template,
        "positions": positions,
        "variable_positions": variable_positions,
        "combinations": combinations,
        "estimated_size": estimated_size,
        "estimated_size_human": human_size(
            estimated_size
        ),
    }


def generate_pattern_wordlist(
    template: str,
    output: str,
) -> dict:
    analysis = analyze_pattern(template)

    output_path = (
        Path(output)
        .expanduser()
        .resolve()
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    variable_charsets = []

    for position in analysis["positions"]:
        if position["type"] == "variable":
            variable_charsets.append(
                position["charset"]
            )

    written = 0

    with output_path.open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file:

        if not variable_charsets:
            file.write(template + "\n")
            written = 1

        else:
            for values in product(
                *variable_charsets
            ):
                value_index = 0
                result = []

                for position in analysis["positions"]:
                    if position["type"] == "literal":
                        result.append(
                            position["value"]
                        )
                    else:
                        result.append(
                            values[value_index]
                        )
                        value_index += 1

                file.write(
                    "".join(result) + "\n"
                )

                written += 1

    return {
        **analysis,
        "output": str(output_path),
        "written": written,
        "file_size": output_path.stat().st_size,
    }
