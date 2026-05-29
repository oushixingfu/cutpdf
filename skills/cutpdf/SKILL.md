---
name: cutpdf
description: Use when the user needs a small local Windows GUI exe for splitting one PDF or all top-level PDFs in a folder by a fixed page count, with outputs named original filename plus a zero-padded sequence.
---

# CutPDF

Use this skill for maintaining, rebuilding, or explaining the CutPDF desktop utility.

## What It Builds

CutPDF is a local Windows GUI app for PDF splitting:

- choose one PDF file or one folder
- folder mode processes only top-level `.pdf` files
- split each PDF by a user-entered page count
- output files as `原文件名_001.pdf`, `原文件名_002.pdf`, etc.
- optional overwrite checkbox for existing output files

## Repository

Primary project repository:

```text
https://github.com/oushixingfu/cutpdf
```

Important paths after cloning:

```text
src/cutpdf/pdf_splitter.py        core pypdf split logic
src/cutpdf/app.py                 Tkinter GUI
tests/test_pdf_splitter.py        behavior tests
scripts/build_windows.ps1         Windows PyInstaller build
dist/CutPDF.exe                   built Windows executable when present
```

## Workflow

1. If the repo is not already present, clone `https://github.com/oushixingfu/cutpdf`.
2. Keep changes scoped to PDF splitting, GUI workflow, build script, and tests.
3. Run focused tests after code changes:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_*.py' -v
```

4. Build the Windows exe from Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1
```

5. Confirm the artifact exists at:

```text
dist/CutPDF.exe
```

## Implementation Notes

- Use `pypdf.PdfReader` and `PdfWriter`; do not introduce cloud services or upload PDFs.
- Preserve the default non-recursive folder behavior unless the user explicitly asks for recursion.
- Preserve zero-padded output naming unless the user asks for another naming policy.
- Treat encrypted, corrupted, missing, or invalid PDFs as per-file failures in batch mode so later PDFs still process.
- Do not add merge/compress/watermark features unless requested; this tool is intentionally narrow.

