"""Placeholder test to verify test infrastructure."""


def test_placeholder() -> None:
    """Placeholder test that always passes."""
    assert True


def test_sample_data_import() -> None:
    """Test that sample data can be imported."""
    from tests.fixtures.sample_data import SAMPLE_WOOL_DATA

    assert len(SAMPLE_WOOL_DATA) == 3
    assert SAMPLE_WOOL_DATA[0]["name"] == "Natura XL"
    assert SAMPLE_WOOL_DATA[0]["brand"] == "DMC"
