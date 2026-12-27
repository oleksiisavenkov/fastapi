from fastapi import Body, FastAPI, Form, Header, Path, Query
from fastapi.testclient import TestClient

app = FastAPI()

shared_path = Path(gt=0)
shared_query = Query()
shared_header = Header()
shared_form = Form()
shared_body = Body()


@app.get("/path/{width}/{height}")
def read_path(width: int = shared_path, height: int = shared_path):
    return {"width": width, "height": height}


@app.get("/query")
def read_query(name: str = shared_query, tags: list[int] = shared_query):
    return {"name": name, "tags": tags}


@app.get("/other-query")
def read_other_query(other: str = shared_query):
    return {"other": other}


@app.get("/header")
def read_header(x_first: str = shared_header, x_second: str = shared_header):
    return {"x_first": x_first, "x_second": x_second}


@app.post("/form")
def read_form(name: str = shared_form, size: int = shared_form):
    return {"name": name, "size": size}


@app.post("/body")
def read_body(name: str = shared_body, size: int = shared_body):
    return {"name": name, "size": size}


client = TestClient(app)


def test_path():
    response = client.get("/path/1/2")
    assert response.status_code == 200, response.text
    assert response.json() == {"width": 1, "height": 2}


def test_path_validation():
    response = client.get("/path/1/0")
    assert response.status_code == 422, response.text
    assert [error["loc"] for error in response.json()["detail"]] == [["path", "height"]]


def test_query_with_different_types():
    response = client.get("/query?name=foo&tags=1&tags=2")
    assert response.status_code == 200, response.text
    assert response.json() == {"name": "foo", "tags": [1, 2]}


def test_query_in_another_path_operation():
    response = client.get("/other-query?other=foo")
    assert response.status_code == 200, response.text
    assert response.json() == {"other": "foo"}


def test_header():
    response = client.get("/header", headers={"x-first": "1", "x-second": "2"})
    assert response.status_code == 200, response.text
    assert response.json() == {"x_first": "1", "x_second": "2"}


def test_form():
    response = client.post("/form", data={"name": "foo", "size": "2"})
    assert response.status_code == 200, response.text
    assert response.json() == {"name": "foo", "size": 2}


def test_body():
    response = client.post("/body", json={"name": "foo", "size": 2})
    assert response.status_code == 200, response.text
    assert response.json() == {"name": "foo", "size": 2}


def test_openapi_parameter_names():
    paths = client.get("/openapi.json").json()["paths"]
    names = {
        path: [parameter["name"] for parameter in operations["get"]["parameters"]]
        for path, operations in paths.items()
        if "get" in operations
    }
    assert names == {
        "/path/{width}/{height}": ["width", "height"],
        "/query": ["name", "tags"],
        "/other-query": ["other"],
        "/header": ["x-first", "x-second"],
    }
