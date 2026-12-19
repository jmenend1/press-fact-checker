"""Los dos usuarios del índice. El servidor MCP solo recibe el de lectura (ADR-003)."""

from fact_checker.adapters.evidence_index import ALIAS, OpenSearchClient

READER = "corpus_reader"
WRITER = "corpus_writer"

_READ = ["read"]
_WRITE = [
    "crud",
    "create_index",
    "manage_aliases",
    "indices:admin/aliases/get",
    "indices:admin/delete",
    "indices:admin/refresh*",
]


def create_users(admin: OpenSearchClient, *, reader_password: str, writer_password: str) -> None:
    """Se puede repetir: deja los permisos y las contraseñas como dice la configuración."""
    users = {
        READER: (reader_password, [], _READ),
        # La carga por lotes se autoriza en todo el clúster, pero cada índice se comprueba aparte
        WRITER: (writer_password, ["indices:data/write/bulk"], _WRITE),
    }
    for name, (password, cluster, actions) in users.items():
        permissions = {"index_patterns": [f"{ALIAS}*"], "allowed_actions": actions}
        role = {"cluster_permissions": cluster, "index_permissions": [permissions]}
        for path, body in {
            f"roles/{name}": role,
            f"internalusers/{name}": {"password": password},
            f"rolesmapping/{name}": {"users": [name]},
        }.items():
            admin.send("PUT", f"/_plugins/_security/api/{path}", body)
