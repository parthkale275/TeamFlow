from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from google.genai import errors

from teamflow.services.ai_task_parser import (
    TOOL,
    AIServiceError,
    GeminiTaskParser,
)


@pytest.fixture
def mock_client(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(
        "teamflow.services.ai_task_parser.genai.Client",
        MagicMock(return_value=client),
    )
    return client


def make_function_call(name="create_task_draft", args=None):
    return SimpleNamespace(
        name=name,
        args=args
        if args is not None
        else {
            "title": "Review the pull request",
            "description": "Check the implementation.",
            "assignee_hint": "riya",
            "due_date": "2026-12-12",
        },
    )


def test_parser_returns_function_arguments(mock_client):
    expected = {
        "title": "Review the pull request",
        "description": "Check the implementation.",
        "assignee_hint": "riya",
        "due_date": "2026-12-12",
    }
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=[make_function_call(args=expected)]
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")
    result = parser.parse("Ask Riya to review the PR", "2026-12-09")

    assert result == expected
    mock_client.models.generate_content.assert_called_once()


def test_parser_uses_expected_generation_configuration(mock_client):
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=[make_function_call()]
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")
    parser.parse("Review the PR", "2026-12-09")

    call = mock_client.models.generate_content.call_args
    assert call.kwargs["model"] == "test-model"
    config = call.kwargs["config"]

    assert config.temperature == 0
    assert config.max_output_tokens == 400
    assert config.system_instruction.endswith("Today is 2026-12-09.\n")
    assert config.tools == [TOOL]


def test_parser_rejects_missing_function_call(mock_client):
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=None
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")

    with pytest.raises(AIServiceError, match="invalid number"):
        parser.parse("Review the PR", "2026-12-09")


def test_parser_rejects_multiple_function_calls(mock_client):
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=[
            make_function_call(),
            make_function_call(),
        ]
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")

    with pytest.raises(AIServiceError, match="invalid number"):
        parser.parse("Review the PR", "2026-12-09")


def test_parser_rejects_unexpected_function_name(mock_client):
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=[make_function_call(name="unexpected_function")]
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")

    with pytest.raises(AIServiceError, match="unexpected function"):
        parser.parse("Review the PR", "2026-12-09")


def test_parser_rejects_non_dictionary_arguments(mock_client):
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=[make_function_call(args=None)]
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")

    # Replace the function call with arguments of the wrong type.
    mock_client.models.generate_content.return_value = SimpleNamespace(
        function_calls=[make_function_call(args="invalid")]
    )

    with pytest.raises(AIServiceError, match="invalid task data"):
        parser.parse("Review the PR", "2026-12-09")


def test_parser_converts_provider_error(mock_client):
    mock_client.models.generate_content.side_effect = errors.APIError(
        503,
        {"error": {"message": "Provider unavailable", "status": "UNAVAILABLE"}},
    )

    parser = GeminiTaskParser("fake-api-key", "test-model")

    with pytest.raises(AIServiceError, match="AI service unavailable"):
        parser.parse("Review the PR", "2026-12-09")


@pytest.mark.parametrize(
    "network_error",
    [
        RuntimeError("Connection failed"),
        ConnectionError("Network unreachable"),
        TimeoutError("Request timed out"),
    ],
)
def test_parser_converts_unexpected_network_errors(mock_client, network_error):
    mock_client.models.generate_content.side_effect = network_error

    parser = GeminiTaskParser("fake-api-key", "test-model")

    with pytest.raises(AIServiceError, match="AI service unavailable") as exc_info:
        parser.parse("Review the PR", "2026-12-09")

    assert exc_info.value.__cause__ is network_error


def test_parser_limits_retries_and_sets_timeout(monkeypatch):
    client_cls = MagicMock()
    monkeypatch.setattr(
        "teamflow.services.ai_task_parser.genai.Client",
        client_cls,
    )

    GeminiTaskParser("fake-api-key", "test-model")

    http_options = client_cls.call_args.kwargs["http_options"]
    assert http_options.timeout == 15_000
    assert http_options.retry_options.attempts == 2