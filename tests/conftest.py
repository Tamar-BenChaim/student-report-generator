from pathlib import Path

import pytest

from student_report_generator.sample_data import make_sample_tree


@pytest.fixture
def sample_root(tmp_path: Path) -> Path:
    return make_sample_tree(tmp_path / "root")
