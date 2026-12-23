# PDF Search/OCR

A command-line workflow for auditing, indexing, and searching directories of scanned PDFs usingopen-source tools (`pdffonts`, `ocrmypdf`, `pdfgrep`) on Linux and macOS.

---

## 1. Required Tools & Installation

| Tool | Package | Purpose |
| :--- | :--- | :--- |
| `pdffonts` | `poppler` / `poppler-utils` | Inspects embedded font tables to distinguish text-based PDFs from image-only scans. |
| `ocrmypdf` | `ocrmypdf` + `tesseract` | Adds a searchable OCR text layer to scanned PDFs without altering original files. |
| `pdfgrep` | `pdfgrep` | Searches text across PDF files using `grep`-compatible syntax and flags. |

### Installation Commands

- **Arch / Manjaro / EndeavourOS:**

  ```zsh
  sudo pacman -S poppler ocrmypdf tesseract-data-eng pdfgrep
  ```

- **Debian / Ubuntu / Mint:**

  ```zsh
  sudo apt update && sudo apt install poppler-utils ocrmypdf tesseract-ocr-eng pdfgrep
  ```

- **Fedora / RHEL:**

  ```zsh
  sudo dnf install poppler-utils ocrmypdf tesseract-langpack-eng pdfgrep
  ```

- **macOS (Homebrew):**

  ```zsh
  brew install poppler ocrmypdf pdfgrep
  ```

---

## 2. Step 1: Audit PDFs for Embedded Text

`pdfgrep` only reads embedded text layers and returns zero matches on image-only scans. Check a single file's font table:

```zsh
pdffonts "document.pdf"
```

- **Populated font table:** The file contains searchable text.
- **Empty font table:** The file is an image-only scan and requires OCR.

### Batch-Audit an Entire Directory (ZSH / Bash)

```zsh
for f in *.pdf; do
  echo "=== $f ==="
  pdffonts "$f" | tail -n +3
done
```

Files that print nothing beneath their header need OCR before searching.

---

## 3. Step 2: Add an OCR Text Layer (`ocrmypdf`)

Process files from read-only or removable media (such as `/run/media/...`) into a local working directory on fast storage. This preserves originals and avoids FAT32/exFAT permission issues.

```zsh
mkdir -p ~/ocr_work
for f in *.pdf; do
  echo "Processing: $f"
  ocrmypdf --skip-text --jobs $(nproc) "$f" ~/ocr_work/"$f"
done
```

### Key Flags

- **`--skip-text`:** Copies pages that already contain embedded text without re-running OCR.
- **`--jobs $(nproc)`:** Distributes OCR processing across all available CPU cores.
- **`--output-type pdf` (Optional):** Skips PDF/A conversion and Ghostscript image re-encoding if you want faster processing or want to bypass Ghostscript warnings.

> **Note on Ghostscript 10.6.x Warning:** If `ocrmypdf` outputs `Ghostscript 10.6.x contains JPEG encoding errors that may corrupt images. OCRmyPDF will attempt to mitigate...`, it is an informational warning (`ghostscript.py:80`), not a fatal error. `ocrmypdf` automatically applies its built-in mitigation and continues processing.

---

## 4. Step 3: Search PDFs (`pdfgrep`)

### Basic Syntax

```zsh
pdfgrep [OPTIONS] "PATTERN" ~/ocr_work/*.pdf
```

- Always quote `"PATTERN"` and keep `*.pdf` unquoted so the shell expands filenames with spaces, commas, and ampersands (`&`) cleanly.

### Common Flag Combinations

| Command | Behavior |
| :--- | :--- |
| `pdfgrep -inH --cache "term" *.pdf` | Case-insensitive (`-i`), prints page numbers (`-n`) and filenames (`-H`), and caches text (`--cache`). |
| `pdfgrep -inH -C 2 --cache "term" *.pdf` | Includes 2 lines of context above and below each match (`-C 2`). |
| `pdfgrep -ic --cache "term" *.pdf` | Lists only filenames and match counts (`-c`). |
| `pdfgrep -rinH --cache "term" ./dir/` | Recursively searches subdirectories (`-r`). |
| `pdfgrep --page-range 1-10 -inH "term" file.pdf` | Restricts search to pages 1 through 10. |

### Caching Location

`--cache` stores extracted text in `~/.cache/pdfgrep/`, making repeated searches across large multi-megabyte documents nearly instantaneous.

---

## 5. Step 4: Regex Recipes for Scanned Documents (`-P`)

Add `-P` to enable Perl-compatible regular expressions (PCRE) to handle line wraps, variable spacing, and common OCR character substitutions.

- **Match two words across spaces or line breaks (`\s+`):**

  ```zsh
  pdfgrep -inHP --cache "advance\s+directive" ~/ocr_work/*.pdf
  ```

- **Match multiple alternative terms (`|`):**

  ```zsh
  pdfgrep -inHP --cache "(advance\s+directive|living\s+will|healthcare\s+proxy|power\s+of\s+attorney)" ~/ocr_work/*.pdf
  ```

- **Account for common OCR character swaps (`1`/`l`/`I` or `0`/`O`):**

  ```zsh
  pdfgrep -inHP --cache "w[i1l]{2}l" ~/ocr_work/*.pdf
  ```

- **Search for dollar amounts:**

  ```zsh
  pdfgrep -inHP --cache "\$[0-9,]+(\.[0-9]{2})?" ~/ocr_work/*.pdf
  ```

- **Search for dates (`MM/DD/YYYY` or `YYYY-MM-DD`):**

  ```zsh
  pdfgrep -inHP --cache "(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})" ~/ocr_work/*.pdf
  ```

---

## 6. Cleanup

Once you have retrieved the needed information, remove the temporary OCR directory and cache if the files contain sensitive personal or legal records:

```zsh
rm -rf ~/ocr_work ~/.cache/pdfgrep
```
