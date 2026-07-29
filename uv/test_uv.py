import json
import os
import sys
from pathlib import Path
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from uv.uv_alert import classify_uv_index, get_uv_by_coords


def test_classify_thresholds() -> None:
    """Unit-test UV classification logic without any API call."""
    cases = [
        (0.5,  "low"),
        (2.0,  "low"),
        (3.0,  "moderate"),
        (5.0,  "moderate"),
        (6.0,  "high"),
        (7.0,  "high"),
        (8.0,  "very high"),
        (10.0, "very high"),
        (11.0, "extreme"),
        (14.0, "extreme"),
    ]
    print("--- Classification Threshold Tests ---")
    all_passed = True
    for uvi, expected in cases:
        level, warning = classify_uv_index(uvi)
        status = "✅" if level == expected else "❌"
        if level != expected:
            all_passed = False
        print(f"  {status} UVI {uvi:4.1f} → {level} (expected {expected})")
    print(f"All threshold tests {'passed' if all_passed else 'FAILED'}.\n")


def debug_owm_raw_response(lat: float, lon: float) -> None:
    """Fetch and print raw JSON response from OWM data/2.5/uvi endpoint for inspection."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    print(f"--- Debug Raw OpenWeatherMap data/2.5/uvi Response (lat={lat}, lon={lon}) ---")
    if not api_key:
        print("OPENWEATHER_API_KEY not set.")
        return

    url = "https://api.openweathermap.org/data/2.5/uvi"
    try:
        r = requests.get(url, params={"lat": lat, "lon": lon, "appid": api_key}, timeout=8)
        print(f"HTTP Status: {r.status_code}")
        raw_json = r.json()
        print("Raw JSON Body:")
        print(json.dumps(raw_json, indent=2))
        print(f"--> Notice 'date_iso': {raw_json.get('date_iso')} and 'value': {raw_json.get('value')}")
        print("--> ROOT CAUSE: OWM legacy data/2.5/uvi returns solar-noon 12:00 UTC peak, NOT current local real-time UVI.\n")
    except Exception as e:
        print(f"OWM Debug Fetch failed: {e}\n")


def test_live_uv_by_coords(lat: float = 18.5679, lon: float = 73.9143, label: str = "Pune, India") -> None:
    """Fetch live UV index for given coordinates and print full result."""
    print(f"--- Live UV Alert Test: {label} (lat={lat}, lon={lon}) ---")
    try:
        result = get_uv_by_coords(lat, lon, verbose=True)

        print(f"Data Source: {result.get('source', 'Unknown')}")
        print(f"Coords     : {result['lat']:.4f}°N, {result['lon']:.4f}°E")
        print(f"UV Index   : {result['uv_index']}")
        print(f"Risk Level : {result['risk_level'].upper()}")

        if result["warning"]:
            print(f"\n{result['warning']}")
        else:
            print("\nNo special vitiligo patch warning at this UV level.")

    except Exception as e:
        print(f"Live API test failed: {e}")
        print("(Check network access and API credentials)")

    print()


if __name__ == "__main__":
    test_classify_thresholds()
    debug_owm_raw_response(18.5679, 73.9143)
    test_live_uv_by_coords(lat=18.5679, lon=73.9143, label="Pune, India")
