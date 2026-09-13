import sys
from app.database.firebase import get_firestore_client
import requests
import time

db = get_firestore_client()

WIKI_API = "https://en.wikipedia.org/w/api.php"

def get_wiki_data(title):
    # Get coordinates and images
    params = {
        "action": "query",
        "format": "json",
        "prop": "coordinates|pageimages|images",
        "titles": title,
        "pithumbsize": 1000, # Get a decent sized thumbnail for cover
        "imlimit": "max"
    }
    headers = {"User-Agent": "SpotAI/1.0"}
    resp = requests.get(WIKI_API, params=params, headers=headers).json()
    pages = resp.get("query", {}).get("pages", {})
    
    if not pages or "-1" in pages:
        # Try searching if exact title fails
        search_params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": title,
            "srlimit": 1
        }
        search_resp = requests.get(WIKI_API, params=search_params, headers=headers).json()
        search_results = search_resp.get("query", {}).get("search", [])
        if not search_results:
            return None
        title = search_results[0]["title"]
        params["titles"] = title
        resp = requests.get(WIKI_API, params=params, headers=headers).json()
        pages = resp.get("query", {}).get("pages", {})
        if not pages or "-1" in pages:
            return None

    page = list(pages.values())[0]
    
    # Extract Coordinates
    lat, lon = None, None
    if "coordinates" in page:
        coords = page["coordinates"][0]
        lat, lon = coords["lat"], coords["lon"]
        
    # Extract Images
    # pageimages gives the main image thumbnail
    cover_image = None
    if "thumbnail" in page:
        cover_image = page["thumbnail"]["source"]
        
    # images gives a list of Image titles, we have to fetch their URLs
    images = []
    if cover_image:
        images.append(cover_image)
        
    if "images" in page:
        img_titles = [img["title"] for img in page["images"] if not img["title"].lower().endswith(('.svg', '.ogg', '.png'))]
        if img_titles:
            # Fetch URLs for these images
            img_params = {
                "action": "query",
                "format": "json",
                "prop": "imageinfo",
                "iiprop": "url",
                "titles": "|".join(img_titles[:10]) # batch up to 10
            }
            img_resp = requests.get(WIKI_API, params=img_params, headers=headers).json()
            img_pages = img_resp.get("query", {}).get("pages", {})
            for ipage in img_pages.values():
                if "imageinfo" in ipage:
                    url = ipage["imageinfo"][0]["url"]
                    if url not in images:
                        images.append(url)
                        
    # Extract nearby notable places using GeoSearch
    nearby = []
    if lat and lon:
        geo_params = {
            "action": "query",
            "format": "json",
            "list": "geosearch",
            "gscoord": f"{lat}|{lon}",
            "gsradius": 10000,
            "gslimit": 10
        }
        geo_resp = requests.get(WIKI_API, params=geo_params, headers=headers).json()
        geo_results = geo_resp.get("query", {}).get("geosearch", [])
        for g in geo_results:
            if g["title"].lower() != title.lower():
                dist_km = round(g["dist"] / 1000, 1)
                nearby.append({"name": g["title"], "distance_km": dist_km})
                
    return {
        "lat": lat,
        "lon": lon,
        "images": images[:5], # Keep top 5
        "nearby_attractions": nearby[:5]
    }

def process_all_places():
    places_ref = db.collection("places")
    docs = places_ref.get()
    
    for doc in docs:
        place_data = doc.to_dict()
        name = place_data.get("name")
        print(f"Processing {name}...")
        
        try:
            wiki_data = get_wiki_data(name)
        except Exception as e:
            print(f"  -> Error fetching data for {name}: {e}")
            time.sleep(2)
            continue
            
        if not wiki_data:
            print(f"  -> Could not find Wikipedia data for {name}")
            continue
            
        updates = {}
        if wiki_data["images"]:
            updates["images"] = wiki_data["images"]
            updates["coverImage"] = wiki_data["images"][0]
            print(f"  -> Found {len(wiki_data['images'])} accurate images")
            
        if wiki_data["lat"] and wiki_data["lon"]:
            from google.cloud.firestore import GeoPoint
            updates["geoPoint"] = GeoPoint(wiki_data["lat"], wiki_data["lon"])
            print(f"  -> Updated precise coordinates: {wiki_data['lat']}, {wiki_data['lon']}")
            
        if wiki_data["nearby_attractions"]:
            updates["nearby_attractions"] = wiki_data["nearby_attractions"]
            print(f"  -> Found {len(wiki_data['nearby_attractions'])} accurate nearby places")
            
        if updates:
            doc.reference.update(updates)
            print(f"  -> Successfully updated {name} in Firestore")
        
        time.sleep(1) # Be nice to Wiki API

if __name__ == "__main__":
    process_all_places()
