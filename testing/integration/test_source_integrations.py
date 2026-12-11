def _read(read_fixture, name):
    return read_fixture(name)


def test_IT_001_photon_lookup_maps_response_to_place_suggestion(call_source, read_fixture):
    fixture = _read(read_fixture, "photon.json")
    import os

    live = os.environ.get("RUN_LIVE_TESTS") == "1"
    result = call_source(
        "src/lib/places.ts",
        "fetchPlaceSuggestions",
        "Colombo",
        fetch=None if live else {"json": fixture},
        live=live,
    )
    assert result["error"] is None
    assert isinstance(result["result"], list) and result["result"]
    if live:
        assert isinstance(result["result"][0]["title"], str)
    else:
        assert result["fetchCalls"][0]["url"].startswith("https://photon.komoot.io/api/")
        assert result["result"][0]["title"] == "Colombo"
        assert result["result"][0]["id"] == "N1001"


def test_IT_002_photon_lookup_adds_nearby_position_bias(call_source, read_fixture):
    result = call_source(
        "src/lib/places.ts",
        "fetchPlaceSuggestions",
        "station",
        {"near": {"latitude": 6.9271, "longitude": 79.8612}},
        fetch={"json": _read(read_fixture, "photon.json")},
    )
    url = result["fetchCalls"][0]["url"]
    assert "lat=6.92710" in url
    assert "lon=79.86120" in url


def test_IT_003_photon_results_dedupe_same_title_and_subtitle(call_source):
    feature = {
        "geometry": {"coordinates": [79.86, 6.92]},
        "properties": {"name": "Central Station", "city": "Colombo", "osm_id": 44},
    }
    result = call_source(
        "src/lib/places.ts",
        "fetchPlaceSuggestions",
        "Central Station",
        fetch={"json": {"features": [feature, dict(feature, properties={**feature["properties"], "osm_id": 45})]}},
    )
    assert len(result["result"]) == 1


def test_IT_004_photon_http_error_uses_exact_status_message(call_source):
    result = call_source(
        "src/lib/places.ts",
        "fetchPlaceSuggestions",
        "Colombo",
        fetch={"status": 503, "json": {}},
    )
    assert result["error"] == "Place search failed: 503"


def test_IT_005_destination_resolution_uses_device_geocoder_fallback(call_source):
    result = call_source(
        "src/lib/places.ts",
        "resolveDestination",
        "  22 Main Street  ",
        {"latitude": 6.9, "longitude": 79.8},
        fetch={"json": {"features": []}},
        geocode=[{"latitude": 6.91, "longitude": 79.81}],
    )
    assert result["error"] is None
    assert result["result"]["id"] == "geocoded:6.91,79.81"
    assert result["result"]["title"] == "22 Main Street"
    assert result["geoCalls"] == ["22 Main Street"]


def test_IT_006_empty_destination_skips_photon_and_device_geocoder(call_source):
    result = call_source("src/lib/places.ts", "resolveDestination", "  ")
    assert result["result"] is None
    assert result["fetchCalls"] == []
    assert result["geoCalls"] == []


def test_IT_007_open_meteo_weather_response_classifies_rain(call_source, read_fixture):
    result = call_source(
        "src/lib/weather.ts",
        "fetchWeatherSnapshot",
        6.9271,
        79.8612,
        fetch={"json": _read(read_fixture, "open_meteo.json")},
    )
    assert result["result"] == {
        "temperatureC": 27.5,
        "windSpeedKmh": 12.4,
        "weatherCode": 61,
        "hazard": "rain",
    }
    assert result["fetchCalls"][0]["url"].startswith(
        "https://api.open-meteo.com/v1/forecast?"
    )


def test_IT_008_open_meteo_http_error_uses_exact_status_message(call_source):
    result = call_source(
        "src/lib/weather.ts",
        "fetchWeatherSnapshot",
        6.9,
        79.8,
        fetch={"status": 503, "json": {}},
    )
    assert result["error"] == "Weather request failed: 503"


def test_IT_009_osrm_response_maps_to_static_route_option(call_source, read_fixture):
    result = call_source(
        "src/lib/directions.ts",
        "fetchRouteOptions",
        {"latitude": 38.5, "longitude": -120.2},
        {"latitude": 43.252, "longitude": -126.453},
        "driving",
        fetch={"json": _read(read_fixture, "osrm.json")},
    )
    route = result["result"][0]
    assert route["summary"] == "Main Street"
    assert route["durationInTrafficSeconds"] == route["durationSeconds"]
    assert route["hasLiveTraffic"] is False
    assert route["hasTolls"] is None
    assert route["steps"][0]["instruction"] == "Head north on Main Street"


def test_IT_010_osrm_no_route_returns_empty_list(call_source):
    result = call_source(
        "src/lib/directions.ts",
        "fetchRouteOptions",
        {"latitude": 1, "longitude": 1},
        {"latitude": 2, "longitude": 2},
        fetch={"json": {"code": "NoRoute", "routes": []}},
    )
    assert result["result"] == []


def test_IT_011_osrm_error_code_includes_provider_message(call_source):
    result = call_source(
        "src/lib/directions.ts",
        "fetchRouteOptions",
        {"latitude": 1, "longitude": 1},
        {"latitude": 2, "longitude": 2},
        fetch={"json": {"code": "InvalidInput", "message": "Bad coordinates"}},
    )
    error = result["error"]
    assert error.startswith("Routing request failed: InvalidInput ")
    assert ord(error.split()[4]) == 0x2014
    assert error.endswith("Bad coordinates")


def test_IT_012_route_result_flows_into_traffic_segment_classification(call_source, read_fixture):
    route_result = call_source(
        "src/lib/directions.ts",
        "fetchRouteOptions",
        {"latitude": 38.5, "longitude": -120.2},
        {"latitude": 43.252, "longitude": -126.453},
        fetch={"json": _read(read_fixture, "osrm.json")},
    )
    segments = call_source(
        "src/lib/directions.ts", "buildTrafficSegments", route_result["result"][0]
    )
    assert segments["result"][0]["coordinates"]
    assert segments["result"][0]["level"] in ("low", "medium", "high")


def test_IT_013_supabase_recent_searches_dedupe_labels(call_source):
    rows = [
        {"id": "1", "label": "Colombo", "latitude": 6.9, "longitude": 79.8, "created_at": "t1"},
        {"id": "2", "label": " colombo ", "latitude": 6.9, "longitude": 79.8, "created_at": "t2"},
        {"id": "3", "label": "Galle", "latitude": 6.0, "longitude": 80.2, "created_at": "t3"},
    ]
    result = call_source(
        "src/lib/supabase.ts",
        "fetchRecentSearches",
        5,
        supabase={"tables": {"recent_searches": rows}},
    )
    assert [row["id"] for row in result["result"]] == ["1", "3"]
    assert result["serviceCalls"][0]["limit"] == 20


def test_IT_014_supabase_route_usage_converts_counts_to_numbers(call_source):
    result = call_source(
        "src/lib/supabase.ts",
        "fetchRouteUsageCounts",
        ["route-a", "route-b"],
        supabase={
            "rpcData": [
                {"route_hash": "route-a", "active_users": "3"},
                {"route_hash": "route-b", "active_users": 8},
            ]
        },
    )
    assert result["result"] == {"route-a": 3, "route-b": 8}
    assert result["serviceCalls"][0]["name"] == "route_usage_counts"


def test_IT_015_unsigned_incident_report_returns_auth_error(call_source):
    result = call_source(
        "src/lib/supabase.ts",
        "reportIncident",
        "hazard",
        6.9,
        79.8,
        "Road obstruction",
        supabase={"user": None},
    )
    assert result["error"] == "Must be signed in to report an incident."
