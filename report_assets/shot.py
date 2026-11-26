import sys, time
from playwright.sync_api import sync_playwright
img = sys.argv[1]
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("http://127.0.0.1:7860"); pg.wait_for_timeout(3000)
    pg.screenshot(path="report_assets/app_home.png", full_page=True)
    pg.set_input_files("input[type=file]", img); pg.wait_for_timeout(2500)
    pg.get_by_label("Phòng hiện không có người").check()
    pg.get_by_role("button", name="Phát hiện").first.click()
    pg.get_by_text("Thời gian xử lý").wait_for(timeout=180000); pg.wait_for_timeout(1500)
    pg.screenshot(path="report_assets/app_result.png", full_page=True)
    pg.get_by_role("tab", name="Video").click(); pg.wait_for_timeout(1000)
    pg.screenshot(path="report_assets/app_video_tab.png")
    pg.get_by_role("tab", name="Webcam").click(); pg.wait_for_timeout(1000)
    pg.screenshot(path="report_assets/app_webcam_tab.png")
    b.close()
