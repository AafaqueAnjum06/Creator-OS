def test_request_id_header(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    request_id = response.headers["X-Request-ID"]
    assert len(request_id) == 8


def test_api_version_header(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["X-API-Version"] == "2.1.0"


def test_cors_headers(client):
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" in response.headers


def test_request_id_consistent_across_calls(client):
    response1 = client.get("/api/v1/health")
    response2 = client.get("/api/v1/health")

    assert "X-Request-ID" in response1.headers
    assert "X-Request-ID" in response2.headers
    assert response1.headers["X-Request-ID"] != response2.headers["X-Request-ID"]


def test_request_id_format(client):
    response = client.get("/api/v1/health")
    request_id = response.headers["X-Request-ID"]
    assert isinstance(request_id, str)
    assert len(request_id) == 8
    assert request_id.isalnum()
