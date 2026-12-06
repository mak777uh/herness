"""oracle_anchor — точная модель проверки опоры на Python.

Повторяет правила `claim_anchor` из `core-rs/src/loopmod.rs`:
  - токен конкретный, если есть цифра/разделитель и длина ≥ 3, ИЛИ это число словом;
  - число словом сравнивается как цифра («Три» = «3»);
  - опора есть, если токен ответа найден в последнем результате.

Нужна, чтобы мерить ошибки проверки без прогона в комнате.

    python bin/oracle_anchor.py "3" "## Три теоремы"
"""

from __future__ import annotations

import re
import sys

NUMBER_WORDS = {
    "один": "1", "одна": "1", "одно": "1",
    "два": "2", "две": "2", "три": "3", "четыре": "4", "пять": "5",
    "шесть": "6", "семь": "7", "восемь": "8", "девять": "9", "десять": "10",
    "одиннадцать": "11", "двенадцать": "12", "тринадцать": "13",
    "четырнадцать": "14", "пятнадцать": "15",
    "двадцать": "20", "тридцать": "30", "сорок": "40", "пятьдесят": "50", "сто": "100",
}


def number_word(token: str) -> str | None:
    return NUMBER_WORDS.get(token.lower())


def normalize_token(token: str) -> str:
    digit = number_word(token)
    return digit if digit else token


def looks_specific(token: str) -> bool:
    if number_word(token) is not None:
        return True
    # Чистое число — конкретный токен независимо от длины: ответ «3» на вопрос
    # «сколько теорем» не должен отбрасываться порогом в три знака.
    if token.isdigit():
        return True
    return len(token) >= 3 and any(
        c.isdigit() or c in "/._-" for c in token
    )


def tokens(text: str) -> list[str]:
    out = []
    for part in re.split(r"[^\w/._-]+", text, flags=re.UNICODE):
        if not part or not looks_specific(part):
            continue
        out.append(part)
        if "." in part:
            stem = part.split(".", 1)[0]
            if looks_specific(stem):
                out.append(stem)
    return out


def anchor(answer: str, results: list[str]) -> str | None:
    """Опора ответа во ВСЕХ результатах прогона. None — опоры нет.

    Исправлено по замеру на 199 случаях: поиск только в последнем результате давал
    77 % ложных отказов, когда агент читал несколько файлов и отвечал по первому.
    """
    if not results:
        return None
    haystack: list[str] = []
    for text in results:
        haystack.extend(tokens(text))
    haystack_norm = [normalize_token(t) for t in haystack]
    for token in tokens(answer):
        if token in haystack or normalize_token(token) in haystack_norm:
            return token
    for token in tokens(answer):
        # Вхождение в обе стороны: «ADR-0001» и «ADR-0001-test.md» — одно имя файла.
        if any(len(c) >= 4 and (c in token or token in c) for c in haystack):
            return token
    return None


def guillemet_quotes(line: str) -> list[str]:
    """Содержимое пар кавычек-ёлок; незакрытая — не цитата (как в рантайме)."""
    out: list[str] = []
    start: int | None = None
    for index, char in enumerate(line):
        if char == "«":
            if start is None:
                start = index
        elif char == "»":
            if start is not None:
                out.append(line[start + 1:index])
                start = None
    return out


def parse_citations(answer: str) -> list[tuple[str, int, str]]:
    """Кандидаты цитат из DONE: «путь:строка» и «…» в той же строке ответа.

    Зеркало parse_citations из loopmod.rs: путь ≥ 3, строка — цифры > 0,
    цитата — содержимое ёлок (после trim) длиной ≥ 3 символа в той же строке.
    """
    out: list[tuple[str, int, str]] = []
    for line in answer.splitlines():
        quotes = [quote.strip() for quote in guillemet_quotes(line)]
        quotes = [quote for quote in quotes if len(quote) >= 3]
        if not quotes:
            continue
        for part in line.split():
            # Зеркало trim_matches: с обоих краёв убираются символы вне
            # (алфанумерик | /._:-) — юникодные ёлочки и концы не попадают в путь.
            def _allowed(char: str) -> bool:
                return char.isalnum() or char in "/._:-"
            start_i, end_j = 0, len(part)
            while start_i < end_j and not _allowed(part[start_i]):
                start_i += 1
            while end_j > start_i and not _allowed(part[end_j - 1]):
                end_j -= 1
            cleaned = part[start_i:end_j]
            if ":" not in cleaned:
                continue
            path, _, line_no = cleaned.rpartition(":")
            if len(path) < 3 or not line_no or not line_no.isdigit():
                continue
            name = path.rsplit("/", 1)[-1]
            if len(name) < 3 or int(line_no) == 0:
                continue
            for quote in quotes:
                out.append((path, int(line_no), quote))
    return out


def _stem_of(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    return name.split(".", 1)[0] if "." in name else name


def _stem_match(cited: str, journal: str) -> bool:
    left, right = _stem_of(cited), _stem_of(journal)
    return bool(left) and left == right


def citation_touched(citation: tuple[str, int, str], call: str, result: str) -> bool:
    """Путь кандидата адресует эту пару «вызов-результат» (как citation_touched)."""
    path, _, _ = citation
    if call.startswith("read "):
        arg = call[len("read "):].strip()
        head, _, tail = arg.rpartition(" ")
        trimmed = head.strip() if (tail and tail.isdigit()) else arg
        return _stem_match(path, trimmed)
    if call.startswith("search "):
        for line_text in result.splitlines():
            head, sep, _ = line_text.partition(": ")
            if not sep:
                continue
            found, had_colon, _ = head.rpartition(":")
            if had_colon and _stem_match(path, found):
                return True
        return False
    return False


def citation_verified_in(citation: tuple[str, int, str], call: str, result: str) -> bool:
    """Точная подстрока в строке журнала: read — «N: текст», search — «путь:N: текст»."""
    path, line, quote = citation
    if call.startswith("read "):
        prefix = f"{line}: "
        return any(rest.startswith(prefix) and quote in rest
                   for rest in result.splitlines())
    if call.startswith("search "):
        for text_line in result.splitlines():
            head, sep, text = text_line.partition(": ")
            if not sep:
                continue
            found_path, _, number = head.rpartition(":")
            if _stem_match(path, found_path) and number == str(line) and quote in text:
                return True
        return False
    return False


def citation_verdict(answer: str, pairs: list[tuple[str, str]]) -> str | None:
    """Вердикт цитатной сверки по журналу (модель claim_citation + done_verdict).

    «anchored» — сверена в чистой паре; «partial-scan» — только в S15-обрезанной;
    «misquoted» — цитата адресует журнал, но подстроки в строке нет; None —
    валидной ссылки-цитаты нет (нет цитаты или файл не читался: unanchored).
    """
    candidates = parse_citations(answer)
    if not candidates:
        return None
    touched = None
    verified_partial = False
    for citation in candidates:
        verified_clean = False
        for call, result in pairs:
            if not citation_touched(citation, call, result):
                continue
            touched = citation
            if citation_verified_in(citation, call, result):
                if "S15_SCAN_PARTIAL" in result:
                    verified_partial = True
                else:
                    verified_clean = True
        if verified_clean:
            return "anchored"
    if verified_partial:
        return "partial-scan"
    if touched is not None:
        return "misquoted"
    return None


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print('нужно: oracle_anchor.py "<ответ>" "<результат>"', file=sys.stderr)
        return 2
    found = anchor(argv[0], [argv[1]])
    print(f"опора: {found if found else 'НЕТ'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
