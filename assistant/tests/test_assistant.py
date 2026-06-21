"""Tests for the assistant router/tool-dispatch logic.

The LLM is mocked (injected via the `_chat` parameter) so these tests are
deterministic and never hit the network. They verify that:
  - a direct answer passes through untouched,
  - an emitted action triggers the right local tool with the right args,
  - the real tool output is fed back for the final answer,
  - malformed/unknown actions degrade gracefully.
"""
import json

from assistant import service


def test_direct_answer_no_tool():
    def fake_chat(messages, **kw):
        return "Mulching helps retain soil moisture."
    out = service.ask("How does mulching help?", _chat=fake_chat)
    assert out["tool_used"] is None
    assert "Mulching" in out["reply"]


def test_action_triggers_tool_and_grounds_answer():
    calls = {"n": 0}

    def fake_chat(messages, **kw):
        calls["n"] += 1
        if calls["n"] == 1:
            return ('```action\n{"tool": "recommend_fertilizer", '
                    '"args": {"crop": "rice", "area_ha": 1}}\n```')
        # second call should contain the real tool JSON in the prompt
        assert "fertilizer_plan" in messages[-1]["content"]
        return "Apply DAP, Urea and MOP as listed."
    out = service.ask("Fertilizer for 1 ha rice?", _chat=fake_chat)
    assert out["tool_used"] == "recommend_fertilizer"
    assert out["tool_result"]["crop"] == "rice"
    assert calls["n"] == 2


def test_bare_json_action_parsed():
    def fake_chat(messages, **kw):
        if messages[-1]["role"] == "user" and "Tool `" in messages[-1]["content"]:
            return "Grounded answer."
        return '{"tool": "recommend_crop", "args": {"N":90,"P":42,"K":43,' \
               '"temperature":20.9,"humidity":82,"ph":6.5,"rainfall":202.9}}'
    out = service.ask("best crop?", _chat=fake_chat)
    assert out["tool_used"] == "recommend_crop"
    assert "recommendations" in out["tool_result"]


def test_unknown_tool_treated_as_plain_reply():
    def fake_chat(messages, **kw):
        return '```action\n{"tool": "launch_rocket", "args": {}}\n```'
    out = service.ask("do something", _chat=fake_chat)
    assert out["tool_used"] is None  # unknown tool -> not dispatched


def test_tool_error_surfaced_for_graceful_reply():
    def fake_chat(messages, **kw):
        if any("error" in m["content"] for m in messages if m["role"] == "user"):
            return "Sorry, I need a valid commodity."
        return '```action\n{"tool": "forecast_price", "args": {"commodity": "Nonsense"}}\n```'
    out = service.ask("price of nonsense?", _chat=fake_chat)
    assert out["tool_used"] == "forecast_price"
    assert out["tool_error"] is not None
