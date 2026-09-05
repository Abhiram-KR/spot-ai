from app.models.wiki import WikiSummary


def wikipedia_to_summary(data):
    thumbnail = data.get("thumbnail") or {}
    original = data.get("originalimage") or {}
    image = original.get("source") or thumbnail.get("source")
    coordinates = data.get("coordinates") or {}
    content_urls = data.get("content_urls") or {}
    desktop_url = (content_urls.get("desktop") or {}).get("page")

    return WikiSummary(
        title=data.get("title", ""),
        description=data.get("description", ""),
        summary=data.get("extract", ""),
        image=image,
        images=[image] if image else [],
        latitude=coordinates.get("lat"),
        longitude=coordinates.get("lon"),
        article_url=desktop_url,
    )
