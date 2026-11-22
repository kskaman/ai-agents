"""Tool: current weather (a stub with canned data - no network call)."""

from pydantic import BaseModel, ConfigDict, Field

from task_operator.contracts import input_schema


class WeatherArgs(BaseModel):
    """Arguments for get_weather."""

    model_config = ConfigDict(extra="forbid")

    city: str = Field(min_length=1, max_length=100, description="City name, e.g. 'Tokyo'.")


class CityWeather(BaseModel):
    """What get_weather returns: the weather for one city."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    city: str = Field(description="City name")
    temperature_f: float = Field(description="Temperature in Fahrenheit")
    conditions: str = Field(description="Weather conditions, e.g. 'foggy', 'clear'")
    is_raining: bool = Field(description="Whether it is currently raining")


_WEATHER = {
    report.city.lower(): report
    for report in [
        CityWeather(city="San Francisco", temperature_f=62, conditions="foggy", is_raining=False),
        CityWeather(city="Tokyo", temperature_f=71, conditions="clear", is_raining=False),
        CityWeather(city="London", temperature_f=55, conditions="light rain", is_raining=True),
        CityWeather(city="New York", temperature_f=68, conditions="partly cloudy", is_raining=False),
    ]
}


def get_weather(city: str) -> CityWeather:
    """Return canned weather data for a known city."""
    weather = _WEATHER.get(city.strip().lower())
    if weather is None:
        known = ", ".join(report.city for report in _WEATHER.values())
        raise ValueError(f"No weather data for {city!r}. Known cities: {known}.")
    return weather


SCHEMA = {
    "name": "get_weather",
    "description": "Get the current weather (temperature in °F and conditions) for a city.",
    "input_schema": input_schema(WeatherArgs),
}
