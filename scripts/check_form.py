#!/usr/bin/env python3
"""Проверка формы карусели и подписи (Python 3.9+, без сети и зависимостей).

Запись слайдов и подписи описана в references/format.md.
Код возврата: 0 - ошибок нет, 1 - есть ошибки, 2 - неверный вызов.
"""

import argparse
from pathlib import Path
import re
import sys

ROLES = ("хук", "тело хука", "контекст", "развитие", "разгадка", "поворот", "cta")
MIN_SLIDES, MAX_SLIDES = 7, 20
USUAL = (10, 15)
HOOK_MAX_WORDS = 6
COVER_WORDS = (3, 5)
TITLE_MAX_WORDS = 6
TEXT_MAX_LINES = 3
CAPTION_HOOK_MAX = 125
CAPTION_WORDS = (150, 250)
HEADING = re.compile(r"^##\s+(\d+)\s+(.+?)\s*$")
DASHES = ("-", "–", "—")


WORD = re.compile(r"\d{1,3}(?:[ \u00a0]\d{3})+(?!\d)|[\w'’]+(?:-[\w'’]+)*", re.UNICODE)
ABBREVIATIONS = re.compile(r"\b(т\.\s?д|т\.\s?е|т\.\s?п|т\.\s?к|и\s+др|и\s+пр|см|напр|г|гг|руб|тыс|млн|млрд)\.", re.IGNORECASE)


def words(text):
    return WORD.findall(text)


def parse_slides(text):
    slides, current, mode = [], None, None
    for raw in text.splitlines():
        match = HEADING.match(raw)
        if match:
            current = {"num": int(match.group(1)), "role": match.group(2).strip().lower(),
                       "title": None, "text": []}
            slides.append(current)
            mode = None
            continue
        if current is None:
            continue
        line = raw.strip()
        if line.lower().startswith("заголовок:"):
            current["title"] = line.split(":", 1)[1].strip()
            mode = None
        elif line.lower().startswith("текст:"):
            first = line.split(":", 1)[1].strip()
            current["text"] = [first] if first else []
            mode = "text"
        elif mode == "text" and line:
            current["text"].append(line)
    return slides


def check_slides(slides):
    errors, warnings = [], []
    count = len(slides)
    if count < MIN_SLIDES:
        errors.append(f"слайдов {count}: меньше минимума {MIN_SLIDES}")
    if count > MAX_SLIDES:
        errors.append(f"слайдов {count}: больше максимума Instagram {MAX_SLIDES}")
    if MIN_SLIDES <= count < USUAL[0] or USUAL[1] < count <= MAX_SLIDES:
        warnings.append(f"слайдов {count}: обычно {USUAL[0]}-{USUAL[1]}")
    for index, slide in enumerate(slides, 1):
        if slide["num"] != index:
            errors.append(f"слайд {index}: номер {slide['num']} нарушает порядок")
        if slide["role"] not in ROLES:
            errors.append(f"слайд {index}: неизвестная роль «{slide['role']}»")
    if not slides:
        return errors, warnings
    roles = [s["role"] for s in slides]
    if roles[0] != "хук":
        errors.append("слайд 1 должен иметь роль «хук»")
    if count > 1 and roles[1] != "тело хука":
        errors.append("слайд 2 должен быть вторым хуком (роль «тело хука»)")
    if roles[-2:] != ["поворот", "cta"] and count >= 2:
        errors.append("последние два слайда: «поворот» и «cta»")
    if "разгадка" not in roles:
        errors.append("нет слайда «разгадка»")
    elif "поворот" in roles and roles.index("разгадка") > roles.index("поворот"):
        errors.append("«разгадка» должна идти до «поворота»")
    if "развитие" not in roles:
        errors.append("нет слайдов «развитие»")
    for role in ("хук", "тело хука", "разгадка", "поворот", "cta"):
        if roles.count(role) > 1:
            errors.append(f"роль «{role}» встречается больше одного раза")
    for index, slide in enumerate(slides, 1):
        title = slide["title"]
        if not title:
            errors.append(f"слайд {index}: нет заголовка")
            continue
        n = len(words(title))
        if n > TITLE_MAX_WORDS:
            errors.append(f"слайд {index}: заголовок {n} слов, максимум {TITLE_MAX_WORDS}")
        if len(slide["text"]) > TEXT_MAX_LINES:
            errors.append(f"слайд {index}: текст {len(slide['text'])} строк, максимум {TEXT_MAX_LINES}")
        if index == 1:
            if slide["text"]:
                errors.append("слайд 1: только заголовок, без основного текста")
            if not COVER_WORDS[0] <= n <= COVER_WORDS[1]:
                (errors if n > HOOK_MAX_WORDS else warnings).append(
                    f"слайд 1: на обложке {COVER_WORDS[0]}-{COVER_WORDS[1]} слов, сейчас {n}")
            if "–" in title or "—" in title or re.search(r"(^|\s)-(\s|$)", title):
                errors.append("слайд 1: хук без тире")
    return errors, warnings


def check_caption(text):
    errors, warnings = [], []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if not paragraphs:
        return ["подпись пуста"], warnings
    if len(paragraphs[0]) > CAPTION_HOOK_MAX:
        errors.append(f"хук подписи {len(paragraphs[0])} символов, максимум {CAPTION_HOOK_MAX}")
    total = len(words(text))
    if not CAPTION_WORDS[0] <= total <= CAPTION_WORDS[1]:
        errors.append(f"подпись {total} слов, нужно {CAPTION_WORDS[0]}-{CAPTION_WORDS[1]}")
    for index, paragraph in enumerate(paragraphs, 1):
        if "\n" in paragraph:
            errors.append(f"абзац {index}: больше одной строки; каждое предложение отдельной строкой через пустую")
            continue
        plain = ABBREVIATIONS.sub(lambda m: m.group(0).replace(".", "").replace(" ", "_"), paragraph)
        inner = re.findall(r"[.!?…]+\s+[A-ZА-ЯЁ«\"]", plain)
        if inner:
            errors.append(f"абзац {index}: несколько предложений; каждое с новой строки")
    return errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("slides", help="файл со слайдами (references/format.md)")
    parser.add_argument("--caption", help="файл с подписью")
    args = parser.parse_args(argv)
    try:
        slides = parse_slides(Path(args.slides).read_text(encoding="utf-8"))
        caption = Path(args.caption).read_text(encoding="utf-8") if args.caption else None
    except OSError as error:
        print(f"ошибка чтения: {error}", file=sys.stderr)
        return 2
    errors, warnings = check_slides(slides)
    if caption is not None:
        e, w = check_caption(caption)
        errors += e
        warnings += w
    for item in warnings:
        print(f"предупреждение: {item}")
    for item in errors:
        print(f"ошибка: {item}")
    print("форма не принята" if errors else "форма принята")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
