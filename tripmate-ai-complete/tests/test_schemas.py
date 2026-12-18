import pytest
from pydantic import ValidationError

from app.schemas import ParsedRequest, TripRequest


def test_query_whitespace_is_collapsed():
    assert TripRequest(query="  Plan   a trip   to Rome  ").query == "Plan a trip to Rome"


@pytest.mark.parametrize("query", ["", "short", "         x         "])
def test_short_queries_rejected(query):
    with pytest.raises(ValidationError):
        TripRequest(query=query)


def test_long_query_rejected():
    with pytest.raises(ValidationError):
        TripRequest(query="a" * 2001)


def test_blank_thread_becomes_none():
    assert TripRequest(query="Plan a trip to Rome", thread_id="  ").thread_id is None


@pytest.mark.parametrize("bad", ["short", "has space in it", "semi;colon;;", "x" * 65])
def test_bad_thread_ids_rejected(bad):
    with pytest.raises(ValidationError):
        TripRequest(query="Plan a trip to Rome", thread_id=bad)


def test_dates_derive_num_days():
    r = ParsedRequest(destination_city="Rome", start_date="2027-01-10", end_date="2027-01-13")
    assert r.num_days == 4


def test_num_days_derives_end_date():
    r = ParsedRequest(destination_city="Rome", start_date="2027-01-10", num_days=3)
    assert str(r.end_date) == "2027-01-12"


def test_default_days_is_three():
    assert ParsedRequest(destination_city="Rome").num_days == 3


def test_end_before_start_rejected():
    with pytest.raises(ValidationError):
        ParsedRequest(destination_city="Rome", start_date="2027-01-10", end_date="2027-01-01")


def test_too_long_trip_rejected():
    with pytest.raises(ValidationError):
        ParsedRequest(destination_city="Rome", num_days=22)


def test_destination_required():
    with pytest.raises(ValidationError):
        ParsedRequest(destination_city="   ")


@pytest.mark.parametrize("raw,expected", [("del", "DEL"), (" cdg ", "CDG"), ("Delhi", None), ("D3L", None), (None, None)])
def test_iata_cleaning(raw, expected):
    assert ParsedRequest(destination_city="Rome", origin_iata=raw).origin_iata == expected


def test_traveller_limits():
    assert ParsedRequest(destination_city="Rome", travelers=0).travelers == 1  # LLM said 0
    with pytest.raises(ValidationError):
        ParsedRequest(destination_city="Rome", travelers=21)


def test_llm_blanks_and_zeros_are_treated_as_unknown():
    r = ParsedRequest(destination_city="Rome", start_date="", end_date=" ", num_days=0, budget_amount=0)
    assert r.start_date is None and r.end_date is None and r.budget_amount is None and r.num_days == 3


def test_garbage_budget_is_ignored():
    assert ParsedRequest(destination_city="Rome", budget_amount="lots").budget_amount is None


def test_bad_currency_defaults_to_usd():
    assert ParsedRequest(destination_city="Rome", currency="rupees").currency == "USD"
