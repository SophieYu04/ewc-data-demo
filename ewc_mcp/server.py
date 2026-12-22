import os
from pathlib import Path
from uuid import UUID

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.settings import AuthSettings
from mcp.server.fastmcp import FastMCP
from pydantic import AnyHttpUrl

from ewc_mcp.auth import EntraTokenVerifier
from ewc_mcp.data import EmployeeData

ROOT = Path(__file__).resolve().parents[1]


def create_server(
    tenant_id: str, audience: str, mapping_file: Path, resource_url: str,
    host: str = "127.0.0.1", port: int = 8000, verifier=None, employee_file: Path | None = None,
) -> FastMCP:
    tenant_id = str(UUID(tenant_id))
    if not audience.strip():
        raise ValueError("An Entra token audience is required.")
    if not mapping_file.is_file():
        raise ValueError("An existing identity mapping file is required.")
    scope = "access_as_user"
    verifier = verifier or EntraTokenVerifier(tenant_id, audience, scope)
    data = EmployeeData(employee_file or ROOT / "data" / "private" / "employees.json", mapping_file)
    server = FastMCP(
        "EWC DATA DEMO",
        host=host,
        port=port,
        json_response=True,
        stateless_http=True,
        token_verifier=verifier,
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(f"https://login.microsoftonline.com/{tenant_id}/v2.0"),
            resource_server_url=AnyHttpUrl(resource_url),
            required_scopes=[scope],
            validate_token_resource=False,
        ),
    )

    def subject() -> str:
        token = get_access_token()
        if token is None or not token.subject:
            raise PermissionError("A signed-in, authorized user is required.")
        return token.subject

    @server.tool()
    def get_my_points() -> dict:
        """Return the signed-in user's synthetic benefit points and snapshot date."""
        return data.points(subject())

    @server.tool()
    def get_my_transactions() -> dict:
        """Return the signed-in user's recent synthetic benefit transactions."""
        return data.transactions(subject())

    return server


def main() -> None:
    required = ("EWC_TENANT_ID", "EWC_AUDIENCE", "EWC_EMPLOYEE_MAP", "EWC_RESOURCE_URL")
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise SystemExit("Missing required configuration: " + ", ".join(missing))
    server = create_server(
        tenant_id=os.environ["EWC_TENANT_ID"],
        audience=os.environ["EWC_AUDIENCE"],
        mapping_file=Path(os.environ["EWC_EMPLOYEE_MAP"]),
        resource_url=os.environ["EWC_RESOURCE_URL"],
        host=os.environ.get("EWC_HOST", "127.0.0.1"),
        port=int(os.environ.get("EWC_PORT", "8000")),
    )
    server.run(transport="streamable-http")


if __name__ == "__main__":
    main()
