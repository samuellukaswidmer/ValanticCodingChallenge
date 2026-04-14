from src.normalization.currency import parse_chf_value
from src.normalization.dimensions import parse_dimensions_mm
from src.normalization.units import normalize_unit


def test_parse_dimensions_mm() -> None:
    assert parse_dimensions_mm("2440 x 1220 x 19 mm") == {"L": 2440.0, "B": 1220.0, "S": 19.0}


def test_parse_chf_value() -> None:
    assert parse_chf_value("CHF 2'795.00") == 2795.0


def test_normalize_unit() -> None:
    assert normalize_unit("Stück") == "STK"
