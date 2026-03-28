import httpx
import json

BASE_URL = "http://localhost:8007"

def test_wrapper():
    print("🚀 Starting Garage Mode Endpoint Tests...")

    # 1. Test Geocoding (San Antonio Riverwalk)
    print("\n--- Testing Geocoding ---")
    geo_resp = httpx.get(f"{BASE_URL}/geocode?lat=29.4241&lng=-98.4936")
    if geo_resp.status_code == 200:
        print(f"✅ Success: {geo_resp.json()['street']}")
    else:
        print(f"❌ Failed: {geo_resp.text}")

    # 2. Test Directions (Riverwalk to The Alamo)
    print("\n--- Testing Directions ---")
    params = {
        "origin": "29.4241,-98.4936",
        "destination": "29.4260,-98.4861",
        "waypoints": "29.4250,-98.4890"
    }
    dir_resp = httpx.get(f"{BASE_URL}/directions", params=params)
    if dir_resp.status_code == 200:
        route = dir_resp.json()
        print(f"✅ Success: Found {len(route['routes'][0]['legs'][0]['steps'])} steps")
    else:
        print(f"❌ Failed: {dir_resp.text}")

    # 3. Test Rate Limiter & Alert (Hit it 51 times)
    print("\n--- Testing Rate Limit & Resend Alert ---")
    print("Hitting endpoint until 429 triggers...")
    for i in range(55):
        r = httpx.get(f"{BASE_URL}/geocode?lat=29.4&lng=-98.4")
        if r.status_code == 429:
            print(f"✅ Alert Triggered at request {i+1}: {r.json()['error']}")
            print("📬 Check your email for the Resend notification.")
            break

if __name__ == "__main__":
    test_wrapper()