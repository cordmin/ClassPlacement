"""학급편성 프로그램 — 진입점. 화면 서버(server.py)를 띄우고 테두리 없는 창을 연다.

    engine.py   자동 편성 알고리즘, 동명이인, 결과 정리
    excel.py    양식·명단·결과 엑셀
    store.py    상태와 자동 저장 파일
    updater.py  GitHub 릴리스 자동 업데이트
    server.py   화면이 부르는 API
"""
import threading
import os

import webview
from werkzeug.serving import make_server

import server
from store import WINDOW_LAYOUT, load_configs, read_json

MIN_WINDOW_SIZE = (1420, 800)  # shell.js의 MIN_W, MIN_H와 같게


def fit_window_bounds(area, width, height):
    width, height = min(width, area.Width), min(height, area.Height)
    x = area.X + (area.Width - width) // 2
    y = area.Y + (area.Height - height) // 2
    return x, y, width, height


def window_options():
    layout = read_json(WINDOW_LAYOUT, {})
    if not isinstance(layout, dict):
        layout = {}
    min_w, min_h = MIN_WINDOW_SIZE
    size = layout.get("size")
    if not isinstance(size, list) or len(size) != 2 or any(type(value) is not int for value in size):
        size = MIN_WINDOW_SIZE
    width, height = max(min_w, size[0]), max(min_h, size[1])
    x = y = None
    try:
        area = webview.screens[0].frame
        x, y, width, height = fit_window_bounds(area, width, height)
        min_w, min_h = min(min_w, area.Width), min(min_h, area.Height)
    except Exception as e:
        print(f"화면 위치 계산 예외: {e}")
    return dict(width=width, height=height, x=x, y=y, min_size=(min_w, min_h),
                maximized=layout.get("maximized") is True)


def apply_initial_window_bounds(window, maximized):
    from System.Windows.Forms import Screen

    # 창이 표시되기 전에 실제 모니터의 물리 픽셀과 작업 영역으로 한 번 더 맞춘다.
    form = window.native
    area = Screen.FromControl(form).WorkingArea
    scale = form.DeviceDpi / 96
    minimum = form.MinimumSize
    form.MinimumSize = type(minimum)(min(minimum.Width, area.Width), min(minimum.Height, area.Height))
    bounds = fit_window_bounds(area, round(window.initial_width * scale), round(window.initial_height * scale))
    form.StartPosition = type(form.StartPosition).Manual
    form.Bounds = type(form.Bounds)(*bounds)
    if maximized:
        form.WindowState = type(form.WindowState).Maximized


if __name__ == "__main__":
    load_configs()
    # 빈 포트를 먼저 확보한다. 이전 실행이나 다른 프로그램의 서버에 연결하지 않는다.
    http_server = make_server("127.0.0.1", 0, server.app, threaded=True)
    threading.Thread(target=http_server.serve_forever, daemon=True).start()

    # frameless: 타이틀바를 index.html 이 직접 그린다. easy_drag=False: 타이틀바만 끌 수 있다.
    options = window_options()
    maximized = options.pop("maximized")
    server.WINDOW = webview.create_window(
        "학급 편성", f"http://127.0.0.1:{http_server.server_port}/",
        frameless=True, easy_drag=False, **options,
    )
    server.WINDOW.events.before_show += lambda window: apply_initial_window_bounds(window, maximized)
    server.WINDOW.events.closing += server.on_closing
    try:
        webview.start(icon=os.path.join(server.BASE, "static", "assets", "app.ico"))
    finally:
        http_server.shutdown()
