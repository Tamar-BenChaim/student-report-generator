# <img src="docs/icon.png" width="40" align="center" alt=""> Student Report Generator

[![CI](https://github.com/Tamar-BenChaim/student-report-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/Tamar-BenChaim/student-report-generator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

An offline desktop app that merges teachers' Excel evaluation sheets into a single printable
report per student for parent–teacher meetings. Built with Python and PySide6.

Before each parent–teacher meeting, every teacher fills in an Excel sheet with grades and
comments for each of her students. The school secretary then has to copy data from dozens
of sheets into one report per student. This app does that in one click: it reads every sheet
in the school's folder tree, matches students by ID number, and writes right-to-left Word
documents ready to print.

![Main window](docs/screenshot.png)

## Features

- **One click for the whole school**, or a single grade level or class.
- **Two output modes:** a Word file per student, or one Word file per class with a page per
  student (convenient for printing). A third mode only checks which teachers have finished.
- **Logo:** an optional school logo at the top left of every page, in three sizes (small, medium, large). PNG, JPG, GIF and BMP are used as they are; WEBP, SVG, TIFF and other formats are converted to PNG automatically, keeping the transparent background.
- **Only what was written:** a student's report lists only the teachers who filled in
  something about her; a teacher who left her row empty is not shown.
- **Homeroom teacher's subjects:** the subjects taught by the class's homeroom teacher are
  printed in a separate table (subject, grades, strength, impression) above the other subjects.
- **Password-protected files:** sheets that have a password to open are decrypted in memory
  with the passwords entered in the app (never written to disk, the originals are not
  changed). Passwords are forgotten when the app closes unless the user chooses to remember them.
- **Completeness check:** a table showing, for each teacher's file, how many students were
  filled in. Incomplete files are highlighted, and a double-click opens the file.
- **Warnings** for empty files, unreadable or unsupported files, missing subject names, and an
  ID number that appears under different names in different teachers' files.
- **Robust reading:** columns are located by their header text, not by position, and
  labels such as `מקצוע:` may hold their value in the same cell or in the next one.
- **Full right-to-left support** in both the interface and the generated documents.
- **Works fully offline.** No network access, no cloud services and no AI. Student data
  never leaves the computer.
- A **summary workbook** (`סיכום.xlsx`) with the completeness table and all warnings is
  saved next to the reports.

## Sample output

All names in the images are fictional.

![Sample report](docs/sample-report.png)

A step-by-step guide for the school secretary, in Hebrew, is in [docs/user-guide.he.md](docs/user-guide.he.md).

## Expected folder structure

```
<root folder>/
├── ט/                 grade level
│   ├── ט1/            class
│   │   ├── 01 חומש.xlsx      one file per teacher
│   │   ├── 02 נביא.xlsx
│   │   └── ...
│   └── ט2/
├── י/
└── ...
```

Subjects appear in each report in the order of the files in the class folder (natural sort by
file name), so prefixing file names with a number controls the order.

Each teacher's sheet must contain a header row with `ת.ז.` and `שם`, and may contain
`ציונים`, `נקודת החוזק` and `התרשמות כללית + ביצוע מטלות` (printed in the reports, which are
handed to the students, as `התרשמות כללית` and `התנהלות לימודית`). Above the table, the sheet holds
`שם המורה:`, `מקצוע:` and `כיתה: ט1 (המורה:...)` (the homeroom teacher). If a label was
deleted, the text on its row is used instead (the teacher on the third row above the table
header, the subject on the second, i.e. rows 5 and 6 of the template).

The homeroom teacher is the one named in `כיתה: ט1 (המורה:...)`. Every sheet whose
`שם המורה:` is her name (titles such as `גב'` are ignored) goes into her separate table.

If the folder is synced from Google Drive, sheets must be Excel files (`.xlsx`). Native
Google Sheets appear on disk as `.gsheet` shortcuts that cannot be read offline; the app lists
them as warnings.

## Getting started

### Run from source

```bash
git clone https://github.com/Tamar-BenChaim/student-report-generator.git
cd student-report-generator
python -m venv .venv
.venv\Scripts\activate          # on macOS/Linux: source .venv/bin/activate
pip install -e .
python -m student_report_generator
```

### Try it with sample data

```bash
python scripts/make_sample_data.py sample_data
```

Then choose the `sample_data` folder in the app. The sample includes an empty file, a file
with missing students and a name mismatch, so every kind of warning is shown.

For a larger test (14 classes, about 435 students and 26 planted edge cases such as corrupt
files, moved columns, missing ID numbers and name mismatches), run:

```bash
python scripts/make_stress_data.py stress_data
```

The list of planted cases is written to `stress_data/מה יש כאן.txt`.

### Build the Windows app

The app is packaged with [PyInstaller](https://pyinstaller.org) and wrapped in an installer
with [Inno Setup 6](https://jrsoftware.org/isdl.php), which adds a desktop shortcut, a Start
menu entry and an uninstaller. No administrator rights are needed to install it.

```powershell
# installer: dist\installer\StudentReportGenerator-Setup-<version>.exe
powershell -ExecutionPolicy Bypass -File scripts\build_installer.ps1

# or a single portable exe without an installer: dist\StudentReportGenerator.exe
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -OneFile
```

To use a custom icon, put it in `assets/app.ico` (see [assets/README.md](assets/README.md)).
It is applied to the window, the executable, the installer and the shortcut.

Publishing a GitHub release with a tag such as `v1.0.0` builds both files on GitHub Actions
and attaches them to the release. The same workflow can be started by hand from the
**Actions** tab ("Build Windows app" → "Run workflow").

## Project structure

```
src/student_report_generator/
├── models.py         data classes shared across the app
├── reader.py         reads one teacher's sheet (locates headers and labels)
├── collector.py      walks the folder tree and builds each student's report
├── docx_writer.py    writes right-to-left Word documents
├── generator.py      runs a full generation and writes the summary workbook
├── sample_data.py    fictional data for demos and tests
├── app.py            application entry point
├── resources.py      locates bundled files such as the icon
└── gui/main_window.py  PySide6 interface (runs generation on a worker thread)
tests/                pytest suite, including an off-screen GUI test
scripts/              sample data, screenshots and the Windows build
installer/            Inno Setup script for the Windows installer
assets/               application icon (app.ico)
```

The core (`reader`, `collector`, `generator`, `docx_writer`) has no dependency on the GUI,
so it can be tested and reused on its own.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

CI runs the linter and the tests on Windows and Linux with Python 3.10 and 3.13.

## Privacy

Teachers' sheets and generated reports contain personal information about students.
`.gitignore` excludes all Excel, Word and PDF files so that real data cannot be committed by
mistake. Tests and screenshots use generated, fictional data only.

## License

[MIT](LICENSE)
