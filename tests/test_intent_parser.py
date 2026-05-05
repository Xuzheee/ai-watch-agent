from ai_watch_agent.nodes.intent_parser import intent_parser_node, parse_intent


def test_parse_add_targets_chinese():
    intent = parse_intent("帮我追踪 GPT-4o 和 Claude")

    assert intent["intent_type"] == "add_target"
    assert intent["targets_to_add"] == ["GPT-4o", "Claude"]
    assert intent["targets_to_remove"] == []


def test_parse_additional_target():
    intent = parse_intent("把 Gemini 也加进去")

    assert intent["intent_type"] == "add_target"
    assert intent["targets_to_add"] == ["Gemini"]
    assert intent["targets_to_remove"] == []


def test_parse_remove_and_add():
    intent = parse_intent("去掉 GPT-4o，加上 Llama 3")

    assert intent["intent_type"] == "update_target"
    assert intent["targets_to_remove"] == ["GPT-4o"]
    assert intent["targets_to_add"] == ["Llama 3"]


def test_parse_list_targets():
    intent = parse_intent("现在追踪哪些产品？")

    assert intent["intent_type"] == "list_targets"


def test_parse_full_report():
    intent = parse_intent("生成最近的完整舆情报告")

    assert intent["intent_type"] == "full_report"
    assert intent["report_scope"] == "full"


def test_chinese_command_prefixes_are_not_targets():
    intent = parse_intent("帮我把 Gemini 也加进去")

    assert intent["targets_to_add"] == ["Gemini"]
    assert "帮我" not in intent["targets_to_add"]
    assert "把" not in intent["targets_to_add"]


def test_intent_parser_node_uses_latest_user_message():
    state = {
        "messages": [
            {"content": "帮我追踪 Claude"},
            {"content": "去掉 GPT-4o"},
        ],
    }

    result = intent_parser_node(state)
    intent = result["user_intent"]

    assert intent["intent_type"] == "remove_target"
    assert intent["targets_to_remove"] == ["GPT-4o"]


def test_intent_parser_node_accepts_plain_string_messages():
    state = {"messages": ["帮我追踪 Claude", "去掉 GPT-4o"]}

    result = intent_parser_node(state)
    intent = result["user_intent"]

    assert intent["intent_type"] == "remove_target"
    assert intent["targets_to_remove"] == ["GPT-4o"]
