from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader, PdfWriter


@dataclass
class SplitResult:
    input_path: Path
    ok: bool
    outputs: list[Path]
    error: str | None = None


def collect_pdf_inputs(input_path: str | Path) -> list[Path]:
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"路径不存在：{path}")

    if path.is_file():
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"请选择 PDF 文件：{path}")
        return [path]

    if not path.is_dir():
        raise ValueError(f"不是有效的文件或文件夹：{path}")

    return sorted(
        (child for child in path.iterdir() if child.is_file() and child.suffix.lower() == ".pdf"),
        key=lambda child: child.name.lower(),
    )


def split_pdf_by_page_count(
    input_path: str | Path,
    output_dir: str | Path,
    pages_per_file: int,
    *,
    overwrite: bool = False,
) -> list[Path]:
    if pages_per_file < 1:
        raise ValueError("每份页数必须大于 0")

    source = Path(input_path)
    if not source.exists():
        raise FileNotFoundError(f"PDF 不存在：{source}")
    if not source.is_file() or source.suffix.lower() != ".pdf":
        raise ValueError(f"请选择 PDF 文件：{source}")

    reader = PdfReader(str(source))
    if reader.is_encrypted:
        decrypt_result = reader.decrypt("")
        if not decrypt_result:
            raise ValueError("PDF 已加密，无法使用空密码打开")

    total_pages = len(reader.pages)
    if total_pages < 1:
        raise ValueError("PDF 没有可拆分页面")

    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    output_paths = [
        target_dir / f"{source.stem}_{index + 1:03d}.pdf"
        for index, _ in enumerate(range(0, total_pages, pages_per_file))
    ]
    existing_paths = [path for path in output_paths if path.exists()]
    if existing_paths and not overwrite:
        raise FileExistsError(f"输出文件已存在：{existing_paths[0]}")

    written: list[Path] = []
    for chunk_index, start in enumerate(range(0, total_pages, pages_per_file), start=1):
        writer = PdfWriter()
        end = min(start + pages_per_file, total_pages)
        for page_index in range(start, end):
            writer.add_page(reader.pages[page_index])

        output_path = target_dir / f"{source.stem}_{chunk_index:03d}.pdf"
        with output_path.open("wb") as output:
            writer.write(output)
        written.append(output_path)

    return written


def split_pdf_batch(
    input_paths: Iterable[str | Path],
    output_dir: str | Path,
    pages_per_file: int,
    *,
    overwrite: bool = False,
) -> list[SplitResult]:
    results: list[SplitResult] = []
    for input_path in input_paths:
        source = Path(input_path)
        try:
            outputs = split_pdf_by_page_count(
                source,
                output_dir,
                pages_per_file,
                overwrite=overwrite,
            )
        except Exception as error:  # Batch mode should keep processing later PDFs.
            results.append(SplitResult(input_path=source, ok=False, outputs=[], error=str(error)))
        else:
            results.append(SplitResult(input_path=source, ok=True, outputs=outputs))
    return results
