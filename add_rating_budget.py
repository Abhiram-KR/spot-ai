import sys
from app.database.firebase import get_firestore_client
import random

db = get_firestore_client()

high_budget = ["Andaman", "Goa", "Ladakh", "Mumbai", "Srinagar", "Gulmarg", "Lakshadweep", "Munnar"]
low_budget = ["Hampi", "Varanasi", "Pushkar", "Rishikesh", "Khajuraho", "Bodh Gaya", "Gokarna", "Tirupati", "Puri"]

def get_budget(name):
    for h in high_budget:
        if h.lower() in name.lower():
            return f"Rs. {random.randint(20, 35)},000"
    for l in low_budget:
        if l.lower() in name.lower():
            return f"Rs. {random.randint(5, 10)},000"
    return f"Rs. {random.randint(11, 19)},000"

def get_rating():
    return round(random.uniform(4.3, 4.9), 1)

docs = db.collection("places").get()
count = 0
for doc in docs:
    name = doc.to_dict().get("name", "")
    budget = get_budget(name)
    rating = get_rating()
    db.collection("places").document(doc.id).update({
        "budget": budget,
        "rating": rating
    })
    print(f"Updated {name}: {rating} rating, {budget}")
    count += 1

print(f"Finished updating {count} places!")
