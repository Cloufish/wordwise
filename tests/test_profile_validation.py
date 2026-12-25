import pytest

from wordwise import fetcher

VALID = {
    "word_field": "Word",
    "frequency_field": "Frequency",
    "image_field": "Image",
    "image_search_field": "",
    "gender_field": "",
}


@pytest.mark.parametrize(
    "changes", [{}, {"gender_field": "Gender"}, {"image_search_field": "Word"}, {"image_search_field": "English"}]
)
def test_accepts_distinct_targets(changes):
    assert fetcher.field_conflict({**VALID, **changes}) is None


@pytest.mark.parametrize(
    "changes",
    [
        {"frequency_field": "Word"},
        {"image_field": "Word"},
        {"gender_field": "Word"},
        {"image_field": "Frequency"},
        {"gender_field": "Image"},
        {"image_search_field": "Image"},
    ],
)
def test_rejects_field_that_would_be_overwritten(changes):
    assert fetcher.field_conflict({**VALID, **changes})
