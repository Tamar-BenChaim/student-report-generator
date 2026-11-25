"""Allow ``python -m student_report_generator``."""

import sys

from .app import main

sys.exit(main())
