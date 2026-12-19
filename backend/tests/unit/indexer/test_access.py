import json

import httpx

from fact_checker.adapters.evidence_index import OpenSearchClient
from fact_checker.indexer.access import create_users


def test_the_reader_can_only_read_and_nobody_leaves_the_index():
    sent = {}

    def handler(request):
        sent[request.url.path.removeprefix("/_plugins/_security/api/")] = json.loads(
            request.content
        )
        return httpx.Response(201, json={})

    admin = OpenSearchClient("admin", "secret", transport=httpx.MockTransport(handler))
    create_users(admin, reader_password="one", writer_password="two")

    reader = sent["roles/corpus_reader"]
    assert reader["cluster_permissions"] == []
    assert reader["index_permissions"] == [
        {"index_patterns": ["evidence*"], "allowed_actions": ["read"]}
    ]
    (writer,) = sent["roles/corpus_writer"]["index_permissions"]
    assert writer["index_patterns"] == ["evidence*"]
    for name in ("corpus_reader", "corpus_writer"):
        assert sent[f"rolesmapping/{name}"] == {"users": [name]}
    assert sent["internalusers/corpus_reader"] == {"password": "one"}
