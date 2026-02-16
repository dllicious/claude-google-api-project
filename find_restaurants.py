import requests
import json
import csv
import time
from typing import List, Dict, Optional

# ============================================
# Configuration
# ============================================

with open('keys.json', 'r') as jf:
    API_KEY = json.load(jf)["MAP_PROJECT_KEY"]
BASE_URL = "https://maps.googleapis.com/maps/api/place"

# ============================================
# Core Functions
# ============================================

def search_restaurants(location: str, radius: int = 5500) -> List[Dict]:
    """
    Search for restaurants near a location.
    
    Args:
        location: "lat,lng" format (e.g., "40.7128,-74.0060")
        radius: Search radius in meters (max 50000)
    
    Returns:
        List of restaurant objects from Places API
    """
    url = f"{BASE_URL}/nearbysearch/json"
    params = {
        "location": location,
        "radius": radius,
        "type": "restaurant",
        "key": API_KEY
    }
    
    results = []
    page_count = 0
    
    while True:
        print(f"Fetching page {page_count + 1}...")
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Check for API errors
            if data.get("status") not in ["OK", "ZERO_RESULTS"]:
                print(f"API Error: {data.get('status')} - {data.get('error_message', 'No message')}")
                break
            
            # Add results from this page
            page_results = data.get("results", [])
            results.extend(page_results)
            print(f"  Found {len(page_results)} restaurants")
            
            # Check if there's another page
            next_page_token = data.get("next_page_token")
            if not next_page_token:
                break
            
            # Google requires a short delay before using next_page_token
            print("  Waiting for next page token to activate...")
            time.sleep(2)
            
            # Set up next request
            params = {"pagetoken": next_page_token, "key": API_KEY}
            page_count += 1
            
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            break
    
    print(f"\nTotal restaurants found: {len(results)}")
    return results


def get_place_details(place_id: str) -> Optional[Dict]:
    """
    Fetch detailed info for a specific place.
    
    Args:
        place_id: Google Place ID
    
    Returns:
        Dictionary with place details or None if failed
    """
    url = f"{BASE_URL}/details/json"
    params = {
        "place_id": place_id,
        "fields": "name,formatted_phone_number,formatted_address,rating,price_level,website,opening_hours",
        "key": API_KEY
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") == "OK":
            return data.get("result", {})
        else:
            print(f"  x Details failed for {place_id}: {data.get('status')}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"  x Request error: {e}")
        return None


def fetch_all_details(restaurants: List[Dict]) -> List[Dict]:
    """
    Fetch detailed info for all restaurants with progress tracking.
    
    Args:
        restaurants: List of basic restaurant data from search
    
    Returns:
        List of enriched restaurant data
    """
    detailed_restaurants = []
    total = len(restaurants)
    
    print(f"\nFetching details for {total} restaurants...")
    
    for i, restaurant in enumerate(restaurants, 1):
        place_id = restaurant.get("place_id")
        name = restaurant.get("name", "Unknown")
        
        print(f"[{i}/{total}] {name}...", end=" ")
        
        details = get_place_details(place_id)
        
        if details:
            # Merge basic info with detailed info
            combined = {
                "name": details.get("name", name),
                "phone": details.get("formatted_phone_number", "N/A"),
                "address": details.get("formatted_address", "N/A"),
                "rating": details.get("rating", "N/A"),
                "price_level": details.get("price_level", "N/A"),
                "website": details.get("website", "N/A"),
                "place_id": place_id
            }
            detailed_restaurants.append(combined)
            print("ok")
        else:
            print("x (skipped)")
        
        # Rate limiting: ~10 requests per second max
        time.sleep(0.1)
    
    return detailed_restaurants


def save_to_csv(restaurants: List[Dict], filename: str = "restaurants.csv"):
    """
    Save restaurant data to CSV file.
    
    Args:
        restaurants: List of restaurant dictionaries
        filename: Output CSV filename
    """
    if not restaurants:
        print("No data to save!")
        return
    
    # Define column order
    fieldnames = ["name", "phone", "address", "rating", "price_level", "website", "place_id"]
    
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(restaurants)
    
    print(f"\n Saved {len(restaurants)} restaurants to {filename}")


# ============================================
# Main Execution
# ============================================

def main():
    """
    Main function - customize your search here!
    """
    # Example: Search near NYC Times Square
    # Get coordinates from: https://www.latlong.net/
    LOCATION = "40.7128,-74.0060"  # lat,lng format
    RADIUS = 5500  # 5.5km radius
    
    print("=" * 50)
    print("Restaurant Scraper - Google Places API")
    print("=" * 50)
    
    print(f"Loaded key: {API_KEY[:10]}...")

    # Step 1: Search for restaurants
    restaurants = search_restaurants(LOCATION, RADIUS)
    
    if not restaurants:
        print("No restaurants found. Check your API key and location.")
        return
    
    # Step 2: Get detailed info for each
    detailed = fetch_all_details(restaurants)
    
    # Step 3: Save to CSV
    save_to_csv(detailed)
    
    print("\nDone!")


if __name__ == "__main__":
    main()