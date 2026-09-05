import sys
from app.database.firebase import get_firestore_client
from app.connectors.pixabay_client import PixabayClient
import time

def main():
    db = get_firestore_client()
    pixabay = PixabayClient()
    
    places_ref = db.collection("places")
    docs = places_ref.stream()
    
    updated = 0
    skipped = 0
    
    for doc in docs:
        place_data = doc.to_dict()
        place_name = place_data.get("name")
        if not place_name:
            continue
            
        print(f"Fetching Pixabay images for {place_name}...")
        
        # Add slight delay to avoid hammering the API
        time.sleep(0.5)
        
        urls = pixabay.search_images(place_name, limit=5)
        
        if len(urls) < 5:
            print(f"  Only {len(urls)} found for '{place_name} travel destination'. Broadening search...")
            # Broaden search to just the place name without "travel destination"
            import requests
            from app.config import PIXABAY_API_KEY
            try:
                response = requests.get(
                    "https://pixabay.com/api/",
                    params={
                        "key": PIXABAY_API_KEY,
                        "q": place_name,
                        "image_type": "photo",
                        "orientation": "horizontal",
                        "safesearch": "true",
                        "per_page": 10,
                    },
                    timeout=10,
                )
                response.raise_for_status()
                for hit in response.json().get("hits", []):
                    img = hit.get("largeImageURL") or hit.get("webformatURL")
                    if img and img not in urls:
                        urls.append(img)
            except Exception as e:
                print(f"  Fallback failed: {e}")
        
        urls = urls[:5]
        
        # If we still don't have 5, fill the rest with generic Picsum to avoid breaking the UI expectations
        while len(urls) < 5:
            urls.append(f"https://picsum.photos/seed/{doc.id}{len(urls)}/800/600")
            
        if len(urls) > 0:
            doc.reference.update({
                "coverImage": urls[0],
                "image": urls[0],
                "images": urls
            })
            updated += 1
            print(f"  Updated {doc.id} with {len(urls)} images.")
        else:
            skipped += 1
            print(f"  Skipped {doc.id} - no images found.")

    print(f"Done! Updated {updated} places. Skipped {skipped}.")

if __name__ == "__main__":
    main()
