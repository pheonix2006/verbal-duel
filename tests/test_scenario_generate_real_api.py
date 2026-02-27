"""场景生成真实 API 测试

用于调试场景生成 API 的问题，调用真实的 LLM API。
"""
import os
import sys
import traceback

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.voice_chat.core.config import get_config, reset_config
from src.voice_chat.services.scenario import ScenarioGenerator


class TestScenarioGenerateRealAPI:
    """真实 API 调用测试 - 用于调试"""

    def test_generate_scenario_real_api_minimax(self):
        """测试使用真实 MiniMax API 生成场景

        此测试调用真实 API，用于调试网络或 API 问题。
        """
        # 重新加载配置
        reset_config()
        config = get_config()

        api_key = config.openrouter_api_key
        base_url = config.openrouter_base_url
        scenario_model = config.scenario_model

        print(f"\n=== API 配置 ===")
        print(f"API Key: {api_key[:10]}...{api_key[-4:] if len(api_key) > 14 else '(太短)'}")
        print(f"Base URL: {base_url}")
        print(f"Scenario Model: {scenario_model}")

        assert api_key, "API Key 未配置，请检查 config.json"

        generator = ScenarioGenerator(
            api_key=api_key,
            base_url=base_url,
            scenario_model=scenario_model
        )

        print(f"\n=== 开始调用 API ===")
        try:
            scenario = generator.generate(
                user_preference="casual conversation",
                difficulty="beginner",
                scenario_type="daily"
            )
            print(f"\n=== 生成成功 ===")
            print(f"场景 ID: {scenario.scenario_id}")
            print(f"标题: {scenario.title}")
            print(f"NPC: {scenario.npc_name} ({scenario.npc_role})")
            print(f"设置: {scenario.setting[:100]}...")

            # 验证返回的场景数据
            assert scenario.title, "标题不能为空"
            assert scenario.npc_name, "NPC 名称不能为空"
            assert scenario.setting, "场景设置不能为空"

        except Exception as e:
            print(f"\n=== API 调用失败 ===")
            print(f"异常类型: {type(e).__name__}")
            print(f"异常信息: {str(e)}")
            print(f"\n完整堆栈:\n{traceback.format_exc()}")

            # 打印更多调试信息
            if hasattr(e, 'response'):
                print(f"\n响应对象: {e.response}")
                if hasattr(e.response, 'status_code'):
                    print(f"HTTP 状态码: {e.response.status_code}")
                if hasattr(e.response, 'text'):
                    print(f"响应内容: {e.response.text[:500]}")

            raise  # 重新抛出异常以让测试失败

    def test_openai_client_connection(self):
        """测试 OpenAI 客户端连接"""
        from openai import OpenAI

        config = get_config()
        api_key = config.openrouter_api_key
        base_url = config.openrouter_base_url

        print(f"\n=== 测试 OpenAI 客户端连接 ===")
        print(f"Base URL: {base_url}")

        client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )

        # 测试一个简单的请求
        try:
            response = client.chat.completions.create(
                model="minimax/minimax-m2-5.5",
                messages=[
                    {"role": "user", "content": "Say 'hello' in JSON format: {\"greeting\": \"hello\"}"}
                ],
                max_tokens=50
            )
            print(f"响应: {response.choices[0].message.content}")
            assert response.choices, "应该有响应内容"
        except Exception as e:
            print(f"\n连接失败:")
            print(f"异常类型: {type(e).__name__}")
            print(f"异常信息: {str(e)}")
            print(f"\n完整堆栈:\n{traceback.format_exc()}")
            raise
