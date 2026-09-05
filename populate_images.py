import json
import urllib.request
import urllib.parse
from pathlib import Path
from import_places import import_places

def get_images(query):
    req = urllib.request.Request(
        f'https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url&format=json',
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    try:
        res = urllib.request.urlopen(req).read()
        data = json.loads(res)
        pages = data.get('query', {}).get('pages', {})
        urls = []
        for page in pages.values():
            if 'imageinfo' in page:
                # Remove tracking query params from Wikimedia URLs
                url = page['imageinfo'][0]['url']
                if '?' in url:
                    url = url.split('?')[0]
                urls.append(url)
        return urls
    except Exception as e:
        print(f"Error fetching images for {query}: {e}")
        return []

def main():
    places_path = Path("data/places.json")
    with open(places_path, "r", encoding="utf-8") as f:
        places_data = json.load(f)

    # Some versions of places.json have a top level "places" key, some just dictionary of IDs.
    if "places" in places_data:
        places_dict = places_data["places"]
    else:
        places_dict = places_data

    updated = 0
    for place_id, place in places_dict.items():
        if not isinstance(place, dict):
            continue
            
        existing_images = place.get("images", [])
        existing_cover = place.get("coverImage")
        
        # Skip if already has images and no picsum (e.g. Ranipuram)
        is_picsum = any("picsum.photos" in img for img in existing_images)
        if len(existing_images) >= 4 and existing_cover and not is_picsum:
            print(f"Skipping {place['name']} - already has real images.")
            continue
            
        print(f"Fetching images for {place['name']}...")
        
        # Try specific search first
        query = f"{place['name']} {place.get('state', '')} tourism"
        import time
        time.sleep(4) # Avoid rate limits
        urls = get_images(query)
        
        if len(urls) < 5:
            # Fallback to broader search
            time.sleep(4)
            more_urls = get_images(place['name'])
            urls.extend(more_urls)
            # Remove duplicates while preserving order
            urls = list(dict.fromkeys(urls))
            
        if len(urls) == 0:
            print(f"Warning: No images found for {place['name']}")
            # Use Picsum fallback so it's never empty
            urls = [
                f"https://picsum.photos/seed/{place_id}1/800/600",
                f"https://picsum.photos/seed/{place_id}2/800/600",
                f"https://picsum.photos/seed/{place_id}3/800/600",
                f"https://picsum.photos/seed/{place_id}4/800/600",
                f"https://picsum.photos/seed/{place_id}5/800/600"
            ]

        # Fill up to 5 if needed
        while len(urls) < 5:
            urls.append(f"https://picsum.photos/seed/{place_id}{len(urls)}/800/600")

        urls = urls[:5]
        
        place["coverImage"] = urls[0]
        place["image"] = urls[0]
        place["images"] = urls
        updated += 1
        print(f"Added {len(urls)} images to {place['name']}")

    if updated > 0:
        # Save back to file
        with open(places_path, "w", encoding="utf-8") as f:
            json.dump(places_data, f, indent=2)
            
        print("Pushing updates to Firestore...")
        import_places(places_path)
        print("Done!")
    else:
        print("No places needed updating.")

if __name__ == "__main__":
    main()
