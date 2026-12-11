import math


def test_UT_010_decodes_known_polyline(call_source):
    result = call_source(
        "src/lib/directions.ts", "decodePolyline", "???_ibE_ibE_ibE"
    )
    assert result["error"] is None
    assert result["result"] == [
        {"latitude": 0, "longitude": 0},
        {"latitude": 0, "longitude": 1},
        {"latitude": 1, "longitude": 2},
    ]


def test_UT_011_empty_polyline_returns_empty_coordinates(call_source):
    result = call_source("src/lib/directions.ts", "decodePolyline", "")
    assert result["result"] == []


def test_UT_012_null_polyline_reports_native_type_error(call_source):
    result = call_source("src/lib/directions.ts", "decodePolyline", None)
    assert result["error"] == "Cannot read properties of null (reading 'length')"


def test_UT_013_route_key_rounds_nearby_endpoints(call_source):
    result = call_source(
        "src/lib/directions.ts",
        "buildRouteKey",
        {"latitude": 6.92711, "longitude": 79.86121},
        {"latitude": 7.12341, "longitude": 80.01231},
        "Main Street",
    )
    assert result["result"] == "6.927:79.861:7.123:80.012:Main Street"


def test_UT_014_route_key_uses_default_summary(call_source):
    result = call_source(
        "src/lib/directions.ts",
        "buildRouteKey",
        {"latitude": 0, "longitude": 0},
        {"latitude": 1, "longitude": 1},
        "",
    )
    assert result["result"] == "0.000:0.000:1.000:1.000:route"


def test_UT_015_distance_under_one_kilometre_is_rounded_metres(call_source):
    result = call_source("src/lib/directions.ts", "metersToDistanceText", 999.6)
    assert result["result"] == "1000m"


def test_UT_016_distance_at_one_kilometre_is_formatted_in_kilometres(call_source):
    result = call_source("src/lib/directions.ts", "metersToDistanceText", 1250)
    assert result["result"] == "1.3km"


def test_UT_017_haversine_zero_distance(call_source):
    point = {"latitude": 6.9271, "longitude": 79.8612}
    result = call_source("src/lib/geo.ts", "haversineMeters", point, point)
    assert result["result"] == 0


def test_UT_018_haversine_one_degree_equator(call_source):
    result = call_source(
        "src/lib/geo.ts",
        "haversineMeters",
        {"latitude": 0, "longitude": 0},
        {"latitude": 0, "longitude": 1},
    )
    assert math.isclose(result["result"], 111194.9266, rel_tol=1e-6)


def test_UT_019_identical_routes_have_full_overlap(call_source):
    path = [
        {"latitude": 6.9, "longitude": 79.8},
        {"latitude": 6.91, "longitude": 79.81},
    ]
    result = call_source("src/lib/geo.ts", "routeOverlap", path, path)
    assert result["result"] == 1


def test_UT_020_distant_routes_have_no_overlap(call_source):
    path = [
        {"latitude": 6.9, "longitude": 79.8},
        {"latitude": 6.91, "longitude": 79.81},
    ]
    other = [
        {"latitude": 8.0, "longitude": 81.0},
        {"latitude": 8.01, "longitude": 81.01},
    ]
    result = call_source("src/lib/geo.ts", "routeOverlap", path, other)
    assert result["result"] == 0


def test_UT_021_route_overlap_rejects_paths_with_fewer_than_two_points(call_source):
    result = call_source(
        "src/lib/geo.ts", "routeOverlap",
        [{"latitude": 6.9, "longitude": 79.8}], [],
    )
    assert result["result"] == 0


def test_UT_022_traffic_segments_classify_slow_pace_as_medium(call_source):
    route = {
        "durationInTrafficSeconds": 600,
        "durationSeconds": 600,
        "paceReferenceKmh": 45,
        "steps": [{
            "coordinates": [{"latitude": 6.9, "longitude": 79.8}],
            "distanceMeters": 4500,
            "durationSeconds": 600,
        }],
    }
    result = call_source("src/lib/directions.ts", "buildTrafficSegments", route)
    assert result["result"][0]["level"] == "medium"


def test_UT_023_traffic_segment_uses_worse_explicit_level(call_source):
    route = {
        "durationInTrafficSeconds": 120,
        "durationSeconds": 120,
        "paceReferenceKmh": 45,
        "steps": [{
            "coordinates": [{"latitude": 6.9, "longitude": 79.8}],
            "distanceMeters": 5000,
            "durationSeconds": 120,
            "trafficLevel": "high",
        }],
    }
    result = call_source("src/lib/directions.ts", "buildTrafficSegments", route)
    assert result["result"][0]["level"] == "high"


def test_UT_024_high_traffic_uses_danger_colour(call_source):
    result = call_source("src/theme/colors.ts", "trafficLevelColor", "high")
    assert result["result"] == "#E4372B"


def test_UT_025_unknown_traffic_level_falls_back_to_low_colour(call_source):
    result = call_source("src/theme/colors.ts", "trafficLevelColor", "unknown")
    assert result["result"] == "#3A6DFF"


def test_UT_026_short_place_query_does_not_call_provider(call_source):
    result = call_source(
        "src/lib/places.ts", "fetchPlaceSuggestions", " x ",
        fetch={"json": {"features": []}},
    )
    assert result["result"] == []
    assert result["fetchCalls"] == []


def test_UT_027_non_string_place_query_returns_trim_type_error(call_source):
    result = call_source("src/lib/places.ts", "fetchPlaceSuggestions", None)
    assert result["error"] == "Cannot read properties of null (reading 'trim')"


def test_UT_028_unknown_weather_code_uses_unknown_label(call_source):
    result = call_source("src/lib/weather.ts", "weatherCodeText", 999)
    assert result["result"] == "Unknown conditions"


def test_UT_029_long_polyline_decodes_all_coordinate_pairs(call_source):
    result = call_source("src/lib/directions.ts", "decodePolyline", "??" * 1000)
    assert result["error"] is None
    assert len(result["result"]) == 1000
