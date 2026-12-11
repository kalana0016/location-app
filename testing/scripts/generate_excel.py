import csv
import json
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "testing" / "reports"
sys.path.insert(0, str(ROOT))
from testing.case_catalog import API_CASES, INTEGRATION_CASES, UNIT_CASES

UNIT_HEADERS = [
    "Test Case ID", "Test Description", "Test Steps", "Test Data",
    "Expected Result", "Actual Result", "Status",
]
API_HEADERS = [
    "Test Case ID", "API Endpoint", "Test Scenario", "Test Steps",
    "Expected Result", "Actual Result", "Status (Pass/Fail)",
]
INTEGRATION_HEADERS = [
    "Test Case ID", "Test Name", "Description", "Test Steps", "Test Data",
    "Expected Results", "Actual Results", "Status",
]


def test_results():
    path = REPORTS / "test-results.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def unit_rows(results):
    rows = []
    for case in UNIT_CASES:
        case_id, description, steps, data, expected, default_status, default_actual = case
        result = results.get(case_id.replace("-", "_"))
        status = result["status"] if result else default_status
        actual = result["actual"] if result else default_actual
        rows.append([case_id, description, steps, data, expected, actual, status])
    return rows


def integration_rows(results):
    rows = []
    for case in INTEGRATION_CASES:
        case_id, name, description, steps, data, expected, default_status, default_actual = case
        result = results.get(case_id.replace("-", "_"))
        status = result["status"] if result else default_status
        actual = result["actual"] if result else default_actual
        rows.append([case_id, name, description, steps, data, expected, actual, status])
    return rows


def write_csv(name, headers, rows):
    with (REPORTS / name).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def add_sheet(workbook, name, headers, rows, header_color):
    sheet = workbook.create_sheet(name)
    sheet.append(headers)
    for row in rows:
        sheet.append(row)

    header_fill = PatternFill("solid", fgColor=header_color)
    header_font = Font(color="FFFFFF", bold=True)
    status_fill = PatternFill("solid", fgColor="FFF2CC")
    border_side = Side(style="thin", color="B7C9C2")
    border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = border
        row[-1].fill = status_fill

    widths = {
        "Unit Testing": [14, 30, 34, 26, 42, 42, 20],
        "Backend API Testing": [14, 33, 32, 38, 48, 42, 20],
        "Integration Testing": [14, 28, 34, 38, 27, 44, 42, 20],
    }[name]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    status_column = len(headers)
    status_letter = chr(64 + status_column)
    validation = DataValidation(
        type="list",
        formula1='"Pass,Fail,Not Run (manual),Not Applicable"',
        allow_blank=False,
    )
    validation.error = "Choose Pass, Fail, Not Run (manual), or Not Applicable."
    validation.errorTitle = "Invalid status"
    sheet.add_data_validation(validation)
    validation.add(f"{status_letter}2:{status_letter}{sheet.max_row}")
    return sheet


def add_status_sheet(workbook, units, apis, integrations):
    sheet = workbook.create_sheet("Test Summary", 0)
    sheet.sheet_view.showGridLines = False
    sheet["A1"] = "Safe To Go - Test Execution Summary"
    sheet["A1"].font = Font(size=16, bold=True, color="FFFFFF")
    sheet["A1"].fill = PatternFill("solid", fgColor="1F4E78")
    sheet.merge_cells("A1:F1")

    sheet["A3"] = "Generated"
    sheet["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    sheet["A4"] = "Application"
    sheet["B4"] = "Safe To Go / TrafficPilot"
    sheet["A5"] = "Test Environment"
    sheet["B5"] = "Python pytest with TypeScript bridge"

    sheet["A7"] = "Category"
    sheet["B7"] = "Total"
    sheet["C7"] = "Pass"
    sheet["D7"] = "Fail"
    sheet["E7"] = "Not Run"
    sheet["F7"] = "Not Applicable"
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in sheet[7]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    categories = [
        ("Unit Testing", units),
        ("Backend API Testing", apis),
        ("Integration Testing", integrations),
    ]
    for row_number, (category, rows) in enumerate(categories, start=8):
        statuses = [row[-1] for row in rows]
        sheet.cell(row_number, 1, category)
        sheet.cell(row_number, 2, len(rows))
        sheet.cell(row_number, 3, sum(status == "Pass" for status in statuses))
        sheet.cell(row_number, 4, sum(status == "Fail" for status in statuses))
        sheet.cell(row_number, 5, sum(status.startswith("Not Run") for status in statuses))
        sheet.cell(row_number, 6, sum(status == "Not Applicable" for status in statuses))

    all_rows = units + apis + integrations
    sheet["A12"] = "Overall"
    sheet["B12"] = len(all_rows)
    sheet["C12"] = sum(row[-1] == "Pass" for row in all_rows)
    sheet["D12"] = sum(row[-1] == "Fail" for row in all_rows)
    sheet["E12"] = sum(row[-1].startswith("Not Run") for row in all_rows)
    sheet["F12"] = sum(row[-1] == "Not Applicable" for row in all_rows)
    for cell in sheet[12]:
        cell.font = Font(bold=True)

    for column, width in zip("ABCDEF", [28, 12, 12, 12, 14, 18]):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "A7"
    return sheet


def add_test_data_sheet(workbook):
    sheet = workbook.create_sheet("Test Data")
    headers = [
        "Data ID", "Provider / Module", "Scenario", "Input",
        "Mock / Fixture Value", "Expected Result", "Fixture File",
    ]
    sheet.append(headers)
    rows = [
        ["TD-001", "Photon", "Place lookup success", "q=Colombo; limit=5; lang=en",
         '{"features":[{"properties":{"osm_id":1001,"osm_type":"N","name":"Colombo"}}]}',
         "PlaceSuggestion id=N1001, title=Colombo", "testing/test_data/photon.json"],
        ["TD-002", "Photon", "Nearby position bias", "q=station; lat=6.9271; lon=79.8612",
         "Mock HTTP JSON feature list", "URL contains lat=6.92710 and lon=79.86120",
         "testing/test_data/photon.json"],
        ["TD-003", "Photon", "HTTP failure", "q=Colombo", "HTTP status=503",
         "Place search failed: 503", "Inline mock"],
        ["TD-004", "Open-Meteo", "Rain weather snapshot", "lat=6.9271; lon=79.8612",
         '{"temperature_2m":27.5,"weather_code":61,"wind_speed_10m":12.4}',
         "27.5 C, 12.4 km/h, hazard=rain", "testing/test_data/open_meteo.json"],
        ["TD-005", "Open-Meteo", "HTTP failure", "lat=6.9; lon=79.8", "HTTP status=503",
         "Weather request failed: 503", "Inline mock"],
        ["TD-006", "OSRM", "Route success", "origin=38.5,-120.2; destination=43.252,-126.453",
         "OSRM code=Ok; encoded polyline; distance=1500; duration=120",
         "summary=Main Street; static ETA", "testing/test_data/osrm.json"],
        ["TD-007", "OSRM", "No route", "origin=1,1; destination=2,2", "code=NoRoute; routes=[]",
         "Empty route array", "Inline mock"],
        ["TD-008", "OSRM", "Invalid input", "origin=1,1; destination=2,2",
         "code=InvalidInput; message=Bad coordinates",
         "Routing request failed: InvalidInput - Bad coordinates", "Inline mock"],
        ["TD-009", "Directions", "Polyline decoding", "???_ibE_ibE_ibE",
         "Precision-5 encoded polyline", "0,0; 0,1; 1,2", "Inline fixture"],
        ["TD-010", "Geo", "Zero distance", "point=(6.9271,79.8612); same point",
         "Same latitude and longitude twice", "0 metres", "Inline mock"],
        ["TD-011", "Geo", "Identical routes", "Two two-point paths near Colombo",
         "6.9,79.8 -> 6.91,79.81 repeated", "Overlap=1", "Inline mock"],
        ["TD-012", "Supabase", "Recent searches", "limit=5",
         '[{"id":"1","label":"Colombo"},{"id":"2","label":" colombo "},{"id":"3","label":"Galle"}]',
         "Returns Colombo and Galle; request limit=20", "Inline mock"],
        ["TD-013", "Supabase", "Route usage counts", "route-a, route-b",
         '[{"route_hash":"route-a","active_users":"3"},{"route_hash":"route-b","active_users":8}]',
         '{"route-a":3,"route-b":8}', "Inline mock"],
        ["TD-014", "Supabase", "Unsigned incident", "type=hazard; lat=6.9; lon=79.8",
         "Mock signed-in user=null", "Must be signed in to report an incident.", "Inline mock"],
        ["TD-015", "TomTom", "Live route lookup", "Colombo 6.9271,79.8612 -> Galle 6.0535,80.2210",
         "Configured TomTom API key", "HTTP 200", "Live environment"],
    ]
    for row in rows:
        sheet.append(row)

    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(
                left=Side(style="thin", color="B7C9C2"),
                right=Side(style="thin", color="B7C9C2"),
                top=Side(style="thin", color="B7C9C2"),
                bottom=Side(style="thin", color="B7C9C2"),
            )

    widths = [12, 20, 28, 38, 48, 42, 32]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    table = Table(displayName="TestDataTable", ref=sheet.dimensions)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showFirstColumn=False,
        showLastColumn=False, showRowStripes=True, showColumnStripes=False,
    )
    sheet.add_table(table)
    return sheet


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    results = test_results()
    units = unit_rows(results)
    integrations = integration_rows(results)
    apis = [
        [
            row["id"], row["endpoint"], row["scenario"], row["steps"],
            row["expected"], row["actual"], row["status"],
        ]
        for row in API_CASES
    ]

    write_csv("Unit_Testing.csv", UNIT_HEADERS, units)
    write_csv("Backend_API_Testing.csv", API_HEADERS, apis)
    write_csv("Integration_Testing.csv", INTEGRATION_HEADERS, integrations)

    workbook = Workbook()
    workbook.remove(workbook.active)
    add_status_sheet(workbook, units, apis, integrations)
    add_sheet(workbook, "Unit Testing", UNIT_HEADERS, units, "1F4E3D")
    add_sheet(workbook, "Backend API Testing", API_HEADERS, apis, "1F4E78")
    add_sheet(workbook, "Integration Testing", INTEGRATION_HEADERS, integrations, "1F4E3D")
    add_test_data_sheet(workbook)
    output = REPORTS / "Test_Cases.xlsx"
    workbook.save(output)
    print(f"Created {output}")


if __name__ == "__main__":
    main()
