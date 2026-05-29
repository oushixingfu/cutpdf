# CutPDF

CutPDF 是一个本地 Windows PDF 拆分小工具。它可以选择单个 PDF 或文件夹，按指定页数批量拆分，并输出为 `原文件名_001.pdf`、`原文件名_002.pdf`。

## Windows exe

当前构建产物：

```text
D:\codex\cutpdf\dist\CutPDF.exe
```

仓库内路径：

```text
dist/CutPDF.exe
```

## 本地运行

```bash
PYTHONPATH=src python3 -m cutpdf.app
```

## 测试

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## Windows 打包

在 Windows PowerShell 中运行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1
```

输出文件：`dist/CutPDF.exe`

## cc-switch 加载 skill

在 cc-switch 的自定义仓库里填写：

```text
Owner: oushixingfu
Name: cutpdf
Branch: main
Subdirectory: skills
```

加载后使用 `$cutpdf`。Skill 文件在 `skills/cutpdf/SKILL.md`。
