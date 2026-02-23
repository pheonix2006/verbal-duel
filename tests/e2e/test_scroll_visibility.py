"""
测试页面滚动可见性
"""
from playwright.sync_api import Page, expect


def test_lobby_page_scrollable_when_content_overflows(page: Page, base_url: str):
    """测试 lobby 页面在内容溢出时可滚动"""
    page.goto(f"{base_url}/static/lobby.html")

    # 设置较小的视口高度模拟内容溢出
    page.set_viewport_size({"width": 1280, "height": 600})

    # 获取页面滚动高度
    scroll_height = page.evaluate("document.body.scrollHeight")
    client_height = page.evaluate("document.body.clientHeight")

    # 如果内容超出视口，验证可以滚动
    if scroll_height > client_height:
        # 滚动到页面底部
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

        # 验证滚动位置已改变
        scroll_y = page.evaluate("window.scrollY")
        assert scroll_y > 0, "页面应该可以向下滚动"


def test_gallery_page_scrollable_when_content_overflows(page: Page, base_url: str):
    """测试 gallery 页面在内容溢出时可滚动"""
    page.goto(f"{base_url}/static/gallery.html")

    # 设置较小的视口高度模拟内容溢出
    page.set_viewport_size({"width": 1280, "height": 600})

    # 获取页面滚动高度
    scroll_height = page.evaluate("document.body.scrollHeight")
    client_height = page.evaluate("document.body.clientHeight")

    # 如果内容超出视口，验证可以滚动
    if scroll_height > client_height:
        # 滚动到页面底部
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

        # 验证滚动位置已改变
        scroll_y = page.evaluate("window.scrollY")
        assert scroll_y > 0, "页面应该可以向下滚动"


def test_index_page_messages_scrollable(page: Page, base_url: str):
    """测试 index 页面消息列表可滚动"""
    page.goto(f"{base_url}/static/index.html")

    # 消息列表应该有独立的滚动容器
    messages_list = page.locator(".messages-list")

    # 验证消息列表存在
    expect(messages_list).to_be_visible()

    # 验证消息列表有 overflow-y: auto 或 scroll
    overflow_y = messages_list.evaluate(
        "el => window.getComputedStyle(el).overflowY"
    )
    assert overflow_y in ["auto", "scroll"], f"消息列表应该可滚动，当前 overflow-y: {overflow_y}"
