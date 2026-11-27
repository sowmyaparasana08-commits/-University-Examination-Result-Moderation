def calculate_grade(percentage, passed_all):
    """Assigns a letter grade based on percentage and overall pass status."""
    if not passed_all:
        return "F"
    if percentage >= 90:
        return "O"
    elif percentage >= 80:
        return "A+"
    elif percentage >= 70:
        return "A"
    elif percentage >= 60:
        return "B+"
    elif percentage >= 50:
        return "B"
    elif percentage >= 40:
        return "C"
    return "F"


def apply_subject_moderation(raw_marks, max_marks, pass_marks, grace_limit, bonus_marks):
    """
    Applies moderation rules to a single subject while enforcing [0, max_marks].

    Moderation Rules:
    1. If raw_marks is already >= pass_marks, apply optional subject bonus_marks
       (capped at max_marks).
    2. If raw_marks < pass_marks and within grace_limit of pass_marks
       (i.e. pass_marks - raw_marks <= grace_limit), grant enough grace marks
       to reach pass_marks (plus up to bonus_marks if allowed by grace_limit),
       never exceeding max_marks.
    3. Otherwise, no grace marks are added.
    """
    if max_marks <= 0 or raw_marks < 0 or raw_marks > max_marks:
        return raw_marks, 0.0, "Invalid marks range"

    if raw_marks >= pass_marks:
        moderated = min(float(max_marks), float(raw_marks) + float(bonus_marks))
        added = round(moderated - raw_marks, 2)
        reason = "Subject bonus applied" if added > 0 else "No moderation needed"
        return round(moderated, 2), added, reason

    shortfall = pass_marks - raw_marks
    if shortfall <= grace_limit:
        moderated = min(float(max_marks), float(pass_marks))
        added = round(moderated - raw_marks, 2)
        reason = f"Grace marks granted (shortfall {shortfall:.2f} <= {grace_limit:.2f})"
        return round(moderated, 2), added, reason

    return round(float(raw_marks), 2), 0.0, f"Shortfall {shortfall:.2f} exceeds grace limit {grace_limit:.2f}"


def moderate_student_result(student, subjects_config, grace_limit=5.0):
    """
    Processes all subjects for a student and compares original vs. moderated results.

    subjects_config format:
    {
        "SUB_CODE": {
            "name": "Subject Name",
            "max_marks": 100,
            "pass_marks": 40,
            "bonus_marks": 2
        }
    }
    """
    raw_marks_map = student.get("marks", {})
    subject_comparisons = []

    total_raw = 0.0
    total_mod = 0.0
    total_max = 0.0

    orig_all_passed = True
    mod_all_passed = True

    for sub_code, cfg in subjects_config.items():
        sub_name = cfg["name"]
        max_marks = cfg["max_marks"]
        pass_marks = cfg["pass_marks"]
        bonus_marks = cfg.get("bonus_marks", 0.0)

        raw = float(raw_marks_map.get(sub_code, 0.0))
        mod, added, note = apply_subject_moderation(
            raw_marks=raw,
            max_marks=max_marks,
            pass_marks=pass_marks,
            grace_limit=grace_limit,
            bonus_marks=bonus_marks,
        )

        # Ensure moderated marks strictly respect maximum mark constraint
        if mod > max_marks:
            mod = float(max_marks)
            added = round(mod - raw, 2)

        orig_passed = raw >= pass_marks
        mod_passed = mod >= pass_marks

        if not orig_passed:
            orig_all_passed = False
        if not mod_passed:
            mod_all_passed = False

        total_raw += raw
        total_mod += mod
        total_max += max_marks

        subject_comparisons.append({
            "code": sub_code,
            "name": sub_name,
            "raw": raw,
            "mod": mod,
            "added": added,
            "max_marks": max_marks,
            "pass_marks": pass_marks,
            "orig_status": "PASS" if orig_passed else "FAIL",
            "mod_status": "PASS" if mod_passed else "FAIL",
            "note": note,
        })

    orig_pct = (total_raw / total_max * 100.0) if total_max > 0 else 0.0
    mod_pct = (total_mod / total_max * 100.0) if total_max > 0 else 0.0

    orig_grade = calculate_grade(orig_pct, orig_all_passed)
    mod_grade = calculate_grade(mod_pct, mod_all_passed)

    return {
        "roll_no": student.get("roll_no", "N/A"),
        "name": student.get("name", "Unknown"),
        "subjects": subject_comparisons,
        "total_raw": round(total_raw, 2),
        "total_mod": round(total_mod, 2),
        "total_max": round(total_max, 2),
        "orig_pct": round(orig_pct, 2),
        "mod_pct": round(mod_pct, 2),
        "orig_overall": "PASS" if orig_all_passed else "FAIL",
        "mod_overall": "PASS" if mod_all_passed else "FAIL",
        "orig_grade": orig_grade,
        "mod_grade": mod_grade,
    }


def display_moderation_report(students, subjects_config, grace_limit=5.0):
    """Prints a side-by-side comparison of original and moderated results."""
    print("=" * 88)
    print("UNIVERSITY EXAMINATION RESULT MODERATION REPORT")
    print("=" * 88)

    for student in students:
        res = moderate_student_result(student, subjects_config, grace_limit=grace_limit)
        print(f"\nStudent: {res['name']} (Roll No: {res['roll_no']})")
        print("-" * 88)
        print(
            f"{'Subject':<24} | {'Max':>4} | {'Orig':>6} | {'Mod':>6} | "
            f"{'Diff':>6} | {'Orig->Mod Status':<15} | {'Notes'}"
        )
        print("-" * 88)

        for s in res["subjects"]:
            label = f"{s['code']} - {s['name']}"
            status_flow = f"{s['orig_status']} -> {s['mod_status']}"
            print(
                f"{label:<24} | {s['max_marks']:>4} | {s['raw']:>6.1f} | "
                f"{s['mod']:>6.1f} | {s['added']:>+6.1f} | {status_flow:<15} | {s['note']}"
            )

        print("-" * 88)
        pct_diff = round(res["mod_pct"] - res["orig_pct"], 2)
        print(
            f"Total Marks : Original = {res['total_raw']:.1f}/{res['total_max']:.1f} "
            f"({res['orig_pct']:.2f}%, Grade: {res['orig_grade']}, {res['orig_overall']})  ==>  "
            f"Moderated = {res['total_mod']:.1f}/{res['total_max']:.1f} "
            f"({res['mod_pct']:.2f}%, Grade: {res['mod_grade']}, {res['mod_overall']}) "
            f"[{pct_diff:+.2f}%]"
        )

    print("=" * 88)


if __name__ == "__main__":
    exam_subjects = {
        "CS201": {"name": "Python Prog", "max_marks": 100, "pass_marks": 40, "bonus_marks": 2},
        "MA202": {"name": "Linear Alg", "max_marks": 100, "pass_marks": 40, "bonus_marks": 0},
        "EC203": {"name": "Digital Sys", "max_marks": 100, "pass_marks": 40, "bonus_marks": 3},
        "HS204": {"name": "Tech Ethics", "max_marks": 50, "pass_marks": 20, "bonus_marks": 1},
    }

    student_records = [
        {
            "roll_no": "24CS011",
            "name": "Rohan Verma",
            "marks": {"CS201": 36.0, "MA202": 74.0, "EC203": 98.5, "HS204": 49.5},
        },
        {
            "roll_no": "24CS012",
            "name": "Divya Krishnan",
            "marks": {"CS201": 28.0, "MA202": 55.0, "EC203": 42.0, "HS204": 31.0},
        },
        {
            "roll_no": "24CS013",
            "name": "Aarav Patel",
            "marks": {"CS201": 88.0, "MA202": 91.0, "EC203": 85.0, "HS204": 45.0},
        },
    ]

    display_moderation_report(student_records, exam_subjects, grace_limit=5.0)
