import os
import sys
from pathlib import Path
from typing import Optional, Tuple
import requests
from dotenv import load_dotenv

# Ensure project root is accessible
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

# UV Index thresholds per WHO standard
UV_THRESHOLDS = [
    (2,  "low",       0),
    (5,  "moderate",  1),
    (7,  "high",      2),
    (10, "very high", 3),
    (float("inf"), "extreme", 4),
]

PATCH_WARNING = (
    "⚠️  Vitiligo Warning: Depigmented patches lack melanin and have no natural "
    "UV protection. They are significantly more prone to sunburn and UV damage. "
    "Apply broad-spectrum SPF 50+ sunscreen to all patches, wear protective clothing, "
    "and avoid peak UV hours (10 am – 4 pm)."
)


def classify_uv_index(uvi: float) -> Tuple[str, Optional[str]]:
    """
    Classify a UV index value into a risk level using WHO thresholds.

    Returns:
        risk_level: 'low', 'moderate', 'high', 'very high', or 'extreme'
        warning: advisory message if risk level is high or above, else None
    """
    risk_level = "extreme"
    for upper, label, _ in UV_THRESHOLDS:
        if uvi <= upper:
            risk_level = label
            break

    warning: Optional[str] = None
    if risk_level in ("high", "very high", "extreme"):
        warning = PATCH_WARNING

    return risk_level, warning


def get_uv_by_coords(lat: float, lon: float, verbose: bool = False) -> dict:
    """
    Fetch current real-time UV index for given lat/lon.

    Primary Source: Open-Meteo Forecast API (Real-time hourly UV index based on current solar position).
    Fallback Source: OpenWeatherMap data/2.5/uvi (Legacy solar-noon peak endpoint).
    """
    uvi: Optional[float] = None
    source_name = "Open-Meteo"

    # Primary: Try Open-Meteo real-time UV API
    try:
        om_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=uv_index"
        resp = requests.get(om_url, timeout=8)
        resp.raise_for_status()
        om_data = resp.json()

        if verbose:
            print("[DEBUG] Open-Meteo Raw Response:", om_data)

        if "current" in om_data and "uv_index" in om_data["current"]:
            uvi = float(om_data["current"]["uv_index"])

    except Exception as err:
        if verbose:
            print(f"[DEBUG] Open-Meteo fetch failed ({err}), falling back to OWM...")

    # Fallback to OpenWeatherMap if Open-Meteo is unavailable
    if uvi is None:
        api_key = os.getenv("OPENWEATHER_API_KEY")
        if not api_key:
            raise EnvironmentError("OPENWEATHER_API_KEY not set in .env and Open-Meteo primary call failed.")

        owm_url = "https://api.openweathermap.org/data/2.5/uvi"
        params = {"lat": lat, "lon": lon, "appid": api_key}
        owm_resp = requests.get(owm_url, params=params, timeout=8)
        owm_resp.raise_for_status()
        owm_data = owm_resp.json()

        if verbose:
            print("[DEBUG] OpenWeatherMap Raw Response:", owm_data)

        uvi = float(owm_data.get("value", 0.0))
        source_name = "OpenWeatherMap (Solar-Noon Peak)"

    risk_level, warning = classify_uv_index(uvi)

    return {
        "lat": lat,
        "lon": lon,
        "uv_index": uvi,
        "risk_level": risk_level,
        "warning": warning,
        "source": source_name,
    }


def get_uv_by_city(city: str, verbose: bool = False) -> dict:
    """
    Fetch current UV index using a city name.
    Geocodes city name via OpenWeatherMap or Open-Meteo Geocoding, then fetches UV index.
    """
    api_key = os.getenv("OPENWEATHER_API_KEY")

    # Geocode via OWM if key is present
    if api_key:
        try:
            geo_url = "https://api.openweathermap.org/geo/1.0/direct"
            geo_params = {"q": city, "limit": 1, "appid": api_key}
            geo_resp = requests.get(geo_url, params=geo_params, timeout=8)
            geo_resp.raise_for_status()
            geo_data = geo_resp.json()

            if geo_data:
                lat = geo_data[0]["lat"]
                lon = geo_data[0]["lon"]
                resolved_city = geo_data[0].get("name", city)
                country = geo_data[0].get("country", "")

                res = get_uv_by_coords(lat, lon, verbose=verbose)
                res["city"] = f"{resolved_city}, {country}"
                return res
        except Exception as err:
            if verbose:
                print(f"[DEBUG] OWM Geocoding failed: {err}")

    # Fallback Geocoding via Open-Meteo
    om_geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
    om_geo_resp = requests.get(om_geo_url, timeout=8)
    om_geo_resp.raise_for_status()
    om_geo_data = om_geo_resp.json()

    if not om_geo_data.get("results"):
        raise ValueError(f"City '{city}' not found via Geocoding API.")

    lat = om_geo_data["results"][0]["latitude"]
    lon = om_geo_data["results"][0]["longitude"]
    resolved_name = om_geo_data["results"][0].get("name", city)
    country = om_geo_data["results"][0].get("country", "")

    res = get_uv_by_coords(lat, lon, verbose=verbose)
    res["city"] = f"{resolved_name}, {country}"
    return res
