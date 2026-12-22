# EWC Federated Connector demo

This is a synthetic-data demo, not a production employee benefits service.
`data/private/` is present in the **public repository**, although the Pages
workflow publishes only `site/`. Never put real employee records, identity
mapping files, tokens, or secrets in this repository.

## Local server

Use Python 3.10 or later:

```powershell
python -m pip install .
```

In the Entra test tenant, register a single-tenant app for the API, expose a
delegated scope named `access_as_user`, and configure the app to issue **v2**
access tokens (`requestedAccessTokenVersion: 2` in its manifest). The server
accepts only signed tokens from that tenant and the configured audience with
this delegated scope. A client secret is not required by the server.

Create a JSON file **outside the repository** containing the Entra object IDs
of two test users mapped to synthetic employee IDs, for example:

```json
{
  "<test-user-a-object-id>": "EMP0001",
  "<test-user-b-object-id>": "EMP0002"
}
```

Replace the placeholders with actual object IDs, using lowercase GUIDs. Restrict
access to this file. Then set these environment variables in the server process:

```powershell
$env:EWC_TENANT_ID = "<tenant-id>"
$env:EWC_AUDIENCE = "<expected-access-token-audience>"
$env:EWC_EMPLOYEE_MAP = "C:\path\outside\repo\employee-map.json"
$env:EWC_RESOURCE_URL = "http://127.0.0.1:8000/mcp"
python -m ewc_mcp.server
```

The audience must be the API audience of the actual v2 access token, not a
guessed value; the Entra SSO registration can require a particular
Application ID URI. Never paste an access token into a repository, issue, or
chat. The server listens on localhost by default.

```powershell
python -m unittest discover -s tests -v
```

The tests use locally generated signing keys and synthetic identity claims,
not a real Entra tenant. The server reloads `employees.json` on each query.
Its `data_as_of` is the snapshot date from the dataset; the demo does not
automatically recalculate balances or update that date.

## Remote connector

GitHub Pages is a static website and cannot host this server. To use Microsoft
365 Copilot, deploy it on a policy-approved host reachable by Microsoft 365
over HTTPS. Set `EWC_RESOURCE_URL` to the external HTTPS MCP endpoint and
configure the host and port for the selected deployment. Do not expose a
localhost-only test using an unapproved tunnel or without authentication.

1. In [Entra admin center](https://entra.microsoft.com/), create the test app
   and scope as above.
2. In [Teams Developer Portal](https://dev.teams.microsoft.com/tools), select
   **Tools > Microsoft Entra SSO client ID registration**, register the
   endpoint and app, and record the registration ID and Application ID URI.
3. Follow Microsoft's [SSO configuration](https://learn.microsoft.com/en-us/plugins/plugin-authentication-entra-sso)
   to update the app registration, consent redirect URI, authorized client,
   and API audience.
4. In [Microsoft 365 admin center](https://admin.microsoft.com/), select
   **Copilot > Connectors > Gallery > Created by your org > Create a new connector
   > Connect to MCP server**. Supply the HTTPS endpoint and SSO registration ID.
5. In **Your connections**, use **Staged rollout** for the test users only.
   In Microsoft 365 Copilot, connect the source if prompted and test both users.

This setup and tenant licensing depend on the tenant's permissions and policy.
The Entra SSO flow and hosted connector have not been verified by the local
tests; validate both with real test accounts before presenting them as working.
See the [custom federated connector guide](https://learn.microsoft.com/en-us/microsoft-365/copilot/connectors/set-up-custom-federated-connectors).
