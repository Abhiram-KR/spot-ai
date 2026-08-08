from app.models.weather import Weather


def openweather_to_weather(data):

    return Weather(

        temperature=data["main"]["temp"],

        feels_like=data["main"]["feels_like"],

        humidity=data["main"]["humidity"],

        weather=data["weather"][0]["main"],

        description=data["weather"][0]["description"],

        wind_speed=data["wind"]["speed"]

    )