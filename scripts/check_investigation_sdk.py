"""Offline Responses round-trip against the installed optional SDK's HTTP transport."""

import json
import tempfile
from pathlib import Path

import httpx
import openai

from engine.bootstrap import COACH, SCOPE, create_engine
from engine.investigation.history import Request
from engine.investigation.orchestrator import run
from engine.investigation.providers import OpenAIProvider, Script
from engine.investigation.repository import Repository


def transport(request):
    body = json.loads(request.content)
    assert request.url.path == "/v1/responses" and body["store"] is False
    assert body["include"] == ["reasoning.encrypted_content"]
    previous_calls = [x for x in body["input"] if x["type"] == "function_call"]
    if previous_calls:
        assert any(x["type"] == "reasoning" for x in body["input"])
    reply = Script().respond(body["input"], body["tools"], body["max_output_tokens"], 20)
    items = [
        dict(
            type="function_call",
            name=name,
            arguments=args,
            call_id=cid,
            id=f"fc_{cid}",
            status="completed",
        )
        for cid, name, args in reply.calls
    ]
    if reply.calls:
        items.insert(
            0,
            dict(
                type="reasoning",
                id="rs_" + reply.calls[0][0],
                summary=[],
                encrypted_content="mock-encrypted-continuation",
            ),
        )
    if reply.final:
        items.append(
            dict(
                type="message",
                id="msg_1",
                status="completed",
                role="assistant",
                content=[dict(type="output_text", text=reply.final, annotations=[])],
            )
        )
    return httpx.Response(
        200,
        json=dict(
            id="resp_fake",
            object="response",
            created_at=0,
            status="completed",
            model="offline",
            output=items,
            usage=dict(
                input_tokens=123,
                output_tokens=87,
                total_tokens=210,
                input_tokens_details=dict(cached_tokens=10),
                output_tokens_details=dict(reasoning_tokens=0),
            ),
        ),
    )


def main():
    with (
        tempfile.TemporaryDirectory() as directory,
        httpx.Client(transport=httpx.MockTransport(transport)) as http,
    ):
        sdk = openai.OpenAI(
            api_key="unused-mock",
            base_url="https://offline.invalid/v1",
            max_retries=0,
            http_client=http,
        )
        repo = Repository(create_engine(Path(directory) / "sdk.db"), SCOPE, COACH, "A")
        result = run(
            repo,
            Request(profile="A", mode="live", question="Compare matched tests"),
            OpenAIProvider("offline", sdk),
        )
        assert result["state"] == "COMPLETED", result["reason"]
        assert result["usage"]["cached_tokens"] == 50
        print(
            openai.__version__, result["state"], result["turns"], result["calls"], result["usage"]
        )


if __name__ == "__main__":
    main()
