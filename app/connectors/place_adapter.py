from app.models.place import Place


def geoapify_to_place(feature):

    props = feature["properties"]

    return Place(

        id=props.get("place_id", ""),

        name=props.get("name", "Unknown"),

        category=props.get("categories", ["Unknown"])[0],

        address=props.get("formatted", ""),

        latitude=props.get("lat"),

        longitude=props.get("lon"),

        phone=props.get("contact", {}).get("phone"),

        website=props.get("website"),

        opening_hours=props.get("opening_hours")
        

    )
