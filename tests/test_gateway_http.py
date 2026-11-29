# -*- coding: utf-8 -*-
"""HTTP 契约网关：无 Token 拒绝、api_key、全链路、Merkle 篡改。"""
import copy
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "demo"))
os.environ.setdefault("FM_DEMO_API_KEY", "demo-key")

import gateway_sim as gs  # noqa: E402


class GatewayHTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gs.SimState.reset()
        cls.srv = gs.serve(port=0)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        gs.SimState.reset()

    def _req(self, method, path, payload=None, token=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode())

    def _issue(self, scope):
        return self._req("POST", "/issue/", {"api_key": "demo-key", "node_id": "n1", "scope": scope})["access_token"]

    def test_query_without_token_returns_401(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req("GET", "/a2a/query?subject=x")
        self.assertEqual(cm.exception.code, 401)

    def test_issue_rejects_bad_api_key(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req("POST", "/issue/", {"api_key": "wrong", "node_id": "n1", "scope": "report"})
        self.assertEqual(cm.exception.code, 401)

    def test_full_flow_with_merkle(self):
        rt = self._issue("report")
        cred = self._req("POST", "/a2a/report", {"memory": {"subject": "角色A", "claim": "29岁"}}, rt)
        self.assertIn("merkle_path", cred)
        qt = self._issue("query")
        hits = self._req("GET", "/a2a/query?subject=%E8%A7%92%E8%89%B2A", None, qt)
        self.assertTrue(hits["payload"]["hits"])
        verified = self._req("POST", "/a2a/verify", {"credential": cred, "memory": cred["memory"]})
        self.assertTrue(verified["valid"])
        vt = self._issue("verify")
        proof = self._req("GET", f"/merkle/proof?memory_id={cred['memory_id']}", None, vt)
        self.assertIn("merkle_path", proof)
        self.assertEqual(proof["merkle_root"], cred["merkle_root"])

    def test_merkle_path_tamper_rejected(self):
        rt = self._issue("report")
        self._req("POST", "/a2a/report", {"memory": {"subject": "角色B", "claim": "x"}}, rt)
        cred = self._req("POST", "/a2a/report", {"memory": {"subject": "角色C", "claim": "y"}}, rt)
        self.assertTrue(cred["merkle_path"])
        bad = copy.deepcopy(cred)
        bad["merkle_path"][0]["hash"] = "0" * 64
        result = self._req("POST", "/a2a/verify", {"credential": bad, "memory": bad["memory"]})
        self.assertFalse(result["valid"])

    def test_invalid_token_on_verify_is_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req("POST", "/a2a/verify", {"credential": {}}, token="not-a-token")
        self.assertEqual(cm.exception.code, 401)


if __name__ == "__main__":
    unittest.main()