"""
Test suite for Spot AI Admin API endpoints.
"""

import base64
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_admin():
    print("--- 1. Testing GET /api/admin/stats ---")
    res = client.get("/api/admin/stats")
    assert res.status_code == 200, f"Stats failed: {res.text}"
    stats = res.json()
    print("Stats:", stats)
    assert stats["total_destinations"] > 0
    assert stats["total_images"] > 0

    print("\n--- 2. Testing GET /api/admin/destinations ---")
    res = client.get("/api/admin/destinations?limit=3")
    assert res.status_code == 200
    dests = res.json()
    print(f"Loaded {len(dests['destinations'])} destinations. Total: {dests['total']}")

    print("\n--- 3. Testing POST /api/admin/spot-generate for 'Khajuraho' ---")
    res = client.post("/api/admin/spot-generate", json={"name": "Khajuraho"})
    assert res.status_code == 200, f"Spot generate failed: {res.text}"
    data = res.json()["data"]
    print("Generated Name:", data["name"])
    print("Generated Location:", data["location"])
    print("Generated Category:", data["category"])
    print("Generated Coordinates:", data["latitude"], data["longitude"])
    print("Generated Places count:", len(data["placesToVisit"]))
    print("Generated Hotels count:", len(data["hotels"]))
    print("Generated Restaurants count:", len(data["restaurants"]))
    print("Cover image is empty (for user):", data["coverImage"] == "")
    print("Hero image is empty (for user):", data["heroImage"] == "")
    print("Images list is empty (for user):", data["images"] == [])
    assert data["coverImage"] == ""
    assert data["heroImage"] == ""
    assert data["images"] == []

    print("\n--- 4. Testing POST /api/admin/upload-image (1x1 transparent PNG) ---")
    # 1x1 transparent PNG base64
    sample_png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    res = client.post("/api/admin/upload-image", json={
        "destination_id": "test_dest",
        "filename": "test_sample.png",
        "data": f"data:image/png;base64,{sample_png}"
    })
    assert res.status_code == 200, f"Image upload failed: {res.text}"
    img_res = res.json()
    print("Upload result:", img_res)
    assert img_res["android_uri"].startswith("android.resource://com.echo.yatra/drawable/")

    print("\n--- 5. Testing PUT /api/admin/destinations/ajanta_ellora with heroImage ---")
    get_res = client.get("/api/admin/destinations/ajanta_ellora")
    assert get_res.status_code == 200
    cur_dest = get_res.json()["destination"]
    cur_dest["heroImage"] = "android.resource://com.echo.yatra/drawable/ajanta_ellora"
    put_res = client.put("/api/admin/destinations/ajanta_ellora", json=cur_dest)
    assert put_res.status_code == 200, f"PUT failed: {put_res.text}"
    saved_dest = put_res.json()["destination"]
    assert saved_dest["heroImage"] == "android.resource://com.echo.yatra/drawable/ajanta_ellora"
    print("Saved heroImage:", saved_dest["heroImage"])

    print("\n--- 6. Testing POST /api/admin/sync-room live status & checks ---")
    sync_res = client.post("/api/admin/sync-room")
    assert sync_res.status_code == 200
    sync_data = sync_res.json()
    print("Sync message:", sync_data["message"])
    print("Checks count:", len(sync_data["checks"]))
    assert sync_data["total_destinations"] > 0
    assert len(sync_data["checks"]) >= 4

    print("\n--- 7. Testing GET /admin portal HTML ---")
    res = client.get("/admin")
    assert res.status_code == 200
    assert "YATRA" in res.text
    assert "SPOT AI ADMIN" in res.text
    assert "syncConfirmationModal" in res.text
    print(f"Admin HTML served successfully ({len(res.text)} bytes).")

    print("\n==========================================")
    print("ALL ADMIN API TESTS PASSED SUCCESSFULLY! [OK]")
    print("==========================================")

if __name__ == "__main__":
    test_admin()
