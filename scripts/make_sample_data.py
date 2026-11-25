"""Create a fictional folder tree for trying the app.

Usage:  python scripts/make_sample_data.py [target-folder]
"""

import sys
from pathlib import Path

from student_report_generator.sample_data import make_sample_tree

target = Path(sys.argv[1] if len(sys.argv) > 1 else "sample_data")
make_sample_tree(target)
print(f"Sample data written to {target.resolve()}")
