"""Kiểm thử trình duyệt với demo React/FastAPI đã chạy tại AMES_DEMO_URL."""
import os
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

URL = os.getenv("AMES_DEMO_URL", "http://localhost:8501")
ARTIFACTS = Path(os.getenv("AMES_DEMO_ARTIFACTS", "test-artifacts"))
ARTIFACTS.mkdir(parents=True, exist_ok=True)


def no_overflow(page: Page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def verify(page: Page):
    suffix = "laptop"
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("console", lambda entry: page_errors.append(entry.text) if entry.type == "warning" else None)
    page.goto(URL)
    result = page.get_by_role("region", name="Kết quả định giá")
    expect(result).to_contain_text("347.991")
    expect(page.get_by_text("175.003 USD", exact=True)).to_be_visible()
    no_overflow(page)
    page.screenshot(path=ARTIFACTS / f"ames-dinh-gia-{suffix}.png", full_page=True)

    activity = page.get_by_role("navigation", name="Activity Bar")
    page.get_by_role("button", name="Thu gọn Activity Bar").click()
    activity.get_by_role("link", name="Định giá").focus()
    page.keyboard.press("Tab")
    expect(activity.get_by_text("Mô hình", exact=True).last).to_be_visible()
    page.get_by_role("button", name="Mở rộng Activity Bar").click()

    form = page.locator("form")
    area = form.get_by_label("Diện tích ở", exact=False).first
    submit = page.get_by_role("button", name="Định giá căn nhà")
    area.fill("4010")
    submit.click()
    assert area.evaluate("(el) => !el.validity.valid")
    expect(result).to_contain_text("347.991")

    area.fill("2000")
    submit.click()
    expect(page.get_by_text("199.562 USD", exact=True)).to_be_visible()

    page.get_by_role("button", name="Northridge Heights").click()
    submit.click()
    expect(page.get_by_text("349.785 USD", exact=True)).to_be_visible()

    page.get_by_text("Tình trạng và cải tạo", exact=True).click()
    year = form.get_by_label("Năm cải tạo", exact=True)
    year.fill("1900")
    submit.click()
    expect(page.get_by_role("status").filter(has_text="Năm cải tạo 1900")).to_contain_text("2007")

    page.get_by_role("button", name="Xem xu hướng giá 5 năm").click()
    range_input = page.get_by_role("slider", name="Quý muốn xem")
    expect(range_input).to_have_attribute("aria-valuetext", "Q3/2027")
    range_input.focus()
    range_input.press("End")
    expect(range_input).to_have_attribute("aria-valuetext", "Q3/2031")
    expect(page.locator(".recharts-area-area")).to_be_visible()
    page.get_by_text("Xem số liệu theo quý", exact=True).click()
    expect(page.get_by_role("region", name="Bảng giá dự báo theo quý").get_by_role("row")).to_have_count(22)
    page.get_by_text("Xem số liệu theo quý", exact=True).click()
    no_overflow(page)
    chart = page.locator(".recharts-surface").first
    chart.click(position={"x": 155, "y": 105})
    expect(page.locator(".recharts-tooltip-wrapper")).to_be_visible()
    no_overflow(page)
    range_input.focus()
    chart.press("Escape")
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=ARTIFACTS / f"ames-xu-huong-{suffix}.png", full_page=True)

    activity.get_by_role("link", name="Mô hình").click()
    expect(page.get_by_role("region", name="Kết quả mô hình trên tập test").get_by_role("row")).to_have_count(9)
    expect(page.get_by_text("Khoảng chứa 0", exact=False)).to_be_visible()
    no_overflow(page)
    page.screenshot(path=ARTIFACTS / "ames-mo-hinh-laptop.png", full_page=True)
    page.get_by_role("link", name="Chẩn đoán").click()
    page.get_by_role("button", name="Phần dư").click()
    assert page.get_by_role("img", name="Phần dư", exact=False).evaluate("(img) => img.decode().then(() => img.naturalWidth)") > 0
    page.get_by_role("link", name="Chỉ số FHFA").click()
    expect(page.get_by_role("region", name="Sai số dự báo chỉ số FHFA").get_by_role("row")).to_have_count(5)
    activity.get_by_role("link", name="Dữ liệu").click()
    expect(page.get_by_text("2.930", exact=True)).to_be_visible()
    no_overflow(page)
    page.get_by_role("link", name="Làm sạch").click()
    expect(page.get_by_role("region", name="Kết quả trước và sau làm sạch").get_by_role("row")).to_have_count(8)
    no_overflow(page)

    activity.get_by_role("link", name="Định giá").click()
    expect(area).to_have_value("2400")
    expect(page.get_by_text("349.785 USD", exact=True)).to_be_visible()
    page.get_by_role("link", name="Xu hướng 5 năm").click()
    expect(page.get_by_role("slider", name="Quý muốn xem")).to_have_attribute("aria-valuetext", "Q3/2031")
    page.go_back()
    expect(page.get_by_role("heading", name="Định giá nhà tại Ames")).to_be_visible()

    defaults = page.request.get(URL + "/api/config").json()["defaults"]
    invalid = page.request.post(URL + "/api/valuation", data=defaults | {"dien_tich_o": 4010})
    assert invalid.status == 422, invalid.text()
    unknown = page.request.post(URL + "/api/valuation", data=defaults | {"khu": "unknown"})
    assert unknown.status == 422, unknown.text()
    price = result.locator("strong")
    old_price = price.inner_text()
    def unavailable(route):
        route.fulfill(status=503, json={"detail": "Không đọc được dữ liệu của demo."})

    page.route("**/api/valuation", unavailable)
    submit.click()
    expect(page.get_by_role("alert")).to_contain_text("Không đọc được dữ liệu")
    expect(price).to_have_text(old_price)
    page.unroute("**/api/valuation", unavailable)
    submit.click()
    expect(page.get_by_role("alert")).to_have_count(0)
    no_overflow(page)
    assert not page_errors, page_errors
    print(f"PASS {suffix}: định giá, dự báo, các trang mô hình và dữ liệu, trạng thái lỗi và khôi phục.")


def verify_laptop_sales(page: Page):
    page.goto(URL)
    grid = page.locator(".estimator-grid")
    form = grid.locator("form")
    result = page.get_by_role("region", name="Kết quả định giá")
    expect(result).to_contain_text("347.991")
    submit = form.get_by_role("button", name="Định giá căn nhà")
    link = result.locator("..").get_by_role("link", name="So với giá bán thực tế")
    for width, height in [(1280, 720), (1366, 768), (1440, 900), (1920, 1080)]:
        page.set_viewport_size({"width": width, "height": height})
        no_overflow(page)
        form_box, result_box = form.bounding_box(), result.bounding_box()
        assert form_box is not None and result_box is not None
        assert abs(form_box["y"] - result_box["y"]) <= 1, width
        expect(submit).to_be_in_viewport(ratio=1)
        expect(link).to_be_in_viewport(ratio=1)

    page.set_viewport_size({"width": 1366, "height": 768})
    link.click()
    table = page.get_by_role("region", name="Bảng giá bán thực tế và giá dự đoán")
    expect(page.get_by_role("heading", name="Giá bán và giá dự đoán")).to_be_visible()
    expect(table.get_by_role("row")).to_have_count(7)
    first = table.locator("tbody tr").first
    expect(first).to_contain_text("Mã mẫu 1385")
    for text in ("108.959", "138.117", "+26,8%"):
        expect(first).to_contain_text(text)
    assert first.locator(".actual .sales-track > div").bounding_box()["width"] < first.locator(".predicted .sales-track > div").bounding_box()["width"]
    expect(page.get_by_text("1–6 / 585 giao dịch")).to_be_visible()
    page.screenshot(path=ARTIFACTS / "ames-gia-thuc-te-laptop.png", full_page=True)
    page.get_by_role("button", name="Trang sau").click()
    expect(page.get_by_text("7–12 / 585 giao dịch")).to_be_visible()
    page.get_by_role("button", name="Trang trước").click()
    expect(first).to_contain_text("Mã mẫu 1385")
    page.get_by_label("Khu dân cư").select_option("NAmes")
    expect(first).to_contain_text("Mã mẫu 1920")
    page.get_by_label("Sắp xếp").select_option("error")
    data = page.request.get(URL + "/api/research").json()["testSales"]
    worst = max((sale for sale in data if sale["neighborhood"] == "NAmes"),
                key=lambda sale: abs(sale["predicted"] / sale["actual"] - 1))
    expect(first).to_contain_text(f"Mã mẫu {worst['id']}")
    for width in (1280, 1366, 1440, 1920):
        page.set_viewport_size({"width": width, "height": 768})
        no_overflow(page)
        assert table.evaluate("(element) => element.scrollWidth === element.clientWidth"), width
    print("PASS laptop: 1280–1920 px, giá thực tế, lọc, sắp xếp và phân trang.")


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1366, "height": 768})
    verify(page)
    verify_laptop_sales(page)
    browser.close()
