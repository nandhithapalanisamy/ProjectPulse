import pytest

from app.api.reviews import REVIEW_RUBRICS
from app.schemas.review import IndividualEvaluation


def test_all_review_rubrics_are_exactly_100_and_seven_stages():
    assert set(REVIEW_RUBRICS) == set(range(7))
    assert all(sum(max_marks for _, max_marks in criteria) == 100 for criteria in REVIEW_RUBRICS.values())


def test_individual_total_is_derived_and_passed_from_cutoff():
    evaluation = IndividualEvaluation(
        student_id="student-1",
        student_name="Student One",
        cutoff=50,
        criteria=[
            {"name": name, "max_marks": max_marks, "awarded_marks": max_marks / 2}
            for name, max_marks in REVIEW_RUBRICS[0]
        ],
    )
    assert evaluation.total_score == 50
    assert evaluation.passed is True


def test_individual_marks_cannot_exceed_criterion_maximum():
    with pytest.raises(ValueError):
        IndividualEvaluation(
            student_id="student-1",
            student_name="Student One",
            criteria=[
                {"name": name, "max_marks": max_marks, "awarded_marks": max_marks + (1 if index == 0 else 0)}
                for index, (name, max_marks) in enumerate(REVIEW_RUBRICS[0])
            ],
        )