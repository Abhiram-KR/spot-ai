from app.constants import CATEGORY_MAPPING


def map_category(category: str):
    """Map a user-facing category name to the internal taxonomy code."""
    normalized = category.lower().strip()
    return CATEGORY_MAPPING.get(normalized)