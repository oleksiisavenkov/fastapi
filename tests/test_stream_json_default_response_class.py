import json
from collections.abc import AsyncIterable, Iterable

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel


class Item(BaseModel):
    name: str


class CustomJSONResponse(JSONResponse):
    pass


def add_routes(router: FastAPI | APIRouter, **route_options) -> None:
    @router.get("/async", **route_options)
    async def stream_async() -> AsyncIterable[Item]:
        yield {"name": "foo", "hidden": "secret"}
        yield Item(name="bar")

    @router.get("/sync", **route_options)
    def stream_sync() -> Iterable[Item]:
        yield {"name": "foo", "hidden": "secret"}
        yield Item(name="bar")

    @router.get("/no-annotation", **route_options)
    async def stream_no_annotation():
        yield {"name": "foo"}
        yield Item(name="bar")


def get_app_default() -> FastAPI:
    app = FastAPI(default_response_class=CustomJSONResponse)
    add_routes(app)
    return app


def get_router_default() -> FastAPI:
    app = FastAPI()
    router = APIRouter(default_response_class=CustomJSONResponse)
    add_routes(router)
    app.include_router(router)
    return app


def get_include_default() -> FastAPI:
    app = FastAPI()
    router = APIRouter()
    add_routes(router)
    app.include_router(router, default_response_class=CustomJSONResponse)
    return app


def get_route_response_class() -> FastAPI:
    app = FastAPI()
    add_routes(app, response_class=CustomJSONResponse)
    return app


@pytest.fixture(
    name="client",
    params=[
        get_app_default,
        get_router_default,
        get_include_default,
        get_route_response_class,
    ],
)
def get_client(request: pytest.FixtureRequest) -> TestClient:
    return TestClient(request.param())


@pytest.mark.parametrize("path", ["/async", "/sync", "/no-annotation"])
def test_stream_json_lines(client: TestClient, path: str):
    response = client.get(path)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/jsonl"
    items = [json.loads(line) for line in response.text.splitlines()]
    assert items == [{"name": "foo"}, {"name": "bar"}]


@pytest.mark.parametrize(
    ("path", "item_schema"),
    [
        ("/async", {"$ref": "#/components/schemas/Item"}),
        ("/sync", {"$ref": "#/components/schemas/Item"}),
        ("/no-annotation", {}),
    ],
)
def test_openapi(client: TestClient, path: str, item_schema: dict[str, str]):
    openapi = client.get("/openapi.json").json()
    assert openapi["paths"][path]["get"]["responses"]["200"] == {
        "description": "Successful Response",
        "content": {"application/jsonl": {"itemSchema": item_schema}},
    }


def test_streaming_response_default_is_not_changed():
    app = FastAPI(default_response_class=StreamingResponse)

    @app.get("/")
    async def stream():
        yield "raw "
        yield "text"

    response = TestClient(app).get("/")
    assert response.status_code == 200, response.text
    assert response.text == "raw text"
