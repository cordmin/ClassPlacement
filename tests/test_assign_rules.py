"""자동 배정 규칙 확인: python tests/test_assign_rules.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import store
store.save_configs = lambda: None  # 진짜 자료 파일을 건드리지 않는다
import server as A

A.STATE.update(file_path=None, sep_data=[], join_data=[], student_list=[
    {"반": b, "번호": n, "이름": f"학생{b}-{n}", "성별": "여" if (b * n) % 5 < 2 else "남", "성적": 1000 - (b * 37 + n * 11) % 400}
    for b in range(1, 5) for n in range(1, 31)])
c = A.app.test_client()

def run(**opt):
    r = c.post("/api/assign", json={"num_classes": 4, **opt}).json
    assert r["ok"], r
    s = r["result"]["stats"]
    return max(x["총원"] for x in s) - min(x["총원"] for x in s), \
           max(x["평균"] for x in s) - min(x["평균"] for x in s), \
           max(x["남"] for x in s) - min(x["남"] for x in s)

size, score, gender = run()                    # 값을 안 주면 평균 차이 15점 목표
assert size <= 1 and score <= 15.1
assert gender <= 1, "성별 균형은 항상 맞춰야 함"
off = run(score_gap=0)
tight = run(score_gap=5)
assert tight[1] <= 5.1, tight
print("ok", {"기본": (size, score, gender), "성적 보정 끔": off, "5점": tight})

# 편성할 수 없는 설정이면 결과 대신 실패 안내(원인 + 해결 방법)를 돌려준다
def fail(n=4, sep=(), join=()):
    A.STATE.update(sep_data=list(sep), join_data=list(join))
    r = c.post("/api/assign", json={"num_classes": n}).json
    A.STATE.update(sep_data=[], join_data=[])
    return r.get("failure")

st = A.STATE["student_list"]
g = lambda grp, ss, **k: [{**s, "그룹": grp, **k} for s in ss]
assert "5명" in fail(sep=g("1", st[:5], 분리사유="교우관계"))["cause"]          # 4반에 5명 분리
assert "통합 1그룹" in fail(join=g("1", st[:31], 통합사유="x"))["cause"]         # 한 반(30명)보다 큰 통합
assert "함께 들어 있어요" in fail(sep=g("1", st[:2], 분리사유="x"), join=g("1", st[:2], 통합사유="x"))["cause"]
assert "학급을 200개" in fail(n=200)["cause"]
assert fail() is None and fail(sep=g("1", st[:4], 분리사유="x")) is None       # 되는 설정은 그대로 편성
print("ok 실패 안내")

# 저장 파일 명단처럼 성별이 '남성'·'여성'이어도 편성된다 (엑셀 없이 저장 명단으로 편성할 때)
A.STATE["student_list"] = [{**s, "성별": s["성별"] + "성"} for s in st]
assert run()[2] <= 1
A.STATE["student_list"] = st

# 예전 같은 반 학생이 한 반에 몰리지 않는다 (인원·성별이 같을 때 마지막 기준)
from collections import Counter
r = c.post("/api/assign", json={"num_classes": 9}).json
most = max(Counter((x["배정학급"], x["기존반"]) for x in r["result"]["list"]).values())
assert most <= 5, most   # 마지막 기준이 없으면 6
print("ok 성별 표기, 예전 같은 반 최대", most)
