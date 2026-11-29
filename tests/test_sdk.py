# -*- coding: utf-8 -*-
"""SDK v0：一行接入、四步闭环、鉴权错误。"""
import os
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "demo"))
sys.path.insert(0, ROOT)
os.environ.setdefault("FM_DEMO_API_KEY", "demo-key")

import gateway_sim as gs  # noqa: E402
from trustswarm import AuthError, connect  # noqa: E402


class SDKTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gs.SimState.reset()
        cls.srv = gs.serve(port=0)
        cls.port = cls.srv.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        gs.SimState.reset()

    def test_one_line_connect_roundtrip(self):
        mem = connect("researcher-01", base_url=self.base, api_key="demo-key")
        cred = mem.report({"subject": "角色A", "claim": "年龄29岁"})
        self.assertIn("memory_id", cred)
        hits = mem.query("角色A")
        self.assertTrue(hits["payload"]["hits"])
        self.assertTrue(mem.is_valid(cred, cred.get("memory")))
        proof = mem.merkle_proof(cred["memory_id"])
        self.assertEqual(proof["merkle_root"], cred["merkle_root"])
        self.assertTrue(proof["merkle_path"] is not None)

    def test_bad_api_key_raises_auth_error(self):
        mem = connect("bad", base_url=self.base, api_key="wrong")
        with self.assertRaises(AuthError):
            mem.report({"subject": "x"})


if __name__ == "__main__":
    unittest.main()