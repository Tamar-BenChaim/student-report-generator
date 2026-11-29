"""Write the Windows version resource that PyInstaller embeds in the .exe.

These details appear in the file's Properties > Details tab.
Usage:  python scripts/write_version_info.py <output-file>
"""

import sys
from pathlib import Path

from student_report_generator import __version__

parts = [int(p) for p in __version__.split(".")][:4]
parts += [0] * (4 - len(parts))
numbers = tuple(parts)

TEMPLATE = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'Tamar Ben Chaim'),
        StringStruct('FileDescription', 'Student Report Generator'),
        StringStruct('FileVersion', '{__version__}'),
        StringStruct('InternalName', 'StudentReportGenerator'),
        StringStruct('LegalCopyright', 'MIT License'),
        StringStruct('OriginalFilename', 'StudentReportGenerator.exe'),
        StringStruct('ProductName', 'Student Report Generator'),
        StringStruct('ProductVersion', '{__version__}')])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""

out = Path(sys.argv[1] if len(sys.argv) > 1 else "build/version_info.txt")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(TEMPLATE, encoding="utf-8")
print(f"Wrote {out}")
