import httpx
import httpx2
import pytest
from uuid import UUID

from clients import email_clinet
from exceptions import UpstreamEmailError
from schemas.emails import DraftSendOverrides, GenerateDraftRequest
from tests.conftest import SAMPLE_DRAFT_ID, SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, SAMPLE_THREAD_ID


pytestmark = pytest.mark.unit

BASE_URL = "http://email-service.test"


@pytest.fixture
def patch_client_config(monkeypatch):
    import config

    monkeypatch.setattr(config, "EMAIL_SERVICE_URL", BASE_URL)
    monkeypatch.setattr(config, "TIMEOUT", "5.0")


def _headers():
    return {"X-User-Id": "u1", "Authorization": "Bearer t"}


@pytest.mark.asyncio
async def test_get_emails_success(patch_client_config, sample_email_list, httpx2_mock):
    route = httpx2_mock.get(f"{BASE_URL}/emails").mock(
        return_value=httpx.Response(200, json=sample_email_list)
    )
    result = await email_clinet.get_emails(_headers(), page=1, page_size=20)
    assert result.total == 1
    assert route.called
    request = route.calls[0].request
    assert request.url.params["page"] == "1"
    assert request.url.params["page_size"] == "20"
    assert "folder" not in request.url.params


@pytest.mark.asyncio
async def test_get_emails_forwards_folder_and_query(patch_client_config, sample_email_list, httpx2_mock):
    route = httpx2_mock.get(f"{BASE_URL}/emails").mock(
        return_value=httpx.Response(200, json=sample_email_list)
    )
    await email_clinet.get_emails(_headers(), page=2, page_size=10, folder="inbox", query="hello")
    params = route.calls[0].request.url.params
    assert params["folder"] == "inbox"
    assert params["query"] == "hello"


@pytest.mark.asyncio
async def test_get_emails_http_status_error(patch_client_config, httpx2_mock):
    httpx2_mock.get(f"{BASE_URL}/emails").mock(return_value=httpx.Response(404, text="not found"))
    with pytest.raises(UpstreamEmailError) as exc:
        await email_clinet.get_emails(_headers(), 1, 20)
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_get_emails_timeout(patch_client_config, httpx2_mock):
    httpx2_mock.get(f"{BASE_URL}/emails").mock(side_effect=httpx2.TimeoutException("timed out"))
    with pytest.raises(UpstreamEmailError) as exc:
        await email_clinet.get_emails(_headers(), 1, 20)
    assert exc.value.status_code == 504


@pytest.mark.asyncio
async def test_get_emails_connection_error(patch_client_config, httpx2_mock):
    httpx2_mock.get(f"{BASE_URL}/emails").mock(side_effect=httpx2.ConnectError("refused"))
    with pytest.raises(UpstreamEmailError) as exc:
        await email_clinet.get_emails(_headers(), 1, 20)
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_get_emails_invalid_json_shape(patch_client_config, httpx2_mock):
    httpx2_mock.get(f"{BASE_URL}/emails").mock(return_value=httpx.Response(200, json={"items": "not-a-list"}))
    with pytest.raises(UpstreamEmailError) as exc:
        await email_clinet.get_emails(_headers(), 1, 20)
    assert exc.value.status_code == 502


@pytest.mark.asyncio
async def test_get_email_success(patch_client_config, sample_email_detail, httpx2_mock):
    httpx2_mock.get(f"{BASE_URL}/email").mock(return_value=httpx.Response(200, json=sample_email_detail))
    result = await email_clinet.get_email(_headers(), SAMPLE_EMAIL_ID)
    assert result.summary.email_id == UUID(SAMPLE_EMAIL_ID)


@pytest.mark.asyncio
async def test_get_email_thread_returns_thread_model(patch_client_config, sample_thread, httpx2_mock):
    httpx2_mock.get(f"{BASE_URL}/thread").mock(return_value=httpx.Response(200, json=sample_thread))
    result = await email_clinet.get_email_thread(_headers(), SAMPLE_EMAIL_ID)
    assert result.thread_id == UUID(SAMPLE_THREAD_ID)
    assert len(result.messages) == 1


@pytest.mark.asyncio
async def test_create_draft_success(patch_client_config, httpx2_mock):
    body = GenerateDraftRequest(thread_id=UUID(SAMPLE_THREAD_ID))
    draft_response = {"draft_id": SAMPLE_DRAFT_ID, "status": "created"}
    route = httpx2_mock.post(f"{BASE_URL}/draft/create").mock(
        return_value=httpx.Response(200, json=draft_response)
    )
    result = await email_clinet.create_draft(_headers(), body)
    assert result.draft_id == UUID(SAMPLE_DRAFT_ID)
    assert route.called
    assert route.calls[0].request.content is not None


@pytest.mark.asyncio
async def test_send_draft_success(patch_client_config, sample_send_draft_response, httpx2_mock):
    route = httpx2_mock.post(f"{BASE_URL}/draft/send").mock(
        return_value=httpx.Response(200, json=sample_send_draft_response)
    )
    overrides = DraftSendOverrides(subject="Re: Hi")
    result = await email_clinet.send_draft(_headers(), "draft-1", overrides)
    assert result.message_id == UUID(SAMPLE_MESSAGE_ID)
    assert result.status == "queued"
    assert route.calls[0].request.url.params["draft_id"] == "draft-1"


@pytest.mark.asyncio
async def test_send_draft_without_overrides_omits_json_body(
    patch_client_config, sample_send_draft_response, httpx2_mock
):
    route = httpx2_mock.post(f"{BASE_URL}/draft/send").mock(
        return_value=httpx.Response(200, json=sample_send_draft_response)
    )
    await email_clinet.send_draft(_headers(), "draft-1", None)
    assert route.calls[0].request.content in (b"", None)