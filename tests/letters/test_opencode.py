import json
from pathlib import Path

import pytest

from letters.opencode import build_command, parse_events


def _event(event_type, part, session="ses_test"):
    return json.dumps({"type": event_type, "sessionID": session, "part": part})


def test_parse_events_extracts_response_and_usage():
    stdout = "\n".join(
        [
            _event("step_start", {"type": "step-start"}),
            _event(
                "text",
                {
                    "type": "text",
                    "text": json.dumps(
                        {
                            "subject_id": "sub-01",
                            "letter": "hello",
                            "used_fact_ids": [],
                        }
                    ),
                },
            ),
            _event(
                "step_finish",
                {
                    "type": "step-finish",
                    "reason": "stop",
                    "tokens": {"total": 10},
                    "cost": 0.01,
                },
            ),
        ]
    )
    result = parse_events(stdout)
    assert result.response["subject_id"] == "sub-01"
    assert result.tokens["total"] == 10
    assert result.cost == 0.01


def test_parse_events_extracts_object_before_trailing_commentary():
    response = {
        "subject_id": "sub-01",
        "letter": "hello",
        "used_fact_ids": [],
    }
    stdout = "\n".join(
        [
            _event(
                "text",
                {
                    "type": "text",
                    "text": (
                        json.dumps(response)
                        + "\nExplanation with another {not-json} block."
                    ),
                },
            ),
            _event("step_finish", {"reason": "stop", "tokens": {}, "cost": 0.01}),
        ]
    )

    result = parse_events(stdout)

    assert result.response == response


@pytest.mark.parametrize(
    "stdout,error",
    [
        ("not-json", "invalid OpenCode event JSON"),
        (_event("text", {"type": "text", "text": "{}"}), "without step_finish"),
        (
            "\n".join(
                [
                    _event("text", {"type": "text", "text": "not-json"}),
                    _event("step_finish", {"reason": "stop"}),
                ]
            ),
            "not one JSON object",
        ),
    ],
)
def test_parse_events_rejects_bad_streams(stdout, error):
    with pytest.raises(ValueError, match=error):
        parse_events(stdout)


def test_command_uses_explicit_model_and_auto_permission():
    command = build_command(
        model="minimax/MiniMax-M3",
        title="letter",
        attachments=[Path("packet.json")],
        message="generate",
    )
    assert "--pure" in command
    assert "--auto" in command
    assert command[command.index("--agent") + 1] == "general"
    assert command[command.index("--variant") + 1] == "none"
    assert command[command.index("--model") + 1] == "minimax/MiniMax-M3"
