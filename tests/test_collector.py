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

    # a teacher who wrote nothing about a student is left out of her report
    assert all(e.subject != "אנגלית" for r in result.reports for e in r.entries)
    assert any("אנגלית" in i.message for i in result.issues)
    # the three students history skipped have no history row; the others do
    with_history = [r for r in result.reports if any(e.subject == "היסטוריה" for e in r.entries)]
    assert len(with_history) == 9
    assert all(e.grades or e.strength or e.impression for r in result.reports for e in r.entries)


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


def test_student_with_no_filled_entries_is_reported(tmp_path):
    from student_report_generator.sample_data import write_teacher_sheet

    folder = tmp_path / "ט" / "ט1"
    students = [("רחל לוי", "111"), ("שרה כהן", "222")]
    for subject in ("חומש", "נביא"):
        write_teacher_sheet(folder / f"{subject}.xlsx", "ט1", "", "גב' א", subject, students,
                            {"111": ("90", "", "")})
    result = build_class(discover_classes(tmp_path)[0])
    by_name = {r.name: r for r in result.reports}
    assert [e.subject for e in by_name["רחל לוי"].entries] == ["חומש", "נביא"]
    assert by_name["שרה כהן"].entries == []
    assert any("שרה כהן" in i.message and "לא מילאה" in i.message for i in result.issues)


def _class_with_homeroom_report(tmp_path, homeroom_subject="חינוך", homeroom_values=None):
    from student_report_generator.sample_data import write_teacher_sheet

    folder = tmp_path / "ט" / "ט1"
    students = [("רחל לוי", "111"), ("שרה כהן", "222")]
    write_teacher_sheet(folder / "1.xlsx", "ט1", "כהן", "לוי", "חומש", students,
                        {"111": ("90", "חזקה", "יפה"), "222": ("80", "", "")})
    # the homeroom teacher also teaches a subject; that sheet stays a subject
    write_teacher_sheet(folder / "2.xlsx", "ט1", "כהן", "גב' כהן", "נביא", students,
                        {"111": ("95", "", "")})
    values = {"111": ("", "אחראית", "משתלבת יפה בכיתה")} if homeroom_values is None \
        else homeroom_values
    write_teacher_sheet(folder / "3.xlsx", "ט1", "כהן", "כהן", homeroom_subject, students, values)
    return build_class(discover_classes(tmp_path)[0])


def test_homeroom_report_is_kept_apart(tmp_path):
    result = _class_with_homeroom_report(tmp_path)
    rachel, sarah = result.reports
    assert [e.subject for e in rachel.entries] == ["חומש", "נביא"]
    assert rachel.homeroom_entry.teacher == "גב' כהן"
    assert rachel.homeroom_entry.impression == "משתלבת יפה בכיתה"
    assert sarah.homeroom_entry is None  # she wrote nothing about Sarah
    assert [s.subject for s in result.statuses] == ["חומש", "נביא", "חינוך"]


def test_homeroom_report_without_subject(tmp_path):
    result = _class_with_homeroom_report(tmp_path, homeroom_subject="")
    rachel = result.reports[0]
    assert rachel.homeroom_entry is not None
    assert [e.subject for e in rachel.entries] == ["חומש", "נביא"]
    assert "דו\"ח מחנכת" in [s.subject for s in result.statuses]
    assert not any("לא מולא מקצוע" in i.message for i in result.issues)


def test_homeroom_alone_is_enough_for_a_report(tmp_path):
    from student_report_generator.sample_data import write_teacher_sheet

    folder = tmp_path / "ט" / "ט1"
    write_teacher_sheet(folder / "1.xlsx", "ט1", "כהן", "כהן", "חינוך", [("רחל", "1")],
                        {"1": ("", "", "מצוינת")})
    result = build_class(discover_classes(tmp_path)[0])
    assert result.reports[0].homeroom_entry and not result.reports[0].entries
    assert not any("אף מורה" in i.message for i in result.issues)


def test_sample_homeroom_report(sample_root):
    classes = {c.name: c for c in discover_classes(sample_root)}
    t1 = build_class(classes["ט1"]).reports
    assert sum(r.homeroom_entry is not None for r in t1) == 10
    assert all(e.subject != "חינוך" for r in t1 for e in r.entries)
    # ט2 has no homeroom report, so nothing goes to the homeroom table
    assert all(r.homeroom_entry is None for r in build_class(classes["ט2"]).reports)
