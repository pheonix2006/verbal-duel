"""
浮动导航按钮 E2E 测试
"""
import re
import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:8001"


class TestFloatingNavigation:
    """浮动导航按钮测试套件"""

    def test_floating_nav_exists_on_home_page(self, page: Page):
        """主页应显示浮动导航按钮"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        expect(nav).to_be_visible()

    def test_floating_nav_exists_on_lobby_page(self, page: Page):
        """大厅页应显示浮动导航按钮"""
        page.goto(BASE_URL + "/lobby")
        nav = page.locator("#floatingNav")
        expect(nav).to_be_visible()

    def test_floating_nav_exists_on_gallery_page(self, page: Page):
        """图鉴页应显示浮动导航按钮"""
        page.goto(BASE_URL + "/gallery")
        nav = page.locator("#floatingNav")
        expect(nav).to_be_visible()

    def test_click_toggle_opens_menu(self, page: Page):
        """点击按钮应展开菜单"""
        page.goto(BASE_URL + "/", wait_until="networkidle")
        nav = page.locator("#floatingNav")
        toggle = page.locator("#floatingNavToggle")
        menu = page.locator(".floating-nav-menu")

        # 等待页面加载完成（等待浮动导航按钮可交互）
        expect(toggle).to_be_visible()

        # 初始状态菜单隐藏（没有 open 类）
        expect(nav).not_to_have_class(re.compile(r".*\bopen\b.*"))

        # 使用 JavaScript 触发点击（确保事件监听器被正确触发）
        toggle.dispatch_event("click")

        # 菜单展开（有 open 类）
        expect(nav).to_have_class(re.compile(r".*\bopen\b.*"))
        expect(menu).to_be_visible()

    def test_click_outside_closes_menu(self, page: Page):
        """点击外部区域应关闭菜单"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        toggle = page.locator("#floatingNavToggle")

        # 打开菜单
        toggle.click()
        expect(nav).to_have_class(re.compile(r".*\bopen\b.*"))

        # 点击页面其他区域
        page.locator("body").click(position={"x": 100, "y": 100})

        # 菜单关闭
        expect(nav).not_to_have_class(re.compile(r".*\bopen\b.*"))

    def test_escape_key_closes_menu(self, page: Page):
        """按 ESC 键应关闭菜单"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        toggle = page.locator("#floatingNavToggle")

        # 打开菜单
        toggle.click()
        expect(nav).to_have_class(re.compile(r".*\bopen\b.*"))

        # 按 ESC
        page.keyboard.press("Escape")

        # 菜单关闭
        expect(nav).not_to_have_class(re.compile(r".*\bopen\b.*"))

    def test_navigate_to_lobby_from_home(self, page: Page):
        """从主页导航到大厅页"""
        page.goto(BASE_URL + "/")
        toggle = page.locator("#floatingNavToggle")
        toggle.click()

        # 等待菜单展开
        page.wait_for_selector("#floatingNav.open")

        # 点击口语练习链接
        page.locator(".floating-nav-item[href='/lobby']").click()

        # 验证跳转
        expect(page).to_have_url(BASE_URL + "/lobby")

    def test_navigate_to_gallery_from_home(self, page: Page):
        """从主页导航到图鉴页"""
        page.goto(BASE_URL + "/")
        toggle = page.locator("#floatingNavToggle")
        toggle.click()

        # 等待菜单展开
        page.wait_for_selector("#floatingNav.open")

        # 点击图鉴链接
        page.locator(".floating-nav-item[href='/gallery']").click()

        # 验证跳转
        expect(page).to_have_url(BASE_URL + "/gallery")

    def test_active_state_on_current_page(self, page: Page):
        """当前页面的导航项应有 active 状态"""
        # 主页
        page.goto(BASE_URL + "/")
        home_item = page.locator(".floating-nav-item[href='/']")
        expect(home_item).to_have_class(re.compile(r".*\bactive\b.*"))

        # 大厅页
        page.goto(BASE_URL + "/lobby")
        lobby_item = page.locator(".floating-nav-item[href='/lobby']")
        expect(lobby_item).to_have_class(re.compile(r".*\bactive\b.*"))

        # 图鉴页
        page.goto(BASE_URL + "/gallery")
        gallery_item = page.locator(".floating-nav-item[href='/gallery']")
        expect(gallery_item).to_have_class(re.compile(r".*\bactive\b.*"))
