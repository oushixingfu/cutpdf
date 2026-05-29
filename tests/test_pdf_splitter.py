from pathlib import Path
import sys
import tempfile
import unittest

from pypdf import PdfReader, PdfWriter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cutpdf.pdf_splitter import (  # noqa: E402
    collect_pdf_inputs,
    split_pdf_by_page_count,
    split_pdf_batch,
)


def create_pdf(path: Path, pages: int) -> None:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=72, height=72)
    with path.open("wb") as output:
        writer.write(output)


def page_count(path: Path) -> int:
    return len(PdfReader(str(path)).pages)


class SplitPdfByPageCountTests(unittest.TestCase):
    def test_splits_pdf_into_numbered_chunks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "合同.pdf"
            output_dir = root / "out"
            create_pdf(source, pages=5)

            outputs = split_pdf_by_page_count(source, output_dir, pages_per_file=2)

            self.assertEqual(
                [path.name for path in outputs],
                ["合同_001.pdf", "合同_002.pdf", "合同_003.pdf"],
            )
            self.assertEqual([page_count(path) for path in outputs], [2, 2, 1])

    def test_collects_only_top_level_pdf_files_from_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create_pdf(root / "b.PDF", pages=1)
            create_pdf(root / "a.pdf", pages=1)
            (root / "notes.txt").write_text("not a pdf", encoding="utf-8")
            nested = root / "nested"
            nested.mkdir()
            create_pdf(nested / "c.pdf", pages=1)

            inputs = collect_pdf_inputs(root)

            self.assertEqual([path.name for path in inputs], ["a.pdf", "b.PDF"])

    def test_rejects_invalid_page_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.pdf"
            create_pdf(source, pages=1)

            with self.assertRaises(ValueError):
                split_pdf_by_page_count(source, Path(tmp) / "out", pages_per_file=0)

    def test_existing_output_requires_explicit_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.pdf"
            output_dir = root / "out"
            output_dir.mkdir()
            create_pdf(source, pages=2)
            (output_dir / "source_001.pdf").write_bytes(b"existing")

            with self.assertRaises(FileExistsError):
                split_pdf_by_page_count(source, output_dir, pages_per_file=2)

    def test_batch_reports_successes_and_failures_without_stopping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.pdf"
            missing = root / "missing.pdf"
            output_dir = root / "out"
            create_pdf(good, pages=3)

            results = split_pdf_batch([missing, good], output_dir, pages_per_file=2)

            self.assertEqual([result.input_path.name for result in results], ["missing.pdf", "good.pdf"])
            self.assertFalse(results[0].ok)
            self.assertEqual(results[0].outputs, [])
            self.assertTrue(results[1].ok)
            self.assertEqual([path.name for path in results[1].outputs], ["good_001.pdf", "good_002.pdf"])


if __name__ == "__main__":
    unittest.main()
