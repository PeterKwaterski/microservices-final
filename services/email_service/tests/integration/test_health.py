import pytest


pytestmark = pytest.mark.integration


def test_health_no_auth(client):
    response = client.get("/emails/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
