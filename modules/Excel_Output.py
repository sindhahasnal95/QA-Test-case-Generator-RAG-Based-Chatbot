import io
import re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def _clean(val: str) -> str:
    if not val:
        return ""
    val = val.replace("\\.", ".")
    val = re.sub(r"^[\s\"\*]+|[\s\"\*]+$", "", val)
    return val.strip()


def _parse_suites_and_cases(response_text: str) -> list:
    """
    Parse LLM output into a list of Suites, each containing one or more Cases.
    """
    text = response_text.replace("\\.", ".")

    # Split by Suite Title: (or Test Scenario: / Scenario:)
    suite_chunks = re.split(
        r"(?i)(?=(?:^|\n)\s*(?:\*\*|#)?\s*(?:suite title|test scenario|scenario)\s*:)",
        text,
    )

    suites = []
    for chunk in suite_chunks:
        if not re.search(r"(?i)(?:suite title|test scenario|scenario)\s*:", chunk):
            continue

        s_match = re.search(
            r"(?i)(?:suite title|test scenario|scenario)\s*:\s*\**\s*(.+?)(?=\n\s*(?:isregression|case title|test case name|data|test data|expected result|instructions|test steps)|\Z)",
            chunk,
            re.DOTALL,
        )
        suite_title = _clean(s_match.group(1)) if s_match else "Generated Suite"

        reg_match = re.search(r"(?i)isregression\s*:\s*(yes|no)", chunk)
        if reg_match:
            is_reg = "Yes" if reg_match.group(1).lower() == "yes" else ""
        else:
            is_reg = "Yes" if suite_title.upper().startswith("REG_") else ""

        # Split into individual Case blocks inside this Suite
        case_chunks = re.split(
            r"(?i)(?=\n\s*(?:\*\*|#)?\s*(?:case title|test case name)\s*:)",
            chunk,
        )

        cases = []
        for c_chunk in case_chunks:
            if not re.search(r"(?i)(?:case title|test case name|instructions|test steps)", c_chunk):
                continue

            c_match = re.search(
                r"(?i)(?:case title|test case name)\s*:\s*\**\s*(.+?)(?=\n\s*(?:data|test data|expected result|instructions|test steps)|\Z)",
                c_chunk,
                re.DOTALL,
            )
            case_title = _clean(c_match.group(1)) if c_match else suite_title

            data_match = re.search(
                r"(?i)(?:test\s+)?data\s*:\s*\"?\s*(.+?)\"?\s*(?=\n\s*(?:expected result|instructions|test steps)|\Z)",
                c_chunk,
                re.DOTALL,
            )
            exp_match = re.search(
                r"(?i)expected results?\s*:\s*\"?\s*(.+?)\"?\s*(?=\n\s*(?:instructions|test steps|case title|test case name|suite title|---)|\Z)",
                c_chunk,
                re.DOTALL,
            )
            inst_match = re.search(
                r"(?i)(?:instructions\s*:\s*)?((?:pre\s*-?\s*requisite\s*:?.+?\n\s*)?(?:test steps|test scripts)\s*:?\s*.+?)(?=\n\s*(?:expected result|case title|test case name|suite title|test data|---)|\Z)",
                c_chunk,
                re.DOTALL,
            )

            case_data = _clean(data_match.group(1)) if data_match else "Team Member in any country"
            expected = _clean(exp_match.group(1)) if exp_match else ""
            instructions = _clean(inst_match.group(1)) if inst_match else ""

            if instructions or expected:
                cases.append({
                    "case_title": case_title,
                    "data": case_data,
                    "expected_results": expected,
                    "instructions": instructions,
                    "is_regression": "Yes" if (is_reg == "Yes" or case_title.upper().startswith("REG_")) else "",
                })

        if cases:
            suites.append({
                "suite_title": suite_title,
                "is_regression": is_reg,
                "cases": cases,
            })

    return suites


def extract_test_cases_to_excel(
    response_text: str,
    component_id: str = "1203510",
    component_name: str = "Help Central",
    component_version: str = "HRSD Sustenance",
) -> bytes:
    """
    Generate the exact 35-column 'Import Test Suite & Cases' Excel workbook matching the PDF.
    """
    suites = _parse_suites_and_cases(response_text)

    wb = Workbook()
    ws = wb.active
    ws.title = "import"

    # Colors matching your PDF template
    orange_fill = PatternFill(start_color="F58220", end_color="F58220", fill_type="solid")
    green_fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
    yellow_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")

    bold_font = Font(name="Calibri", size=10, bold=True, color="000000")
    regular_font = Font(name="Calibri", size=10, bold=False, color="000000")

    thin_side = Side(border_style="thin", color="000000")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    wrap_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
    wrap_center = Alignment(horizontal="center", vertical="center", wrap_text=True)

    TOTAL_COLS = 35

    # ROW 1: Top Orange Banner
    ws.cell(row=1, column=1, value="Import Test Suite & Cases")
    ws.cell(row=1, column=23, value="Create Scheduled Tests and set testers of cases")
    for col_idx in range(1, TOTAL_COLS + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = orange_fill
        c.font = bold_font
        c.border = cell_border

    # ROW 2: Suite Headers (35 Columns)
    row2_headers = [
        "Suite", "Component Id", "Component name", "Component Version", "Suite Title",
        "Suite Priority", "Primary Data", "Test Suite Keyword ID", "Test Suite Assignee Id",
        "Track Name", "Category", "Application Name", "Test Types", "Geography",
        "isRegression", "Prerequisites", "ChangeId", "Complexity", "Suite ID",
        "Errors", "Skip (Boolean Value )", "Skip Reason", "Component Id", "Component Name",
        "Component Version", "Scheduled Test Title", "Owner DSID", "Test Cycle",
        "Start Date", "End Date", "Milestone", "Scheduled Test ID",
        "Errors", "Skip (Boolean Value )", "Skip Reason"
    ]
    for col_idx, text in enumerate(row2_headers, start=1):
        c = ws.cell(row=2, column=col_idx, value=text)
        c.fill = green_fill
        c.font = bold_font
        c.border = cell_border
        c.alignment = wrap_left

    # ROW 3: Case Headers (35 Columns)
    row3_headers = [
        "Case", "Component Id", "Component name", "Component Version", "Case Title",
        "Case Priority", "Data", "Test Case Keyword ID", "Expected Results",
        "Test Case expected Time In Seconds", "Instructions", "Description",
        "Suite ID", "Case ID", "Errors", "Skip (Boolean Value )", "Skip Reason",
        "Scheduled Case Title", "Tester DSID", "Scheduled Case ID",
        "Errors", "Skip (Boolean Value )", "Skip Reason",
        "", "", "", "", "", "", "", "", "", "", "", ""
    ]
    for col_idx, text in enumerate(row3_headers, start=1):
        c = ws.cell(row=3, column=col_idx, value=text)
        c.fill = yellow_fill
        c.font = bold_font
        c.border = cell_border
        c.alignment = wrap_left

    # DATA ROWS: Green Suite Row + White Case Rows
    current_row = 4
    for suite in suites:
        suite_row = [""] * TOTAL_COLS
        suite_row[0] = "Suite"
        suite_row[1] = component_id
        suite_row[2] = component_name
        suite_row[3] = component_version
        suite_row[4] = suite["suite_title"]
        suite_row[5] = 1
        suite_row[6] = "Global"
        suite_row[14] = suite["is_regression"]  # Column O: isRegression

        for col_idx, val in enumerate(suite_row, start=1):
            c = ws.cell(row=current_row, column=col_idx, value=val)
            c.fill = green_fill
            c.font = bold_font
            c.border = cell_border
            c.alignment = wrap_center if col_idx in (6, 15) else wrap_left
        current_row += 1

        for case in suite["cases"]:
            case_row = [""] * TOTAL_COLS
            case_row[0] = "Case"
            case_row[1] = component_id
            case_row[2] = component_name
            case_row[3] = component_version
            case_row[4] = case["case_title"]
            case_row[5] = 1
            case_row[6] = case["data"]
            case_row[8] = case["expected_results"]
            case_row[10] = case["instructions"]
            case_row[14] = case["is_regression"]  # Column O: Yes for regression cases

            for col_idx, val in enumerate(case_row, start=1):
                c = ws.cell(row=current_row, column=col_idx, value=val)
                c.font = regular_font
                c.border = cell_border
                c.alignment = wrap_center if col_idx in (6, 15) else wrap_left
            current_row += 1

    # Column widths matching your PDF layout
    col_widths = {
        1: 8, 2: 13, 3: 15, 4: 17, 5: 55, 6: 12, 7: 38, 8: 16,
        9: 42, 10: 18, 11: 65, 12: 15, 13: 12, 14: 12, 15: 13,
    }
    for col_idx in range(1, TOTAL_COLS + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = col_widths.get(col_idx, 14)

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()