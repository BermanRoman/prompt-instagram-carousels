from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
REQUIRED = ["AGENTS.md", "README.md", "carousels.md", "instagram-carousels.md", "input-contract.md",
            "workflow.md", "references/methodology.md", "references/format.md", "templates/task.md",
            "docs/migration.md", "scripts/check_form.py", ".gitignore",
            "roles/strategist.md", "roles/writer.md", "roles/designer.md",
            "roles/integrity-editor.md", "roles/target-reader.md",
            "roles/breaker.md"]
FORBIDDEN = ["/Users/", "iziizibro", "Motion", "Дело №"]


def texts():
    for path in ROOT.rglob("*.md"):
        if "runs" in path.relative_to(ROOT).parts:
            continue
        yield path


class Structure(unittest.TestCase):
    def test_required_files(self):
        for name in REQUIRED:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_internal_links(self):
        for path in texts():
            for target in LINK.findall(path.read_text(encoding="utf-8")):
                if re.match(r"[a-z]+:", target) or target.startswith("#"):
                    continue
                file = (path.parent / target.split("#")[0]).resolve()
                self.assertTrue(file.exists(), f"{path.name}: {target}")

    def test_public_hygiene(self):
        for path in texts():
            body = path.read_text(encoding="utf-8")
            if path.name == "migration.md":
                continue
            for word in FORBIDDEN:
                self.assertNotIn(word, body, f"{path.name}: {word}")
            self.assertFalse(re.search("[\u200b-\u200f\u2060\ufeff]", body), path.name)

    def test_key_rules_kept(self):
        method = (ROOT / "references/methodology.md").read_text(encoding="utf-8")
        for phrase in ["Контрарианство", "10–15", "3–5 слов", "3:4", "не мораль", "Проход 2",
                       "с новой строки", "125 символов", "Ритм"]:
            self.assertIn(phrase, method + (ROOT / "carousels.md").read_text(encoding="utf-8"))
        fmt = (ROOT / "references/format.md").read_text(encoding="utf-8")
        for phrase in ["свастики", "вычитать", "Видео-обложка", "ПОДПИСЬ:"]:
            self.assertIn(phrase, fmt)


if __name__ == "__main__":
    unittest.main()
