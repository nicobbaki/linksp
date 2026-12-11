#!/usr/bin/env python3
"""Append completed GitHub Issue Form submissions to list.txt."""

from __future__ import annotations

import os
import re
import sys
from urllib.parse import urlsplit


# Keep this mapping explicit: these are the exact category identifiers
# accepted by list.txt, paired with the labels shown in the Issue Form.
CATEGORY_MAP = {
    "Generic": "generic",
    "Brazilian / Latino": "brlat",
    "Black": "black",
    "White": "white",
    "Interracial": "inter",
    "Exhibitionism": "exhib",
    "Self suck": "selfsuck",
    "Furry": "furry",
    "YAOI / Gay Hentai": "yaoi",
    "Asian": "asian",
    "Femboy": "femboy",
}

LIST_PATH = "list.txt"
FIELD_HEADINGS = {
    "Credit": "credit",
    "Post/media Link": "url",
    "Media categories": "category",
}
ENTRY_RE = re.compile(r"^\[([^\]]+)\]\s*\|\s*(https?://\S+)\s*\|\s*(.*)$")


def parse_issue_body(body: str) -> dict[str, str]:
    """Parse the Markdown body emitted by the current GitHub Issue Form."""
    values: dict[str, list[str]] = {}
    current_field: str | None = None

    for line in body.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        heading = re.fullmatch(r"###\s+(.+?)\s*", line)
        if heading:
            label = heading.group(1)
            current_field = FIELD_HEADINGS.get(label)
            if current_field:
                if current_field in values:
                    raise ValueError(f"Campo duplicado no formulário: {label}")
                values[current_field] = []
            continue

        if current_field:
            values[current_field].append(line)

    parsed = {
        key: "\n".join(lines).strip()
        for key, lines in values.items()
    }
    for required in ("url", "category"):
        if not parsed.get(required):
            raise ValueError(f"Campo obrigatório ausente: {required}")

    # These inputs are intentionally single-line. This keeps the list format
    # unambiguous and prevents multiline values from changing its structure.
    for key, value in parsed.items():
        if "\n" in value:
            raise ValueError(f"O campo {key} deve conter apenas uma linha.")
        if "|" in value:
            raise ValueError(f"O caractere '|' não é permitido no campo {key}.")

    if parsed["category"] not in CATEGORY_MAP:
        raise ValueError(f"Categoria desconhecida: {parsed['category']}")

    url = parsed["url"]
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError("A URL deve ser absoluta e usar http ou https.")
    if any(ch.isspace() for ch in url):
        raise ValueError("A URL não pode conter espaços.")

    credit = parsed.get("credit", "").strip()
    # GitHub Issue Forms render an unanswered optional field as "*No response*".
    # Store a stable, meaningful fallback instead of copying that UI placeholder.
    if not credit or credit.strip("*_ ").casefold() == "no response":
        credit = "Unknown"

    return {
        "category": CATEGORY_MAP[parsed["category"]],
        "url": url,
        "credit": credit,
    }


def validate_comment_blocks(lines: list[str]) -> None:
    """Reject malformed or nested BEGIN COMMENT / END COMMENT blocks."""
    inside = False
    for number, line in enumerate(lines, start=1):
        marker = line.strip()
        if marker == "BEGIN COMMENT":
            if inside:
                raise ValueError(f"Bloco BEGIN COMMENT aninhado na linha {number}.")
            inside = True
        elif marker == "END COMMENT":
            if not inside:
                raise ValueError(f"END COMMENT sem BEGIN COMMENT na linha {number}.")
            inside = False
    if inside:
        raise ValueError("Bloco BEGIN COMMENT sem END COMMENT.")


def existing_urls(lines: list[str]) -> set[str]:
    """Read entry URLs while ignoring comments and comment blocks."""
    urls: set[str] = set()
    inside_comment = False

    for line in lines:
        marker = line.strip()
        if marker == "BEGIN COMMENT":
            inside_comment = True
            continue
        if marker == "END COMMENT":
            inside_comment = False
            continue
        if inside_comment or marker.startswith("#") or not marker:
            continue

        match = ENTRY_RE.fullmatch(line.strip())
        if match:
            urls.add(match.group(2))

    return urls


def append_entry(path: str, entry: dict[str, str]) -> bool:
    try:
        original = open(path, "r", encoding="utf-8").read()
    except FileNotFoundError:
        original = ""

    lines = original.splitlines()
    validate_comment_blocks(lines)

    if entry["url"] in existing_urls(lines):
        print("URL já cadastrada; nenhuma alteração necessária.")
        return False

    # Append after the entire existing file, preserving all comments and
    # comment blocks byte-for-byte except for a missing final newline.
    if original and not original.endswith("\n"):
        original += "\n"

    line = f'[{entry["category"]}] | {entry["url"]} | {entry["credit"]}'
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(original + line + "\n")

    print(f"Entrada adicionada para a issue #{os.getenv('ISSUE_NUMBER', '?')}.")
    return True


def main() -> int:
    body = os.environ.get("ISSUE_BODY", "")
    if not body:
        print("ISSUE_BODY está vazio.", file=sys.stderr)
        return 1

    try:
        entry = parse_issue_body(body)
        append_entry(LIST_PATH, entry)
    except (OSError, ValueError) as error:
        print(f"Erro ao processar submissão: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
