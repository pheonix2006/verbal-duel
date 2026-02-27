# 测试基线报告

## 概要信息

- **日期**: 2026-02-26
- **总测试数**: 494
- **通过数**: 444
- **失败数**: 43
- **跳过数**: 7
- **警告数**: 60
- **总耗时**: 171.88s (约 2 分 52 秒)

## 状态: 重构前测试未完全通过

**警告**: 存在 43 个失败的测试，需要在重构前修复或确认这些失败是可以接受的已知问题。

---

## 失败测试列表

### 1. E2E/UI 测试 (Playwright) - 13 个失败

这些测试需要浏览器环境，可能是 CI/本地环境配置问题：

```
tests/e2e/test_scroll_visibility.py::test_lobby_page_scrollable_when_content_overflows[chromium]
tests/e2e/test_scroll_visibility.py::test_gallery_page_scrollable_when_content_overflows[chromium]
tests/e2e/test_scroll_visibility.py::test_index_page_messages_scrollable[chromium]
tests/test_e2e_playwright.py::test_scenario_prompt_sync_in_practice_mode[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_floating_nav_exists_on_home_page[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_floating_nav_exists_on_lobby_page[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_floating_nav_exists_on_gallery_page[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_click_toggle_opens_menu[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_click_outside_closes_menu[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_escape_key_closes_menu[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_navigate_to_lobby_from_home[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_navigate_to_gallery_from_home[chromium]
tests/test_floating_navigation.py::TestFloatingNavigation::test_active_state_on_current_page[chromium]
```

### 2. API 音频格式测试 - 2 个失败

需要真实 API 连接：

```
tests/test_api_audio_format.py::TestWithRealAPIData::test_fetch_and_analyze_real_audio_data
tests/test_api_audio_format.py::TestWithRealAPIData::test_convert_real_api_audio_with_processor
```

### 3. ChatManager 单元测试 - 8 个失败

核心功能测试失败，需要关注：

```
tests/test_chat.py::TestChatManagerUnit::test_clear_history - AssertionError
tests/test_chat.py::TestChatManagerUnit::test_get_history - AssertionError
tests/test_chat.py::TestChatManagerUnit::test_set_history - AttributeError
tests/test_chat.py::TestChatManagerUnit::test_get_history_summary - AssertionError
tests/test_chat.py::TestChatManagerUnit::test_get_history_summary_with_audio_only
tests/test_chat.py::TestChatManagerUnit::test_set_history_creates_copy
tests/test_chat.py::TestChatManagerUnit::test_get_history_summary_with_text_only
tests/test_chat.py::TestChatManagerUnit::test_get_history_summary_with_mixed_content
```

### 4. ChatManager 集成测试 - 4 个失败

```
tests/test_chat.py::TestChatManagerIntegration::test_real_api_clear_history
tests/test_chat.py::TestChatManagerIntegration::test_get_history_summary_integration
tests/test_chat.py::TestChatManagerIntegration::test_real_api_conversation_history_management
tests/test_chat.py::TestChatManagerIntegration::test_real_api_set_and_restore_history
```

### 5. 音频转换测试 - 2 个失败

```
tests/test_chat_audio_conversion.py::TestChatAudioConversion::test_chat_method_handles_pcm16_conversion_error
tests/test_e2e_audio_conversion.py::TestE2EAudioConversion::test_full_flow_with_backend_conversion
tests/test_e2e_audio_conversion.py::TestE2EAudioConversion::test_pcm16_conversion_error_returns_error
```

### 6. 聊天历史测试 - 4 个失败

```
tests/test_chat_history.py::TestChatHistory::test_history_format_after_first_message
tests/test_chat_history.py::TestChatHistory::test_history_format_with_multiple_messages
tests/test_chat_history.py::TestChatHistory::test_prepare_messages_with_history
tests/test_chat_history.py::TestChatHistory::test_history_format_is_simple_string
```

### 7. E2E 角色扮演测试 - 1 个失败

```
tests/test_e2e_playwright.py::test_roleplay_flow
```

### 8. 完整集成测试 - 5 个失败

```
tests/test_full_integration.py::TestFullChatFlow::test_chat_with_empty_audio_data
tests/test_full_integration.py::TestFullChatFlow::test_full_chat_flow_with_pcm16_response
tests/test_full_integration.py::TestFullChatFlow::test_chat_with_mock_openai_response
tests/test_full_integration.py::TestFullChatFlow::test_chat_without_backend_conversion
tests/test_full_integration.py::TestFullChatFlow::test_pcm16_conversion_error_handling
```

### 9. WebM 流程测试 - 1 个失败

```
tests/test_webm_base64_format.py::test_wav_to_api_flow - ValueError: too many values to unpack
```

### 10. 场景生成测试 - 1 个失败

```
tests/test_scenario_generate_real_api.py::TestScenarioGenerateRealAPI::test_openai_client_connection - openai.PermissionDeniedError
```

### 11. WAV Base64 格式测试 - 1 个失败

```
tests/test_wav_base64_format.py::test_real_api_data_format - openai.PermissionDeniedError
```

### 12. 会话 API 测试 - 1 个失败

```
tests/test_conversations_api.py::TestConversationsAPI::test_get_conversations_ordering
```

---

## 失败原因分类

### 需要外部服务/API 的测试 (约 5 个)
- 需要 OpenAI API 连接
- 可能因 API Key 权限或网络问题失败

### 需要浏览器环境的 E2E 测试 (约 14 个)
- Playwright 测试
- 需要服务器运行在 localhost:8001
- 可能因浏览器未安装或服务器未启动失败

### 核心功能测试失败 (约 24 个)
- ChatManager 相关测试
- 历史记录功能测试
- 音频转换功能测试
- **这些是重构前必须修复的关键测试**

---

## 完整测试输出

### 测试统计摘要

```
=========================== short test summary info ===========================
FAILED tests/e2e/test_scroll_visibility.py::test_lobby_page_scrollable_when_content_overflows[chromium]
FAILED tests/e2e/test_scroll_visibility.py::test_gallery_page_scrollable_when_content_overflows[chromium]
FAILED tests/e2e/test_scroll_visibility.py::test_index_page_messages_scrollable[chromium]
FAILED tests/test_e2e_playwright.py::test_scenario_prompt_sync_in_practice_mode[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_floating_nav_exists_on_home_page[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_floating_nav_exists_on_lobby_page[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_floating_nav_exists_on_gallery_page[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_click_toggle_opens_menu[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_click_outside_closes_menu[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_escape_key_closes_menu[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_navigate_to_lobby_from_home[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_navigate_to_gallery_from_home[chromium]
FAILED tests/test_floating_navigation.py::TestFloatingNavigation::test_active_state_on_current_page[chromium]
FAILED tests/test_api_audio_format.py::TestWithRealAPIData::test_fetch_and_analyze_real_audio_data
FAILED tests/test_api_audio_format.py::TestWithRealAPIData::test_convert_real_api_audio_with_processor
FAILED tests/test_chat.py::TestChatManagerUnit::test_clear_history - AssertionError
FAILED tests/test_chat.py::TestChatManagerUnit::test_get_history - AssertionError
FAILED tests/test_chat.py::TestChatManagerUnit::test_set_history - AttributeError
FAILED tests/test_chat.py::TestChatManagerUnit::test_get_history_summary - AssertionError
FAILED tests/test_chat.py::TestChatManagerUnit::test_get_history_summary_with_audio_only
FAILED tests/test_chat.py::TestChatManagerUnit::test_set_history_creates_copy
FAILED tests/test_chat.py::TestChatManagerUnit::test_get_history_summary_with_text_only
FAILED tests/test_chat.py::TestChatManagerUnit::test_get_history_summary_with_mixed_content
FAILED tests/test_chat.py::TestChatManagerIntegration::test_real_api_clear_history
FAILED tests/test_chat.py::TestChatManagerIntegration::test_get_history_summary_integration
FAILED tests/test_chat.py::TestChatManagerIntegration::test_real_api_conversation_history_management
FAILED tests/test_chat.py::TestChatManagerIntegration::test_real_api_set_and_restore_history
FAILED tests/test_chat_audio_conversion.py::TestChatAudioConversion::test_chat_method_handles_pcm16_conversion_error
FAILED tests/test_chat_history.py::TestChatHistory::test_history_format_after_first_message
FAILED tests/test_chat_history.py::TestChatHistory::test_history_format_with_multiple_messages
FAILED tests/test_chat_history.py::TestChatHistory::test_prepare_messages_with_history
FAILED tests/test_chat_history.py::TestChatHistory::test_history_format_is_simple_string
FAILED tests/test_conversations_api.py::TestConversationsAPI::test_get_conversations_ordering
FAILED tests/test_e2e_audio_conversion.py::TestE2EAudioConversion::test_full_flow_with_backend_conversion
FAILED tests/test_e2e_audio_conversion.py::TestE2EAudioConversion::test_pcm16_conversion_error_returns_error
FAILED tests/test_e2e_playwright.py::test_roleplay_flow
FAILED tests/test_full_integration.py::TestFullChatFlow::test_chat_with_empty_audio_data
FAILED tests/test_full_integration.py::TestFullChatFlow::test_full_chat_flow_with_pcm16_response
FAILED tests/test_full_integration.py::TestFullChatFlow::test_chat_with_mock_openai_response
FAILED tests/test_full_integration.py::TestFullChatFlow::test_chat_without_backend_conversion
FAILED tests/test_full_integration.py::TestFullChatFlow::test_pcm16_conversion_error_handling
FAILED tests/test_webm_base64_format.py::test_wav_to_api_flow - ValueError
FAILED tests/test_scenario_generate_real_api.py::TestScenarioGenerateRealAPI::test_openai_client_connection
FAILED tests/test_wav_base64_format.py::test_real_api_data_format - openai.PermissionDeniedError
===== 43 failed, 444 passed, 7 skipped, 60 warnings in 171.88s (0:02:51) ======
```

---

## 建议

### 重构前必须处理的问题

1. **ChatManager 核心测试** - 8 个单元测试 + 4 个集成测试失败
   - 这些是核心业务逻辑，重构前必须修复
   - 涉及 `clear_history`, `get_history`, `set_history`, `get_history_summary` 等关键方法

2. **聊天历史功能测试** - 4 个测试失败
   - 历史记录格式和消息准备功能有问题

3. **音频转换功能** - 多个测试失败
   - PCM16 转换错误处理
   - 完整流程测试

### 可以暂时跳过的测试

1. **Playwright E2E 测试** - 需要专门的 CI 环境配置
2. **需要真实 API 的测试** - 可以在 mock 环境下运行

---

## 运行命令

```bash
# 完整测试
uv run pytest tests/ -v --tb=short

# 排除 E2E 测试
uv run pytest tests/ -v --tb=short --ignore=tests/e2e/ --ignore=tests/test_e2e_playwright.py --ignore=tests/test_floating_navigation.py

# 仅运行单元测试
uv run pytest tests/ -v --tb=short -m "not e2e"
```
