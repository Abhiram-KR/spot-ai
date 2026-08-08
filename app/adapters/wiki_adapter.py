from app.models.wiki import WikiSummary


def wikipedia_to_summary(data):

    image = None

    if "thumbnail" in data:
        image = data["thumbnail"]["source"]

    return WikiSummary(
        title=data.get("title", ""),
        description=data.get("description", ""),
        summary=data.get("extract", ""),
        image=image
    )