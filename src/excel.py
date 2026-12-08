"""엑셀 파일: 학생기초자료 양식, 편성 결과."""
import re
from collections import Counter

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from engine import HOMONYM_REASON

SHEET = "성적기초자료"
HEADERS = ["반", "번호", "이름", "성별", "성적"]


# 엑셀에는 '남성'·'여성'이나 '남'·'여' 어느 쪽으로 써도 된다. 양식과 결과 엑셀은 '남성'·'여성'으로 쓴다.
# 프로그램 안(자동 저장·편성 계산·통계)에서는 '남'·'여'로 줄여 쓴다.
GENDER_IN = {"남성": "남", "여성": "여", "남": "남", "여": "여"}
GENDER_OUT = {"남": "남성", "여": "여성"}


def read_students(path):
    df = pd.read_excel(path, sheet_name=SHEET, usecols=lambda column: column in HEADERS)
    missing = [column for column in HEADERS if column not in df.columns]
    if missing:
        labels = ", ".join(f"'{column}'" for column in missing)
        raise ValueError(f"명단에 {labels} 칸이 없습니다. 명단 양식을 내려받아 다시 작성해 주세요.")
    df = df.dropna(how="all")
    gender = df["성별"].map(lambda v: str(v).strip() if pd.notna(v) else "")
    bad = [f"{i + 2}행 {df.at[i, '이름']}('{g}')" if g else f"{i + 2}행 {df.at[i, '이름']}(빈칸)"
           for i, g in gender.items() if g not in GENDER_IN]
    if bad:
        more = f" 외 {len(bad) - 5}명" if len(bad) > 5 else ""
        raise ValueError(f"성별은 '남성'·'여성' 또는 '남'·'여'로 적어야 합니다. 고칠 학생: {', '.join(bad[:5])}{more}")
    df["성별"] = gender.map(GENDER_IN)
    return df


def write_template(path):
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    ws.append(HEADERS)
    sample_rows = [[1, 1, "김철수", "남성", 90.5], [1, 2, "이영희", "여성", 95.0], [1, 3, "박민수", "남성", 88.0]]
    for r in sample_rows:
        ws.append(r)
    # 성별 칸을 누르면 '남성'·'여성'을 고를 수 있다. '남'·'여'로 직접 쳐도 막지 않는다 (불러올 때 검사)
    dv = DataValidation(type="list", formula1='"남성,여성"', allow_blank=True, showErrorMessage=False)
    ws.add_data_validation(dv)
    dv.add("D2:D2000")

    thin = Side(style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")
    for row in ws.iter_rows(min_row=1, max_row=len(sample_rows) + 1, max_col=len(HEADERS)):
        for cell in row:
            cell.border, cell.alignment = border, center
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor="1E293B")
        cell.font = Font(bold=True, color="FFFFFF", name="맑은 고딕", size=11)
    for col, width in zip("ABCDE", (10, 10, 15, 10, 12)):
        ws.column_dimensions[col].width = width
    wb.save(path)


# ── 결과 파일 색 ──
HDR_FONT = Font(bold=True, color="FFFFFF", name="맑은 고딕", size=11)
CENTER = Alignment(horizontal="center", vertical="center")
THIN, MED = Side(style="thin", color="D4C5B0"), Side(style="medium", color="B8A898")
BORDER_THIN = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
BORDER_HDR = Border(left=MED, right=MED, top=MED, bottom=MED)
ROW_FILLS = ["FDF8F2", "F5EFE6"]
CLASS_COLORS = ["E8956C", "80B5D8", "8FC495", "D4908F", "C4B56A", "A884C4", "6EC4C4", "C4A07A"]
ALL_COLOR, STATS_COLOR = "C4704A", "6B8F71"


def _style_sheet(ws, cols, rows, hdr_color):
    """표는 A1 부터 (올리기 좋게 여백 없음). 모든 칸 가운데 정렬"""
    fill_h = PatternFill("solid", fgColor=hdr_color)
    for ci, col in enumerate(cols, 1):
        cell = ws.cell(row=1, column=ci, value=col)
        cell.fill, cell.font, cell.alignment, cell.border = fill_h, HDR_FONT, CENTER, BORDER_HDR
    for ri, row in enumerate(rows, 2):
        fill_r = PatternFill("solid", fgColor=ROW_FILLS[(ri - 2) % 2])
        for ci, val in enumerate(row, 1):
            cell = ws.cell(row=ri, column=ci, value=val)
            cell.fill, cell.border, cell.alignment = fill_r, BORDER_THIN, CENTER
    for ci, col in enumerate(cols, 1):
        max_len = max([len(str(col))] + [len(str(r[ci - 1] or "")) for r in rows])
        ws.column_dimensions[get_column_letter(ci)].width = min(max_len + 4, 30)
    ws.row_dimensions[1].height = 24
    for ri in range(2, ws.max_row + 1):
        ws.row_dimensions[ri].height = 20
    ws.sheet_properties.tabColor = hdr_color


# ── 통계·전체(요약) 시트: 프로그램 화면과 같은 색 ──
NAVY, SUB, HEAD_BG, ZERO_BG = "1E293B", "4A5565", "F8FAFC", "F1F5F9"
RIGHT = Alignment(horizontal="right", vertical="center")
GRID = Border(*[Side(style="thin", color="94A3B8")] * 4)   # 엑셀 눈금선보다 진하게
NO_BORDER = Border()


def _cell(ws, r, c, v=None, bold=False, color=NAVY, fill=None, fmt=None, align=CENTER, border=GRID):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = Font(name="맑은 고딕", size=10, bold=bold, color=color)
    cell.alignment, cell.border = align, border
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)
    if fmt:
        cell.number_format = fmt
    return cell


def _title(ws, r, c1, c2, text):
    """카드 머리줄: 진한 남색 띠 가운데에 흰 글씨"""
    ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
    _cell(ws, r, c1, text, bold=True, color="FFFFFF", fill=NAVY, border=NO_BORDER)
    ws.row_dimensions[r].height = 26


def _a4_landscape(ws):
    """가로 A4 한 장에 맞춰 가운데로 인쇄"""
    ws.page_setup.orientation, ws.page_setup.paperSize = "landscape", ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = ws.page_setup.fitToHeight = 1
    ws.print_options.horizontalCentered = ws.print_options.verticalCentered = True


def _write_stats(ws, stats, rows):
    """통계: 학급 편성 결과 화면의 '학급별 성적 통계'와 '학급별 인원 변동' 카드를 그대로. B2 부터"""
    n = len(stats)
    avg_all = sum(s["평균"] for s in stats) / n if n else 0
    _title(ws, 2, 2, n + 3, "학급별 성적 통계")
    lines = [("학급", [s["학급"] for s in stats], "합계", None)] + [
        (label, [s[k] for s in stats], sum(s[k] for s in stats), '0"명"')
        for label, k in (("총원", "총원"), ("남학생", "남"), ("여학생", "여"))
    ] + [("성적 평균", [s["평균"] for s in stats], round(avg_all, 1), "0.0")]
    for r, (label, vals, total, fmt) in enumerate(lines, 3):
        _cell(ws, r, 2, label, bold=True, fill=HEAD_BG)
        for c, v in enumerate(vals, 3):
            _cell(ws, r, c, v, bold=r == 3, fill=HEAD_BG if r == 3 else None, fmt=fmt)
        _cell(ws, r, n + 3, total, bold=True, fill=HEAD_BG, fmt=fmt)
    # 성적 편차: 전체 평균보다 높으면 빨강 ▲, 낮으면 파랑 ▼
    r = len(lines) + 3
    _cell(ws, r, 2, "성적 편차", bold=True, fill=HEAD_BG)
    for c, s in enumerate(stats, 3):
        d = s["평균"] - avg_all
        _cell(ws, r, c, f"{'▲' if d >= 0 else '▼'}{abs(d):.1f}", bold=True, color="F04A4A" if d >= 0 else "2563EB")
    _cell(ws, r, n + 3, fill=HEAD_BG)

    # 학급별 인원 변동: 신규반(세로) x 기존반(가로), 0명인 칸만 회색
    top = r + 2
    origs = sorted({str(x["기존반"]) for x in rows}, key=lambda o: float(re.sub(r"[^\d.]", "", o) or 0))
    cnt = Counter((x["배정학급"], str(x["기존반"])) for x in rows)
    _title(ws, top, 2, len(origs) + 3, "학급별 인원 변동")
    corner = _cell(ws, top + 1, 2, "          기존\n신규", bold=True, color=SUB, fill=HEAD_BG,
                   align=Alignment(vertical="center", wrap_text=True))
    corner.border = Border(*[GRID.left] * 4, diagonal=GRID.left, diagonalDown=True)
    ws.row_dimensions[top + 1].height = 32
    for c, o in enumerate(origs, 3):
        _cell(ws, top + 1, c, f"{o}반", bold=True, color=SUB, fill=HEAD_BG)
    _cell(ws, top + 1, len(origs) + 3, "합계", bold=True, color=SUB, fill=HEAD_BG)
    for r, s in enumerate(stats, top + 2):
        _cell(ws, r, 2, s["학급"], bold=True, color=SUB, fill=HEAD_BG)
        for c, o in enumerate(origs, 3):
            k = cnt[(s["학급"], o)]
            _cell(ws, r, c, k or None, bold=True, fill=None if k else ZERO_BG)
        _cell(ws, r, len(origs) + 3, s["총원"], bold=True, fill=HEAD_BG)

    ws.column_dimensions["B"].width = 13
    for c in range(3, max(n, len(origs)) + 4):
        ws.column_dimensions[get_column_letter(c)].width = 9
    for r in range(3, ws.max_row + 1):
        if r not in (top, top + 1):
            ws.row_dimensions[r].height = 22
    _a4_landscape(ws)
    ws.sheet_properties.tabColor = STATS_COLOR


def _write_board(ws, rows, num_classes, sep_data, join_data):
    """전체(요약): 수동 학급 편성의 인쇄 모양처럼 반을 옆으로 나란히. 이름 옆 (기존반), 그룹 점과 바탕색도 같게"""
    key = lambda s, ban, num: f"{s[ban]}|{s[num]}|{s['이름']}"   # 화면의 _makeKey 와 같은 학생 표시
    leds = {}
    for s in sep_data:
        leds.setdefault(key(s, "반", "번호"), []).append("22C55E" if s.get("분리사유") == HOMONYM_REASON else "EF4444")
    for s in join_data:
        leds.setdefault(key(s, "반", "번호"), []).append("3B82F6")
    font = lambda **kw: InlineFont(rFont="맑은 고딕", sz=10, **kw)
    for i in range(num_classes):
        c0 = i * 4 + 2   # B열부터 반마다 번호 · 이름 (기존반) · 그룹 점 · 빈 칸
        members = [r for r in rows if r["배정학급"] == f"{i + 1}반"]
        ws.merge_cells(start_row=2, start_column=c0, end_row=2, end_column=c0 + 2)
        _cell(ws, 2, c0, f"{i + 1}반", bold=True, color="FFFFFF", fill=NAVY, border=NO_BORDER)
        for r, st in enumerate(members, 3):
            dots = leds.get(key(st, "기존반", "기존번호"), [])
            # 분리 빨강 > 동명 초록 > 통합 파랑 순으로 줄 바탕색 (화면과 같음)
            fill = "FEF2F2" if "EF4444" in dots else "F0FDFA" if "22C55E" in dots else "EFF6FF" if dots else None
            _cell(ws, r, c0, st["번호"], fill=fill)
            _cell(ws, r, c0 + 1, CellRichText(TextBlock(font(b=bool(dots), color=NAVY), st["이름"]),
                                             TextBlock(font(color=SUB), f" ({st['기존반']})")), fill=fill)
            _cell(ws, r, c0 + 2, CellRichText(*[TextBlock(InlineFont(sz=8, color=d), "●") for d in dots]) if dots else None,
                  fill=fill, align=RIGHT)
        for c, w in zip(range(c0, c0 + 4), (3.5, 10, 10, 1)):   # 그룹 점 칸: 점 7개까지 한 줄
            ws.column_dimensions[get_column_letter(c)].width = w
    ws.row_dimensions[2].height = 26
    for r in range(3, ws.max_row + 1):
        ws.row_dimensions[r].height = 24
    _a4_landscape(ws)
    ws.sheet_properties.tabColor = NAVY


def write_result(path, full_result, stats, num_classes, sep_data, join_data):
    """통계 / 전체(요약) / 전체(업로드용) / 1반, 2반 … 시트. '기존번호'는 표에 넣지 않는다."""
    df = pd.DataFrame(full_result)
    df = df[[c for c in df.columns if c != "기존번호"]]
    if "성별" in df.columns:
        df["성별"] = df["성별"].map(lambda g: GENDER_OUT.get(g, g))   # 명단 양식과 같게 '남성'·'여성'
    cols = list(df.columns)
    wb = Workbook()
    wb.active.title = "통계"
    _write_stats(wb.active, stats, full_result)
    _write_board(wb.create_sheet(title="전체(요약)"), full_result, num_classes, sep_data, join_data)
    for ws in wb.worksheets:   # 통계·전체(요약)만 1행·A열을 좁은 여백으로
        ws.row_dimensions[1].height, ws.column_dimensions["A"].width = 12, 2
    _style_sheet(wb.create_sheet(title="전체(업로드용)"), cols, [list(r) for r in df.itertuples(index=False)], ALL_COLOR)
    for i in range(1, num_classes + 1):
        df_c = df[df["배정학급"] == f"{i}반"]
        _style_sheet(wb.create_sheet(title=f"{i}반"), cols, [list(r) for r in df_c.itertuples(index=False)],
                     CLASS_COLORS[(i - 1) % len(CLASS_COLORS)])
    wb.save(path)
