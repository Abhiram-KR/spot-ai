from app.models.wiki import WikiSummary


def wikipedia_to_summary(data):
    coordinates = data.get("coordinates") or {}
    content_urls = data.get("content_urls") or {}
    desktop_url = (content_urls.get("desktop") or {}).get("page")

    return WikiSummary(
        title=data.get("title", ""),
        description=data.get("description", ""),
        summary=data.get("extract", ""),
        latitude=coordinates.get("lat"),
        longitude=coordinates.get("lon"),
        article_url=desktop_url,
    )
