from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

# Sin herramientas todavía: el hito 5 añade un catálogo cerrado y de solo lectura (ADR-003)
server = MCPServer("fact-checker")


@server.custom_route("/health", methods=["GET"])  # type: ignore[untyped-decorator]
async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


def create_app() -> Starlette:
    # Solo se admite el nombre con el que lo llama la API dentro de la red interna
    security = TransportSecuritySettings(allowed_hosts=["mcp-server:8001"])
    return server.streamable_http_app(transport_security=security)
