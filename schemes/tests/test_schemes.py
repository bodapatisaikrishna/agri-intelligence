"""Tests for the government scheme eligibility engine."""
from schemes.service import categorize, get_advisor


def _ids(out):
    return {s["id"] for s in out["eligible_schemes"]}


def test_category_boundaries():
    assert categorize(1.0) == "marginal"
    assert categorize(2.0) == "small"
    assert categorize(4.0) == "semi_medium"
    assert categorize(10.0) == "medium"
    assert categorize(11.0) == "large"


def test_income_tax_payer_excluded_from_pm_kisan():
    a = get_advisor()
    assert "pm_kisan" in _ids(a.eligible(1.0))
    assert "pm_kisan" not in _ids(a.eligible(1.0, is_income_tax_payer=True))


def test_insurance_only_when_requested_and_crop_present():
    a = get_advisor()
    assert "pmfby" not in _ids(a.eligible(1.0, crop="rice"))
    assert "pmfby" in _ids(a.eligible(1.0, crop="rice", wants_insurance=True))
    # PMFBY needs a crop even if insurance wanted.
    assert "pmfby" not in _ids(a.eligible(1.0, crop=None, wants_insurance=True))


def test_kcc_excluded_if_already_held():
    a = get_advisor()
    assert "kcc" in _ids(a.eligible(1.0))
    assert "kcc" not in _ids(a.eligible(1.0, has_kcc=True))


def test_small_farmer_priority_only_for_small_marginal():
    a = get_advisor()
    assert "small_farmer_support" in _ids(a.eligible(0.5))
    assert "small_farmer_support" not in _ids(a.eligible(8.0))


def test_every_matched_scheme_has_reason_and_url():
    a = get_advisor()
    for s in a.eligible(0.8, crop="rice", wants_insurance=True)["eligible_schemes"]:
        assert s["why_eligible"]
        assert s["url"].startswith("http")


def test_state_schemes_only_for_that_state():
    a = get_advisor()
    assert "rythu_bharosa" in _ids(a.eligible(1.0, state="Telangana"))
    assert "rythu_bharosa" not in _ids(a.eligible(1.0, state="Odisha"))
    assert "rythu_bharosa" not in _ids(a.eligible(1.0))


def test_scheme_states_are_real_states():
    from india.reference import places
    for s in get_advisor().schemes:
        assert s["eligibility"].get("state", "Telangana") in places()
