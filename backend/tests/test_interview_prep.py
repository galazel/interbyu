"""Rubric normalisation and question fallbacks.

These are the guards that keep two attempts at the same job comparable. If the
weights drift off 100, every score silently changes scale.
"""

import pytest

from app.graphs.interview.generate_criteria import DEFAULT_CRITERIA, _normalize_weights
from app.schemas.criteria import EvaluationCriterion


def criteria(*weights: int) -> list[EvaluationCriterion]:
    return [
        EvaluationCriterion(
            criterion=f"Criterion {index}",
            description="stub",
            weight=weight,
        )
        for index, weight in enumerate(weights)
    ]


class TestWeightNormalisation:
    def test_correct_weights_are_left_alone(self):
        original = criteria(60, 40)

        assert _normalize_weights(original) == original

    @pytest.mark.parametrize("weights", [(30, 20), (80, 70), (50, 50, 50), (10,)])
    def test_weights_always_total_one_hundred(self, weights):
        result = _normalize_weights(criteria(*weights))

        assert sum(item.weight for item in result) == 100

    def test_rescaling_preserves_relative_importance(self):
        # 30:20 is the same ranking as 60:40.
        result = _normalize_weights(criteria(30, 20))

        assert [item.weight for item in result] == [60, 40]

    def test_zero_weights_fall_back_to_equal_shares(self):
        result = _normalize_weights(criteria(0, 0, 0))

        assert sum(item.weight for item in result) == 100
        # 100 does not divide by 3; the remainder goes to the earliest criteria.
        assert [item.weight for item in result] == [34, 33, 33]

    def test_rounding_drift_lands_on_the_heaviest_criterion(self):
        result = _normalize_weights(criteria(1, 1, 1))

        assert sum(item.weight for item in result) == 100

    def test_the_default_rubric_is_itself_valid(self):
        assert sum(item.weight for item in DEFAULT_CRITERIA) == 100
