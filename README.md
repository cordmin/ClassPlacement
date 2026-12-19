<div align="center">

<img src="assets/banner.png" alt="초·중학교 학급편성" width="560">

# 학급 편성

**반 편성, 이제 엑셀과 밤샘은 그만**<br>
성별·성적·교우 관계를 고루 맞춰 새 학급을 나누는 Windows 프로그램

[![최신 버전](https://img.shields.io/github/v/release/cordmin/ClassPlacement?label=%EC%B5%9C%EC%8B%A0%20%EB%B2%84%EC%A0%84&style=flat-square&color=1f2328&labelColor=1f2328)](https://github.com/cordmin/ClassPlacement/releases/latest) [![다운로드](https://img.shields.io/github/downloads/cordmin/ClassPlacement/total?label=%EB%8B%A4%EC%9A%B4%EB%A1%9C%EB%93%9C&style=flat-square&color=1f2328&labelColor=1f2328)](https://github.com/cordmin/ClassPlacement/releases) ![Windows](https://img.shields.io/badge/Windows-1f2328?style=flat-square&logo=windows&logoColor=white) [![오픈소스 라이선스](https://img.shields.io/badge/%EC%98%A4%ED%94%88%EC%86%8C%EC%8A%A4_%EB%9D%BC%EC%9D%B4%EC%84%A0%EC%8A%A4-1f2328?style=flat-square)](src/static/licenses.txt)

### [최신 버전 내려받기 &rarr;](https://github.com/cordmin/ClassPlacement/releases/latest)

</div>

<br>

<p align="center">
  <img src="assets/screenshot-manual.png" alt="자동 편성이 끝난 9개 반을 그룹 표시와 함께 보여 주는 수동 학급 편성 화면 (예시 명단)" width="100%">
</p>

## 주요 기능

- **엑셀 한 장으로 시작** — 반·번호·이름·성별·성적만 적어 불러오기
- **고른 학급** — 반별 인원, 남녀 수, 성적 평균 자동 조정
- **통합·분리 그룹** — 같은 반에 둘 학생, 서로 다른 반에 둘 학생 지정
- **동명이인 자동 분리** — 이름이 같은 학생은 서로 다른 반으로
- **끌어다 놓는 수정** — 학생 이름을 다른 반으로 옮기기, 실행취소 지원
- **편성 검증** — 인원·성별·성적 균형과 그룹 조건 재확인
- **내 컴퓨터에만 저장** — 회원가입·로그인 불필요, 학생 자료 외부 전송 없음. 작업 자동 저장

## 시작하기

1. [**Releases**](https://github.com/cordmin/ClassPlacement/releases/latest)에서 `ClassPlacementSetup.exe` 내려받아 설치
2. **기초 편성 작업**에서 [**명단 양식**] 작성 후 [**명단 불러오기**]
3. 같은 반·다른 반에 둘 학생은 이름 클릭으로 선택, 마우스 오른쪽 버튼으로 그룹 추가
4. **자동 학급 편성**에서 학급 수 정하고 [**편성 시작**]. 고칠 자리는 **수동 학급 편성**에서 끌어다 이동
5. **학급 편성 결과**에서 [**편성 결과 내려받기**]로 엑셀 저장. 반별 명단은 [**인쇄하기**]로 바로 출력

> 사용 순서 안내는 오른쪽 위 **?** 단추 · 다른 컴퓨터에서 이어 하기는 왼쪽 [**저장**]으로 만든 작업 파일을 [**열기**]

## 문제 신고

[이슈](https://github.com/cordmin/ClassPlacement/issues)에 기록. 화면 캡처는 학생 이름을 가린 뒤 첨부.

## 사용한 오픈소스

- 글꼴 · [Pretendard](https://github.com/orioncactus/pretendard) by orioncactus (SIL OFL 1.1)
- 아이콘 · [Lucide](https://lucide.dev) (ISC)
- 엑셀 · [pandas](https://pandas.pydata.org) (BSD-3-Clause) · [openpyxl](https://openpyxl.readthedocs.io) (MIT)
- 화면 · [pywebview](https://pywebview.flowrl.com) (BSD-3-Clause) · [Flask](https://flask.palletsprojects.com) (BSD-3-Clause)

<details>
<summary><b>개발과 배포 참고</b></summary>

- Windows의 Python 3.12 사용. 설치 파일 빌드에는 Node.js와 Inno Setup 6 필요. [빌드 스크립트](scripts/build.ps1)
- 배포는 버전과 업데이트 내역 갱신 후 GitHub Actions의 `release` 수동 실행. [버전 설정](src/updater.py) · [배포 설정](.github/workflows/release.yml)
- 소스 공유는 최신 릴리스의 소스 ZIP 사용. [릴리스](https://github.com/cordmin/ClassPlacement/releases/latest)

</details>

<br>

<div align="center">
<sub>사용한 오픈소스와 라이선스 <a href="src/static/licenses.txt">licenses.txt</a> · <a href="src/static/privacy.md">개인정보 처리방침</a> · <a href="RELEASE_NOTES.md">업데이트 내역</a></sub>
</div>
