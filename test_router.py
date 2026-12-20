import json
from wildfire_detection_router import WildfireDetectionRouter, haversine_km


def test_legacy_cases_compatibility():
    cases = json.load(open("wildfire_detection_router.cases.json"))["cases"]
    for c in cases:
        r = WildfireDetectionRouter()
        for step in c.get("setup", []):
            getattr(r, step["call"])(*step["args"])
        got = getattr(r, c["call"])(*c["args"])
        exp = c["expect"]
        if exp["type"] == "equals":
            assert got == exp["value"]
        elif exp["type"] == "field_equals":
            assert got[exp["field"]] == exp["value"]
        elif exp["type"] == "type":
            assert type(got).__name__ == exp["value"]


def test_fire_weather_physics():
    r = WildfireDetectionRouter()
    vpd_hot_dry = r.compute_vpd_kpa(42.0, 12.0)
    vpd_cool_humid = r.compute_vpd_kpa(22.0, 85.0)
    assert vpd_hot_dry > 6.5 and vpd_cool_humid < 0.5

    fwi_extreme = r.compute_fwi({"temp_c": 42, "humidity": 12, "smoke_ppm": 850, "wind_kmh": 35, "dry_days": 14})
    fwi_low = r.compute_fwi({"temp_c": 22, "humidity": 85, "smoke_ppm": 10, "wind_kmh": 5, "dry_days": 0})
    assert fwi_extreme > 75.0 and fwi_low < 15.0

    ros_steep = r.estimate_spread_rate_m_min(35, slope_deg=25, humidity=15)
    ros_flat = r.estimate_spread_rate_m_min(10, slope_deg=0, humidity=70)
    assert ros_steep > ros_flat * 3


def test_trinidad_spatial_dispatch():
    r = WildfireDetectionRouter()
    plan = r.dispatch_plan({"temp_c": 41, "humidity": 14, "smoke_ppm": 900, "wind_kmh": 30}, "Chaguanas")
    assert plan["risk"] == "HIGH_RISK"
    assert plan["primary_fire_station"]["name"] == "Chaguanas Fire Station"
    assert plan["primary_fire_station"]["distance_km"] == 0.0
    assert plan["forestry_unit"]["name"] == "Central Range Conservancy"

    tobago_plan = r.dispatch_plan({"temp_c": 38, "humidity": 18, "smoke_ppm": 600, "wind_kmh": 28}, "Scarborough")
    assert tobago_plan["primary_fire_station"]["name"] == "Scarborough Fire HQ"
