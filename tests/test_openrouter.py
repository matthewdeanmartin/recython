import io
import json
import urllib.error
import urllib.request
from typing import Any

import pytest

from recython import openrouter
from recython.openrouter import Budget, BudgetExceeded, OpenRouterBot, OpenRouterError, Price

PRICE = Price(prompt=1e-6, completion=1e-5)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Queue up answers; anything that is an exception gets raised."""
    answers: list[Any] = []

    def urlopen(request: urllib.request.Request, timeout: float) -> io.BytesIO:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps(answer).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(openrouter.time, "sleep", lambda _: None)
    return answers


def make_bot(limit: float) -> OpenRouterBot:
    return OpenRouterBot("test/model", Budget(limit), max_tokens=1000, api_key="secret", _price=PRICE)


def http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("url", code, "", None, io.BytesIO(b"nope"))  # type: ignore[arg-type]


GOOD = {"choices": [{"message": {"content": "hi"}}], "usage": {"cost": 0.002, "prompt_tokens": 5}}


def test_the_billed_cost_replaces_the_reservation(server: list[Any]) -> None:
    server.append(GOOD)
    bot = make_bot(1.0)
    assert bot.ask("s", "u").text == "hi"
    assert bot.budget.spent == pytest.approx(0.002)


def test_an_unaffordable_request_is_never_sent(server: list[Any]) -> None:
    bot = make_bot(0.005)  # 1000 output tokens could cost 0.01
    with pytest.raises(BudgetExceeded):
        bot.ask("s", "u")  # an empty queue would raise IndexError had it been sent
    assert bot.budget.spent == 0


def test_temporary_failures_are_retried(server: list[Any]) -> None:
    server += [http_error(429), {"error": {"code": 503, "message": "busy"}}, GOOD]
    assert make_bot(1.0).ask("s", "u").text == "hi"


def test_permanent_failures_are_not_retried(server: list[Any]) -> None:
    server += [http_error(401), GOOD]
    bot = make_bot(1.0)
    with pytest.raises(OpenRouterError, match="401"):
        bot.ask("s", "u")
    assert bot.budget.spent == pytest.approx(0)


def test_a_dropped_connection_is_assumed_to_be_billed(server: list[Any]) -> None:
    server.append(TimeoutError())
    bot = make_bot(1.0)
    with pytest.raises(OpenRouterError):
        bot.ask("s", "u")
    assert bot.budget.spent > 0.01


def test_the_key_stays_out_of_the_repr() -> None:
    assert "secret" not in repr(make_bot(1.0))
