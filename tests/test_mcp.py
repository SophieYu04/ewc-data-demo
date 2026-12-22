import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from starlette.testclient import TestClient

from ewc_mcp.auth import EntraTokenVerifier
from ewc_mcp.server import ROOT, create_server

TENANT = "11111111-1111-4111-8111-111111111111"
USER_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
USER_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
UNKNOWN = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
AUDIENCE = "example-demo-api"


class MCPIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.mapping = Path(self.tmp.name) / "mapping.json"
        self.mapping.write_text(json.dumps({USER_A: "EMP0001", USER_B: "EMP0002"}), encoding="utf-8")
        self.employees = Path(self.tmp.name) / "employees.json"
        shutil.copyfile(ROOT / "data" / "private" / "employees.json", self.employees)
        verifier = EntraTokenVerifier(TENANT, AUDIENCE, "access_as_user")
        verifier.keys.get_signing_key_from_jwt = lambda token: SimpleNamespace(key=self.key.public_key())
        self.server = create_server(
            TENANT, AUDIENCE, self.mapping, "http://127.0.0.1:8000/mcp",
            verifier=verifier, employee_file=self.employees,
        )
        self.client = TestClient(self.server.streamable_http_app(), base_url="http://127.0.0.1:8000")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def token(self, user=USER_A, key=None, **overrides):
        now = int(time.time())
        claims = {
            "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
            "aud": AUDIENCE,
            "tid": TENANT,
            "oid": user,
            "ver": "2.0",
            "scp": "access_as_user",
            "iat": now,
            "nbf": now - 1,
            "exp": now + 300,
        }
        claims.update(overrides)
        return jwt.encode(claims, key or self.key, algorithm="RS256")

    def call(self, tool, token=None, arguments=None):
        headers = {"Accept": "application/json, text/event-stream"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return self.client.post(
            "/mcp",
            headers=headers,
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                  "params": {"name": tool, "arguments": arguments or {}}},
        )

    def content(self, response):
        result = response.json()["result"]
        self.assertFalse(result.get("isError"), result)
        return json.loads(result["content"][0]["text"])

    def test_isolation_and_forged_employee_argument(self):
        a = self.content(self.call("get_my_points", self.token(USER_A)))
        b = self.content(self.call("get_my_points", self.token(USER_B)))
        forged = self.call("get_my_points", self.token(USER_A), {"employee_id": "EMP0002"})
        self.assertNotEqual(a["points_balance"], b["points_balance"])
        if not forged.json()["result"].get("isError"):
            self.assertEqual(self.content(forged), a)
        self.assertEqual(a["data_as_of"], "2026-12-21")
        a_tx = self.content(self.call("get_my_transactions", self.token(USER_A)))
        b_tx = self.content(self.call("get_my_transactions", self.token(USER_B)))
        self.assertNotEqual(a_tx["transactions"], b_tx["transactions"])

    def test_missing_invalid_or_unmapped_identity(self):
        self.assertEqual(self.call("get_my_points").status_code, 401)
        for token in (
            self.token(key=self.other_key),
            self.token(aud="wrong-audience"),
            self.token(scp="other_scope"),
            self.token(exp=int(time.time()) - 10),
            self.token(tid="22222222-2222-4222-8222-222222222222"),
        ):
            with self.subTest(token=token[-12:]):
                self.assertEqual(self.call("get_my_points", token).status_code, 401)
        result = self.call("get_my_points", self.token(UNKNOWN)).json()["result"]
        self.assertTrue(result["isError"])
        self.assertNotIn("points_balance", str(result))

    def test_data_is_read_again_after_update(self):
        first = self.content(self.call("get_my_points", self.token()))
        snapshot = json.loads(self.employees.read_text(encoding="utf-8"))
        snapshot["employees"][0]["points_balance"] += 100
        snapshot["meta"]["as_of"] = "2026-12-22"
        self.employees.write_text(json.dumps(snapshot), encoding="utf-8")
        second = self.content(self.call("get_my_points", self.token()))
        self.assertEqual(second["points_balance"], first["points_balance"] + 100)
        self.assertEqual(second["data_as_of"], "2026-12-22")


if __name__ == "__main__":
    unittest.main()
