import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "check_form", Path(__file__).resolve().parents[1] / "scripts" / "check_form.py")
cf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cf)


def deck(extra_dev=4, hook="Кто подменил письмо", **over):
    parts = [("хук", hook, "")]
    parts.append(("тело хука", "Письмо пришло не туда", "Адрес совпал.\nИндекс нет."))
    parts.append(("контекст", "Все ждали ответа", "Три недели тишины."))
    for i in range(extra_dev):
        parts.append(("развитие", f"Улика номер {i + 1}", "Штамп на конверте."))
    parts += [("разгадка", "Это был курьер", "Он перепутал дом."),
              ("поворот", "А если путь другой", "Марина нашла иной выход."),
              ("cta", "Напиши слово ВЫХОД", "Расскажу, что она выбрала.")]
    out = []
    for i, (role, title, text) in enumerate(parts, 1):
        out.append(f"## {i:02d} {role}\nЗаголовок: {title}")
        if text:
            out.append("Текст: " + text)
    return "\n".join(out) + "\n"


def run(text):
    return cf.check_slides(cf.parse_slides(text))


class SlideChecks(unittest.TestCase):
    def test_valid_deck(self):
        errors, _ = run(deck())
        self.assertEqual(errors, [])

    def test_too_many_slides(self):
        errors, _ = run(deck(extra_dev=15))
        self.assertTrue(any("больше максимума" in e for e in errors))

    def test_unusual_count_warns(self):
        errors, warnings = run(deck(extra_dev=2))
        self.assertEqual(errors, [])
        self.assertTrue(warnings)

    def test_second_slide_must_be_hook(self):
        text = deck().replace("## 02 тело хука", "## 02 контекст")
        errors, _ = run(text)
        self.assertTrue(any("слайд 2" in e for e in errors))

    def test_cover_length(self):
        errors, _ = run(deck(hook="Если ты слишком долго ждёшь письмо ответа"))
        self.assertTrue(any("слайд 1" in e for e in errors))
        _, warnings = run(deck(hook="Письмо пришло к соседу сверху"))
        self.assertEqual(warnings, [])
        _, warnings = run(deck(hook="Письмо"))
        self.assertTrue(any("обложке" in w for w in warnings))

    def test_hook_has_no_text_and_no_dash(self):
        text = deck().replace("Заголовок: Кто подменил письмо", "Заголовок: Письмо — это ложь\nТекст: лишнее")
        errors, _ = run(text)
        self.assertTrue(any("без основного текста" in e for e in errors))
        self.assertTrue(any("без тире" in e for e in errors))

    def test_text_lines_limit(self):
        text = deck().replace("Адрес совпал.\nИндекс нет.", "а\nб\nв\nг")
        errors, _ = run(text)
        self.assertTrue(any("строк" in e for e in errors))

    def test_ending_order(self):
        text = deck().replace("## 09 поворот", "## 09 контекст")
        errors, _ = run(text)
        self.assertTrue(any("последние два слайда" in e for e in errors))
        self.assertTrue(any("«поворот»" in e or "поворот" in e for e in errors))

    def test_dash_anywhere_in_cover(self):
        for title in ("Письмо — это ложь", "Письмо – это ложь", "Письмо дошло — не туда"):
            errors, _ = run(deck(hook=title))
            self.assertTrue(any("без тире" in e for e in errors), title)

    def test_hyphen_word_and_thousands_count_once(self):
        self.assertEqual(len(cf.words("кто-нибудь нашёл 1 000 писем")), 4)
        errors, _ = run(deck(hook="Кто-то нашёл 1 000 писем"))
        self.assertEqual(errors, [])


SENTENCES = "Сегодня я расскажу вам одну историю про письмо."
class CaptionChecks(unittest.TestCase):
    def build(self, n):
        return "\n\n".join(f"{SENTENCES[:-1]} номер {i}." for i in range(n))

    def test_valid(self):
        errors, _ = cf.check_caption(self.build(25))
        self.assertEqual(errors, [])

    def test_two_sentences_in_paragraph(self):
        errors, _ = cf.check_caption(self.build(25) + "\n\nПервое. Второе предложение.")
        self.assertTrue(any("несколько предложений" in e for e in errors))

    def test_abbreviations_do_not_split(self):
        errors, _ = cf.check_caption(self.build(25) + "\n\nПисьма, конверты и т. д. лежали в ящике.\n\nЭто, т. е. почта, пришло.")
        self.assertFalse(any("несколько" in e for e in errors), errors)

    def test_no_blank_lines(self):
        errors, _ = cf.check_caption(self.build(25).replace("\n\n", "\n"))
        self.assertTrue(errors)

    def test_length_and_hook(self):
        errors, _ = cf.check_caption("Коротко.")
        self.assertTrue(any("слов" in e for e in errors))
        errors, _ = cf.check_caption("слово " * 130 + "\n\n" + self.build(25))
        self.assertTrue(any("125" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
