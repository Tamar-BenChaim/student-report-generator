"""Entry script used by PyInstaller to build the Windows executable."""

import sys

from student_report_generator.app import main

if __name__ == "__main__":
    sys.exit(main())
