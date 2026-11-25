from student_report_generator.collector import build_class, discover_classes, natural_key


def test_natural_sort():
    assert sorted(["ט10", "ט2", "ט1"], key=natural_key) == ["ט1", "ט2", "ט10"]


def test_discover_classes(sample_root):
    found = [(c.layer, c.name) for c in discover_classes(sample_root)]
    assert found == [("ט", "ט1"), ("ט", "ט2"), ("י", "י1")]


def test_build_class_reports_and_statuses(sample_root):
    t1 = next(c for c in discover_classes(sample_root) if c.name == "ט1")
    result = build_class(t1)

    assert len(result.reports) == 12
    report = result.reports[0]
    # subjects follow file order
    assert [e.subject for e in report.entries][:3] == ["חומש", "נביא", "דינים"]
    assert report.homeroom

    states = {s.subject: s.state for s in result.statuses}
    assert states["אנגלית"] == "לא מולא"
    assert states["היסטוריה"] == "חסרות 3"
    assert states["חומש"] == "מלא"

    # an empty teacher file leaves the student's row empty, not missing
    english = next(e for e in report.entries if e.subject == "אנגלית")
    assert english.teacher and not english.grades
    assert any("אנגלית" in i.message for i in result.issues)


def test_name_mismatch_is_reported(sample_root):
    t2 = next(c for c in discover_classes(sample_root) if c.name == "ט2")
    result = build_class(t2)
    assert any("שמות שונים" in i.message for i in result.issues)
    assert len(result.reports) == 12


def test_unsupported_files_are_reported(tmp_path):
    folder = tmp_path / "ט" / "ט1"
    folder.mkdir(parents=True)
    (folder / "old.xls").write_bytes(b"")
    (folder / "sheet.gsheet").write_text("{}")
    (folder / "~$lock.xlsx").write_bytes(b"")
    result = build_class(discover_classes(tmp_path)[0])
    messages = " ".join(i.message for i in result.issues)
    assert "Google Sheets" in messages and "ישן" in messages
    assert "lock" not in messages


def test_name_mismatch_reported_once_per_student(sample_root):
    from student_report_generator.sample_data import write_teacher_sheet

    folder = sample_root / "ט" / "ט2"
    original = build_class(next(c for c in discover_classes(sample_root) if c.name == "ט2"))
    student = original.reports[0]
    write_teacher_sheet(folder / "08 extra.xlsx", "ט2", "", "גב' נוספת", "מדעים",
                        [(student.name + "ה", student.student_id)])
    result = build_class(next(c for c in discover_classes(sample_root) if c.name == "ט2"))
    mismatch = [i for i in result.issues
                if student.student_id in i.message and "שמות שונים" in i.message]
    assert len(mismatch) == 1


def test_id_found_in_few_files_is_reported(sample_root):
    from student_report_generator.sample_data import write_teacher_sheet

    folder = sample_root / "י" / "י1"
    write_teacher_sheet(folder / "08 extra.xlsx", "י1", "", "גב' נוספת", "מדעים",
                        [("תלמידה עם טעות", "987654321")])
    result = build_class(next(c for c in discover_classes(sample_root) if c.name == "י1"))
    assert any("987654321" in i.message and "רק אצל 1" in i.message for i in result.issues)
