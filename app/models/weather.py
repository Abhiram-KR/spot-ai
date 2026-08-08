from dataclasses import dataclass


@dataclass
class Weather:

    temperature: float

    feels_like: float

    humidity: int

    weather: str

    description: str

    wind_speed: float