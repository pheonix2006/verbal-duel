"""
Role-play Agent 端到端测试
使用 Playwright 验证完整的用户流程
"""
import asyncio
from playwright.async_api import async_playwright
from playwright.sync_api import Page, expect
import os
import json


def test_scenario_prompt_sync_in_practice_mode(page: Page, base_url: str):
    """测试场景模式下系统提示词 UI 是否正确显示场景提示词

    测试策略：
    1. 先访问页面让 DOM 加载完成
    2. 设置 sessionStorage 中的场景数据
    3. 手动调用 loadScenario() 函数来测试提示词同步功能
    """
    # 模拟场景数据（包含所有必要字段）
    scenario = {
        "scenario_id": "test-scenario-001",
        "title": "咖啡店点餐",
        "setting": "一家温馨的咖啡店",
        "atmosphere": "轻松愉快",
        "npc_name": "Barista Emma",
        "npc_role": "咖啡师",
        "npc_personality": "友好热情",
        "npc_speech_style": "口语化、友好",
        "player_role": "顾客",
        "primary_goal": "成功点一杯咖啡",
        "luna_briefing": "欢迎来到咖啡店！",
        "vocab_booster": []
    }

    # 访问主页（不带 mode=practice，避免触发 init 中的 loadScenario）
    page.goto(f"{base_url}/")

    # 等待页面加载完成
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    # 在 sessionStorage 中设置场景数据
    scenario_dict_str = json.dumps(scenario, ensure_ascii=False)
    escaped_json = scenario_dict_str.replace("'", "\\'")
    page.evaluate(f"sessionStorage.setItem('practiceScenario', '{escaped_json}');")

    # 验证 sessionStorage 设置成功
    stored_data = page.evaluate("sessionStorage.getItem('practiceScenario')")
    assert stored_data is not None, "sessionStorage 应该有场景数据"

    # 手动调用 loadScenario() 函数
    # 这是测试的核心：验证 loadScenario 能正确同步场景提示词到 UI
    page.evaluate("loadScenario();")

    # 等待一下让 UI 更新
    page.wait_for_timeout(500)

    # 检查系统提示词预览是否包含场景信息
    prompt_element = page.locator('#systemPromptPreview')
    expect(prompt_element).to_be_visible()

    prompt_preview = prompt_element.text_content()

    # 验证提示词包含场景关键词
    expected_keywords = ['场景', '咖啡店点餐', 'NPC', '咖啡师', '顾客']
    found_keywords = [kw for kw in expected_keywords if kw in prompt_preview]

    assert found_keywords, \
        f"提示词预览应包含场景信息，期望关键词: {expected_keywords}，实际内容: {prompt_preview}"


async def test_roleplay_flow():
    """测试 Role-play Agent 完整流程"""
    screenshots_dir = "E:/Project/English/test_e2e_screenshots"
    os.makedirs(screenshots_dir, exist_ok=True)

    async with async_playwright() as p:
        # 使用 Chrome 通道
        browser = await p.chromium.launch(channel="chrome", headless=False)

        # 创建 context 并授予麦克风权限（关键！）
        context = await browser.new_context(
            permissions=['microphone']
        )
        page = await context.new_page()

        # 收集控制台消息
        console_messages = []
        page.on("console", lambda msg: console_messages.append(f"[{msg.type}] {msg.text}"))

        # 收集网络请求
        network_requests = []
        page.on("request", lambda req: network_requests.append(f"-> {req.method} {req.url}"))
        page.on("response", lambda res: network_requests.append(f"<- {res.status} {res.url}"))

        test_results = {
            "lobby_access": False,
            "draw_scenario": False,
            "scenario_card_display": False,
            "start_practice": False,
            "url_redirect": False,
            "scenario_brief_display": False,
            "scenario_in_session": False
        }

        scenario_data = None

        try:
            print("=" * 60)
            print("Role-play Agent E2E 测试")
            print("=" * 60)

            # Step 1: 导航到 lobby 页面
            print("\n[Step 1] 导航到 lobby 页面...")
            await page.goto("http://localhost:8001/lobby", wait_until="networkidle")
            await page.screenshot(path=f"{screenshots_dir}/01_lobby_page.png", full_page=True)
            test_results["lobby_access"] = True
            print("  [OK] Lobby 页面加载完成")

            # Step 2: 点击抽卡按钮
            print("\n[Step 2] 点击抽卡按钮...")
            draw_button = await page.wait_for_selector("#drawButton", timeout=5000)
            await draw_button.click()
            print("  [OK] 已点击抽卡按钮")

            # Step 3: 等待场景生成完成（最多等待 60 秒）
            print("\n[Step 3] 等待场景生成...")
            try:
                # 等待加载状态出现
                await page.wait_for_selector("#loadingState:not(.hidden)", timeout=3000)
                print("  [INFO] 场景生成中...")

                # 等待结果区域显示（场景生成完成）
                await page.wait_for_selector("#drawResult:not(.hidden)", timeout=60000)
                await page.screenshot(path=f"{screenshots_dir}/02_scenario_generated.png", full_page=True)
                test_results["draw_scenario"] = True
                test_results["scenario_card_display"] = True
                print("  [OK] 场景生成完成")

                # 读取场景卡片内容
                card_title = await page.locator("#cardTitle").inner_text()
                card_setting = await page.locator("#cardSetting").inner_text()
                npc_name = await page.locator("#npcName").inner_text()
                player_role = await page.locator("#playerRole").inner_text()
                primary_goal = await page.locator("#primaryGoal").inner_text()

                print(f"\n  场景信息:")
                print(f"    - 标题: {card_title}")
                print(f"    - 背景: {card_setting[:80]}...")
                print(f"    - NPC: {npc_name}")
                print(f"    - 玩家角色: {player_role}")
                print(f"    - 目标: {primary_goal[:80]}...")

            except Exception as e:
                print(f"  [FAIL] 场景生成超时: {e}")
                await page.screenshot(path=f"{screenshots_dir}/error_generation_timeout.png", full_page=True)

            # Step 4: 点击开始练习按钮
            if test_results["draw_scenario"]:
                print("\n[Step 4] 点击开始练习按钮...")

                start_button = await page.wait_for_selector("#startPracticeBtn", timeout=5000)
                await start_button.click()

                # 等待页面跳转
                await page.wait_for_url(lambda url: "mode=practice" in url, timeout=10000)
                current_url = page.url
                print(f"  [OK] 页面跳转到: {current_url}")
                test_results["start_practice"] = True
                test_results["url_redirect"] = True

                # Step 5: 等待页面初始化完成
                print("\n[Step 5] 等待练习页面初始化...")
                await page.wait_for_load_state("networkidle")
                await page.wait_for_timeout(3000)  # 给 JavaScript 时间执行

                await page.screenshot(path=f"{screenshots_dir}/03_practice_page_initial.png", full_page=True)

                # Step 6: 验证场景简报显示
                print("\n[Step 6] 验证场景简报显示...")

                # 检查 sessionStorage 中的场景数据
                scenario_json = await page.evaluate("() => sessionStorage.getItem('practiceScenario')")

                if scenario_json:
                    scenario_data = json.loads(scenario_json)
                    test_results["scenario_in_session"] = True
                    print(f"\n  sessionStorage 中的场景数据:")
                    print(f"    - title: {scenario_data.get('title')}")
                    print(f"    - setting: {scenario_data.get('setting', '')[:60]}...")
                    print(f"    - npc_name: {scenario_data.get('npc_name')}")
                    print(f"    - player_role: {scenario_data.get('player_role')}")
                    print(f"    - primary_goal: {scenario_data.get('primary_goal', '')[:60]}...")
                    print(f"    - luna_briefing: {scenario_data.get('luna_briefing', '')[:60]}...")
                else:
                    print("  [WARN] sessionStorage 中没有场景数据")

                # 检查 DOM 中是否有场景简报元素
                briefing_element = await page.query_selector(".scenario-briefing")
                if briefing_element:
                    briefing_text = await briefing_element.inner_text()
                    print(f"\n  [OK] 场景简报已显示:")
                    print(f"    {briefing_text[:300]}...")
                    test_results["scenario_brief_display"] = True
                else:
                    print("  [WARN] DOM 中未找到 .scenario-briefing 元素")

                    # 打印相关控制台消息帮助调试
                    scenario_logs = [msg for msg in console_messages if "场景" in msg or "scenario" in msg.lower() or "error" in msg.lower()]
                    if scenario_logs:
                        print("  [DEBUG] 相关控制台消息:")
                        for log in scenario_logs[-10:]:
                            print(f"    {log}")

                await page.screenshot(path=f"{screenshots_dir}/04_final_state.png", full_page=True)

            # 打印测试结果
            print("\n" + "=" * 60)
            print("测试结果汇总")
            print("=" * 60)

            for key, passed in test_results.items():
                status = "PASS" if passed else "FAIL"
                print(f"  {key}: [{status}]")

            all_passed = all(test_results.values())
            print(f"\n总体结果: {'ALL PASSED' if all_passed else 'SOME TESTS FAILED'}")

            # 保存详细的测试报告
            report = {
                "test_results": test_results,
                "scenario_data": scenario_data,
                "console_messages": console_messages[-50:],
                "network_requests": network_requests[-30:],
                "screenshots": [
                    f"{screenshots_dir}/01_lobby_page.png",
                    f"{screenshots_dir}/02_scenario_generated.png",
                    f"{screenshots_dir}/03_practice_page_initial.png",
                    f"{screenshots_dir}/04_final_state.png"
                ]
            }

            with open(f"{screenshots_dir}/test_report.json", "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            print(f"\n测试报告已保存: {screenshots_dir}/test_report.json")
            print(f"截图保存在: {screenshots_dir}")

        except Exception as e:
            print(f"\n错误: {e}")
            import traceback
            traceback.print_exc()
            await page.screenshot(path=f"{screenshots_dir}/error.png", full_page=True)
        finally:
            await browser.close()

    return test_results


if __name__ == "__main__":
    asyncio.run(test_roleplay_flow())
