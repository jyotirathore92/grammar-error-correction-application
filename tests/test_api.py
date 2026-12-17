"""Tests for the Flask API, using the stub engine. Run with: python -m pytest"""
import json

import pytest

from backend.app import MAX_CHARACTERS, create_app
from backend.nlp.stub_engine import StubEngine


@pytest.fixture
def client():
    """A new test client for each test, like @BeforeEach. No running server is needed."""
    return create_app(StubEngine()).test_client()


def correct(client, text):
    """Send the text to POST /correct and return the list of results."""
    response = client.post("/correct", json={"text": text})
    assert response.status_code == 200
    return response.get_json()["results"]


def assert_json_error(response, status):
    """Check the status and that the body is exactly {"error": "a message"}."""
    assert response.status_code == status
    assert response.is_json
    assert list(response.get_json()) == ["error"]
    assert response.get_json()["error"]


@pytest.mark.parametrize(
    "body, content_type, status",
    [
        pytest.param('{"text": "Hi."}', "text/plain", 415, id="not JSON type"),
        pytest.param("{bad", "application/json", 400, id="malformed JSON"),
        pytest.param("", "application/json", 400, id="empty body"),
        pytest.param('["Hi."]', "application/json", 400, id="list"),
        pytest.param("{}", "application/json", 400, id="text missing"),
        pytest.param('{"text": 5}', "application/json", 400, id="text not a string"),
        pytest.param('{"text": ""}', "application/json", 400, id="text empty"),
        pytest.param('{"text": " \\n "}', "application/json", 400, id="only spaces"),
        pytest.param('{"text": "\\ud83d"}', "application/json", 400, id="half an emoji"),
        pytest.param(
            json.dumps({"text": "a" * (MAX_CHARACTERS + 1)}),
            "application/json", 413, id="text too long",
        ),
        pytest.param("a" * 100_000, "application/json", 413, id="body too large"),
    ],
)
def test_rejects_bad_input(client, body, content_type, status):
    response = client.post("/correct", data=body, content_type=content_type)
    assert_json_error(response, status)


def test_accepts_text_at_the_limit(client):
    assert len(correct(client, "a" * MAX_CHARACTERS)) == 1


def test_brief_example(client):
    results = correct(client, "She go to college every day. They was playing cricket.")
    fields = ("original", "error_category", "corrected")
    assert [tuple(result[field] for field in fields) for result in results] == [
        ("She go to college every day.", "Subject-verb agreement",
         "She goes to college every day."),
        ("They was playing cricket.", "Subject-verb agreement",
         "They were playing cricket."),
    ]


def test_correct_sentence_is_unchanged(client):
    sentence = "The students completed their assignments."
    assert correct(client, sentence) == [{
        "original": sentence, "corrected": sentence,
        "error_category": "No error", "has_error": False, "errors": [],
    }]


def test_paragraphs_without_full_stops_give_two_results(client):
    assert len(correct(client, "She go home\n\nThey was late")) == 2


@pytest.mark.parametrize(
    "sentence, error_count",
    [
        pytest.param("She go to college every day.", 1, id="one error"),
        pytest.param("He have bought an university book.", 2, id="two errors"),
        pytest.param("I bought new laptop.", 1, id="insertion"),
        pytest.param("She discussed about the research proposal.", 1, id="deletion"),
    ],
)
def test_error_positions_match_the_text(client, sentence, error_count):
    """The page highlights by position, so a wrong position marks the wrong word."""
    [result] = correct(client, sentence)
    assert len(result["errors"]) == error_count
    for error in result["errors"]:
        assert sentence[error["start"]:error["end"]] == error["original"]


def test_engine_failure_reveals_nothing():
    class BrokenEngine:
        def correct(self, sentence):
            raise RuntimeError("secret detail")

    response = create_app(BrokenEngine()).test_client().post(
        "/correct", json={"text": "Hi."})
    assert_json_error(response, 500)
    assert "secret" not in response.get_data(as_text=True)
    assert "Traceback" not in response.get_data(as_text=True)


def test_unknown_url_returns_json(client):
    assert_json_error(client.get("/unknown"), 404)


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}
