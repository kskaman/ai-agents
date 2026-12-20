import pytest

from task_operator.tools import ToolError
from task_operator.tools.weather import CityWeather, get_weather


def test_get_weather_known_city_is_case_insensitive():
    """City lookup ignores capitalisation and extra spaces, and returns a typed
    CityWeather record."""
    assert get_weather("  tokyo ") == CityWeather(
        city="Tokyo", temperature_f=71, conditions="clear", is_raining=False
    )


def test_rain_is_reported():
    """London's stub weather is light rain, so is_raining is True."""
    assert get_weather("London").is_raining is True


def test_get_weather_unknown_city_lists_known_cities():
    """An unknown city raises an error that tells the model which cities exist,
    so it can retry with a valid one."""
    with pytest.raises(ToolError, match="only known cities are"):
        get_weather("Atlantis")
