"""Unit tests for the customer search glob -> ILIKE translation (GEN-014).

The user-facing syntax is documented in the UI: `*` matches any run of
characters, `?` exactly one; `%`/`_`/`\\` typed literally are escaped. A
term with no wildcard means "contains".
"""

import pytest

import app as app_module


@pytest.mark.parametrize(
    "term,expected",
    [
        ("Sm*", "%Sm%"),  # UT-028: contains "Sm"
        ("O*-Bri", "%O%-Bri%"),  # ticket example, expressed with *
        ("S?ith", "%S_ith%"),  # single-character wildcard
        ("Sm", "%Sm%"),  # bare term = contains
        ("", None),
        ("   ", None),
        (None, None),
        ("100% Co", "%100\\% Co%"),  # literal % escaped, then wrapped
        ("under_score", "%under\\_score%"),  # literal _ escaped
        ("a\\b", "%a\\\\b%"),  # literal backslash escaped
    ],
    ids=[
        "star",
        "star_middle",
        "question",
        "contains",
        "empty",
        "whitespace",
        "none",
        "literal_percent",
        "literal_underscore",
        "literal_backslash",
    ],
)
def test_build_search_pattern(term, expected):
    assert app_module._build_search_pattern(term) == expected
