import pytest
from fastapi.testclient import TestClient

from app.db import memory_saver
from app.graph import build_graph
from app.llm import set_llm_override
from app.main import create_app
from tests.fakes import FLIGHT, HOTEL_HITS, FakeLLM


@pytest.fixture
def fake_llm():
    llm = FakeLLM()
    set_llm_override(llm)
    yield llm
    set_llm_override(None)


@pytest.fixture
def tools_ok(monkeypatch):
    monkeypatch.setattr("app.tools.aviationstack.fetch_flights", lambda *a, **k: [dict(FLIGHT)])
    monkeypatch.setattr("app.tools.tavily_hotels.search_hotel_web", lambda *a, **k: [dict(h) for h in HOTEL_HITS])


@pytest.fixture
def graph(fake_llm, tools_ok):
    return build_graph(memory_saver())


@pytest.fixture
def client(graph):
    with TestClient(create_app(graph=graph)) as c:
        yield c
