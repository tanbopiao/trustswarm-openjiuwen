# -*- coding: utf-8 -*-
"""内存网关：作用域、过期、篡改、Merkle、残缺行。"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "demo"))

import memory_gateway as mg  # noqa: E402
from merkle import MerkleTree, hash_leaf  # noqa: E402


class MemoryGatewayTest(unittest.TestCase):
    def setUp(self):
        self.gw = mg.MemoryGateway(offline=False)

    def test_scope_denied(self):
        r = self.gw.issue_token("researcher", ("report",))
        resp = self.gw.report("R", {"topic": "x"}, r["data"]["token"], "verified")
        q = self.gw.query(resp["data"]["memory_id"], r["data"]["token"])
        self.assertEqual(q["status"], "DENY")
        self.assertEqual(q["error"]["code"], "SCOPE_DENIED")

    def test_tamper_detected(self):
        r = self.gw.issue_token("researcher", ("report",))
        resp = self.gw.report("R", {"topic": "x", "v": 1}, r["data"]["token"], "verified")
        self.gw.tamper(resp["data"]["memory_id"], {"topic": "x", "v": 2})
        self.assertEqual(self.gw.verify_chain()["status"], "FAIL")

    def test_token_expired(self):
        old = mg.TOKEN_TTL_SEC
        mg.TOKEN_TTL_SEC = 0
        try:
            gw = mg.MemoryGateway(offline=False)
            r = gw.issue_token("n", ("report",))
            resp = gw.report("A", {"x": 1}, r["data"]["token"])
            self.assertEqual(resp["status"], "DENY")
            self.assertEqual(resp["error"]["code"], "TOKEN_EXPIRED")
        finally:
            mg.TOKEN_TTL_SEC = old

    def test_merkle_proof_and_verify(self):
        r = self.gw.issue_token("researcher", ("report",))
        self.gw.report("R", {"topic": "m1"}, r["data"]["token"], "verified")
        resp = self.gw.report("R", {"topic": "merkle"}, r["data"]["token"], "verified")
        d = resp["data"]
        self.assertTrue(MerkleTree.verify_proof(d["leaf"], d["merkle_path"], d["merkle_root"]))
        proof = self.gw.merkle_proof(d["memory_id"])
        ok = self.gw.verify_merkle(d["memory_id"], proof["merkle_path"], proof["merkle_root"])
        self.assertEqual(ok["status"], "PASS")
        bad = [dict(step) for step in proof["merkle_path"]]
        self.assertTrue(bad)
        bad[0]["hash"] = "0" * 64
        self.assertEqual(self.gw.verify_merkle(d["memory_id"], bad, proof["merkle_root"])["status"], "FAIL")

    def test_missing_entry_hash_is_not_legalized(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ledger.jsonl")
            gw = mg.MemoryGateway(offline=False, persist_path=path)
            r = gw.issue_token("researcher", ("report",))
            gw.report("R", {"topic": "ok"}, r["data"]["token"], "verified")
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"seq": 2, "agent": "X", "payload": {}, "trust": "observed", "ts": 0}) + "\n")
            loaded = mg.MemoryGateway(offline=False, persist_path=path)
            self.assertEqual(loaded.verify_chain()["status"], "FAIL")
            self.assertEqual(loaded.verify_chain()["error"]["code"], "INTEGRITY_UNKNOWN")

    def test_persist_roundtrip_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ledger.jsonl")
            gw = mg.MemoryGateway(offline=False, persist_path=path)
            r = gw.issue_token("researcher", ("report",))
            gw.report("R", {"topic": "a"}, r["data"]["token"], "verified")
            gw.report("R", {"topic": "b"}, r["data"]["token"], "observed")
            loaded = mg.MemoryGateway(offline=False, persist_path=path)
            self.assertEqual(loaded.verify_chain()["status"], "PASS")
            r2 = loaded.issue_token("researcher", ("report",))
            cont = loaded.report("W", {"topic": "c"}, r2["data"]["token"], "verified")
            self.assertEqual(cont["data"]["memory_id"], 3)
            self.assertEqual(loaded.verify_chain()["status"], "PASS")


if __name__ == "__main__":
    unittest.main()