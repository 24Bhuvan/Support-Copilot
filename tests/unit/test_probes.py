import httpx
import pytest

from app.core.models import LLM
from scripts.probes import metadata

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "status,error", [(503, httpx.HTTPStatusError), (200, ValueError)]
)
def test_missing_dependency(status: int, error: type[Exception]) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status, json={"models": [{"name": LLM, "digest": "changed"}]}
        )

    with (
        httpx.Client(
            base_url="http://ollama", transport=httpx.MockTransport(respond)
        ) as client,
        pytest.raises(error),
    ):
        metadata(client, LLM)
