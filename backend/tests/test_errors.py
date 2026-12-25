from app import create_app


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    error = response.get_json()["error"]
    assert error["code"] == "not_found"
    assert error["message"]


def test_unhandled_exception_returns_generic_json_500(settings):
    app = create_app(settings, overrides={"PROPAGATE_EXCEPTIONS": False})

    @app.get("/boom")
    def boom():
        raise RuntimeError("secret internal detail")

    response = app.test_client().get("/boom")

    assert response.status_code == 500
    error = response.get_json()["error"]
    assert error["code"] == "internal_server_error"
    assert "secret internal detail" not in response.get_data(as_text=True)
