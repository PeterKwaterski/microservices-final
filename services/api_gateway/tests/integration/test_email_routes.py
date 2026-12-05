import httpx
import httpx2
import pytest

import config
from tests.conftest import SAMPLE_DRAFT_ID, SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, SAMPLE_THREAD_ID


pytestmark = pytest.mark.integration

BASE_URL = "http://email-service.test"


@pytest.fixture
def upstream_url(monkeypatch):
    monkeypatch.setattr(config, "EMAIL_SERVICE_URL", BASE_URL)
    monkeypatch.setattr(config, "TIMEOUT", "5.0")
    return BASE_URL


def test_openapi_available(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "paths" in response.json()


def test_health_no_auth_required(client_no_auth):
    response = client_no_auth.get("/emails/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_protected_route_requires_auth(client_no_auth):
    response = client_no_auth.get("/emails/")
    assert response.status_code == 401


def test_list_emails_forwards_auth_and_query(client, upstream_url, sample_email_list, httpx2_mock):
    route = httpx2_mock.get(f"{upstream_url}/emails").mock(
        return_value=httpx.Response(200, json=sample_email_list)
    )
    response = client.get("/emails/", params={"page": 2, "page_size": 10, "folder": "inbox", "query": "hi"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert route.called
    upstream_headers = route.calls[0].request.headers
    assert upstream_headers["x-user-id"] == "auth0|user-1"
    assert upstream_headers["authorization"] == "Bearer test-access-token"
    params = route.calls[0].request.url.params
    assert params["page"] == "2"
    assert params["folder"] == "inbox"


def test_get_email_by_id(client, upstream_url, sample_email_detail, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/email").mock(return_value=httpx.Response(200, json=sample_email_detail))
    response = client.get(f"/emails/{SAMPLE_EMAIL_ID}")
    assert response.status_code == 200
    assert response.json()["summary"]["email_id"] == SAMPLE_EMAIL_ID


def test_get_email_thread(client, upstream_url, sample_thread, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/thread").mock(return_value=httpx.Response(200, json=sample_thread))
    response = client.get(f"/emails/{SAMPLE_EMAIL_ID}/thread")
    assert response.status_code == 200
    body = response.json()
    assert body["thread_id"] == SAMPLE_THREAD_ID
    assert len(body["messages"]) == 1


def test_get_draft_by_thread(client, upstream_url, sample_draft_detail, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/draft/by-thread").mock(
        return_value=httpx.Response(200, json=sample_draft_detail)
    )
    response = client.get("/emails/drafts/by-thread", params={"thread_id": SAMPLE_THREAD_ID})
    assert response.status_code == 200
    assert response.json()["draft_id"] == SAMPLE_DRAFT_ID


def test_create_draft_returns_draft_response(client, upstream_url, httpx2_mock):
    httpx2_mock.post(f"{upstream_url}/draft/create").mock(
        return_value=httpx.Response(200, json={"draft_id": SAMPLE_DRAFT_ID, "status": "created"})
    )
    response = client.post("/emails/drafts", json={"thread_id": SAMPLE_THREAD_ID})
    assert response.status_code == 200
    assert response.json()["draft_id"] == SAMPLE_DRAFT_ID


def test_send_draft_returns_send_response(client, upstream_url, sample_send_draft_response, httpx2_mock):
    httpx2_mock.post(f"{upstream_url}/draft/send").mock(
        return_value=httpx.Response(202, json=sample_send_draft_response)
    )
    response = client.post("/emails/drafts/draft-1/send")
    assert response.status_code == 202
    body = response.json()
    assert body["draft_id"] == SAMPLE_DRAFT_ID
    assert body["status"] == "queued"


def test_list_emails_upstream_404_maps_to_client_error(client, upstream_url, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/emails").mock(return_value=httpx.Response(404, text="not found"))
    response = client.get("/emails/")
    assert response.status_code == 404


def test_list_emails_upstream_502_maps(client, upstream_url, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/emails").mock(return_value=httpx.Response(200, json={"items": "bad"}))
    response = client.get("/emails/")
    assert response.status_code == 502


def test_list_emails_upstream_unavailable(client, upstream_url, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/emails").mock(side_effect=httpx2.ConnectError("down"))
    response = client.get("/emails/")
    assert response.status_code == 503


def test_list_emails_upstream_timeout(client, upstream_url, httpx2_mock):
    httpx2_mock.get(f"{upstream_url}/emails").mock(side_effect=httpx2.TimeoutException("slow"))
    response = client.get("/emails/")
    assert response.status_code == 504