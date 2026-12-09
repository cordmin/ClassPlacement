"""성별은 엑셀에서 '남성'·'여성'이나 '남'·'여'를 받는다: python tests/test_gender.py"""
import os, sys, tempfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import openpyxl
import excel

d = tempfile.mkdtemp()
tpl = os.path.join(d, "양식.xlsx")
excel.write_template(tpl)
df = excel.read_students(tpl)                                 # 양식 그대로 불러오기 → 안에서는 남/여
assert list(df["성별"]) == ["남", "여", "남"], list(df["성별"])

ex = excel.read_students(os.path.join(ROOT, "src", "resources", "학생기초자료(예시).xlsx"))
assert set(ex["성별"]) == {"남", "여"}                         # 예시 명단도 불러와짐

wb = openpyxl.load_workbook(tpl); wb.active["D2"] = " 남"; wb.active["D3"] = "여"; wb.save(tpl)
assert list(excel.read_students(tpl)["성별"]) == ["남", "여", "남"]   # 짧은 표기·남성 표기가 섞여도 됨

for bad in ("여자", "M", None):                                # 다른 말·빈칸은 거절
    wb = openpyxl.load_workbook(tpl); wb.active["D3"] = bad; wb.save(tpl)
    try:
        excel.read_students(tpl); raise AssertionError(f"{bad!r} 를 받아들임")
    except ValueError as e:
        assert "3행 이영희" in str(e) and "'남성'·'여성' 또는 '남'·'여'" in str(e), e

mixed = os.path.join(d, "추가 열이 있는 명단.xlsx")
wb = openpyxl.Workbook()
ws = wb.active
ws.title = excel.SHEET
ws.append(["비고", "이름", "성적", "반", "번호", "연락처", "성별"])
ws.append(["편성과 무관한 정보", "테스트", 91, 2, 7, "가상 연락처", "여성"])
ws.append(["학생 자료가 없는 행", None, None, None, None, "가상 연락처", None])
wb.save(mixed)
assert excel.read_students(mixed).to_dict(orient="records") == [
    {"반": 2, "번호": 7, "이름": "테스트", "성별": "여", "성적": 91},
]
ws.delete_cols(3)
wb.save(mixed)
try:
    excel.read_students(mixed)
    raise AssertionError("성적 칸이 없는 명단을 받아들임")
except ValueError as e:
    assert "'성적' 칸이 없습니다" in str(e), e

out = os.path.join(d, "결과.xlsx")
excel.write_result(out, [{"배정학급": "1반", "번호": 1, "이름": "가", "성별": "남", "성적": 0, "기존반": "1", "기존번호": "1"},
                         {"배정학급": "1반", "번호": 2, "이름": "나", "성별": "여", "성적": 91.25, "기존반": "2", "기존번호": "2"}],
                   [{"학급": "1반", "총원": 2, "남": 1, "여": 1, "평균": 45.6}], 1,
                   [{"반": 1, "번호": 1, "이름": "가", "그룹": "1", "분리사유": "다툼"}], [])
wb = openpyxl.load_workbook(out)
assert wb.sheetnames == ["통계", "전체(요약)", "전체(업로드용)", "1반"], wb.sheetnames
assert wb["통계"]["A1"].value is None and wb["전체(요약)"]["A1"].value is None   # 이 둘만 1행·A열 여백, 표는 B2 부터
ws = wb["전체(업로드용)"]                                          # 업로드용·반별은 A1 부터
assert ws["A1"].value == "배정학급" and wb["1반"]["A1"].value == "배정학급" and ws["C2"].alignment.horizontal == "center"
assert [ws.cell(r, 4).value for r in (2, 3)] == ["남성", "여성"]  # 결과 엑셀도 양식과 같은 표기
ws = wb["전체(요약)"]
assert [ws.cell(r, 3).value for r in (3, 4)] == ["가 (1)", "나 (2)"]
assert [ws.cell(r, 4).value for r in (3, 4)] == [0, 91.25]
assert ws.column_dimensions["D"].width == 7 and ws["D3"].fill.fgColor.rgb == "00FECACA"
assert ws["C3"].alignment.horizontal == ws["D3"].alignment.horizontal == "center"   # 이름·성적 가운데
assert all(s.sheet_view.showGridLines is not False for s in wb)                      # 눈금선 보임
ws = wb["통계"]                                                    # 인원 변동: 1반에 기존 1반·2반이 1명씩
assert [ws.cell(12, c).value for c in (2, 3, 4, 5)] == ["1반", 1, 1, 2], [ws.cell(12, c).value for c in (2, 3, 4, 5)]
print("ok 성별 남성/여성, 결과 시트")
