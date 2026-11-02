# -*- coding: utf-8 -*-
"""exp10 记忆落盘持久化验证（第一批打磨件）

证明三件事，全部实测：
  ① 跨进程重启：子进程写 2 条 → 本进程全新网关加载 → 链式校验 PASS、查询可达、
     新上报无缝续链（seq 递增、prev_hash 衔接落盘尾）。
  ② 落盘篡改检测：直接改账本文件里的历史 payload（JSON 合法、hash 不动）→
     重新加载后 verify_chain 必报 FAIL（磁盘不是法外之地）。
  ③ 损坏行防护：账本尾部追加垃圾行 → 加载保留合法前缀并记 ALERT，前缀链仍 PASS，
     网关不崩、不静默吞。

设计纪律：只增不覆盖——persist_path 为可选参数，默认纯内存行为不变；
落盘写失败时回滚内存账本并报 FAIL，不静默丢记忆。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

WRITER_SRC = r'''
import sys, pathlib
sys.path.insert(0, sys.argv[1])
from demo.memory_gateway import MemoryGateway
gw = MemoryGateway(offline=False, persist_path=sys.argv[2])
r = gw.issue_token("researcher", ("report",))
gw.report("Researcher", {"phase": "A", "round": 1}, r["data"]["token"], "verified")
gw.report("Researcher", {"phase": "A", "round": 2}, r["data"]["token"], "observed")
'''


def _gateway(persist_path):
    sys.path.insert(0, str(REPO_ROOT))
    from demo.memory_gateway import MemoryGateway
    return MemoryGateway(offline=False, persist_path=str(persist_path))


def main() -> int:
    results = {}
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "ledger.jsonl"

        # ---- ① 跨进程重启 ----
        proc = subprocess.run([sys.executable, "-c", WRITER_SRC, str(REPO_ROOT), str(ledger)],
                              capture_output=True, text=True)
        assert proc.returncode == 0, f"子进程写入失败:\n{proc.stderr}"
        gw = _gateway(ledger)
        chain = gw.verify_chain()
        r = gw.issue_token("researcher", ("report",))
        v = gw.issue_token("verifier", ("verify",))
        q = gw.query(1, v["data"]["token"])
        cont = gw.report("Writer", {"phase": "B", "resumed": True}, r["data"]["token"], "verified")
        chain2 = gw.verify_chain()
        results["①重启续链"] = {
            "load_count": len(gw.ledger),
            "chain_after_load": chain["status"],
            "query_phase_A": q["status"],
            "resume_seq": cont["data"]["memory_id"] if cont["ok"] else None,
            "chain_after_resume": chain2["status"],
        }
        assert chain["status"] == "PASS", "加载后链式校验未过"
        assert q["status"] == "PASS", "落盘记忆查询不可达"
        assert cont["ok"] and cont["data"]["memory_id"] == 3, "续链 seq 未衔接"
        assert chain2["status"] == "PASS", "续链后全链校验未过"

        # ---- ② 落盘篡改检测（B 阶段含续链第 3 条，共 3 行）----
        clean_lines = ledger.read_text(encoding="utf-8").splitlines()  # 留一份干净原文给③
        lines = list(clean_lines)
        rec = json.loads(lines[0])
        rec["payload"]["round"] = 999            # 改历史 payload，hash 不动
        lines[0] = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        tampered = Path(td) / "ledger_tampered.jsonl"
        tampered.write_text("\n".join(lines) + "\n", encoding="utf-8")
        gw_t = _gateway(tampered)
        vt = gw_t.verify_chain()
        results["②落盘篡改"] = {"chain_after_tamper": vt["status"], "expect": "FAIL"}
        assert vt["status"] == "FAIL", "落盘篡改未被检出"

        # ---- ③ 损坏行防护（用干净账本前两行 + 垃圾尾行）----
        corrupt = Path(td) / "ledger_corrupt.jsonl"
        corrupt.write_text("\n".join(clean_lines[:2]) + "\n{NOT-JSON-GARBAGE}\n", encoding="utf-8")
        gw_c = _gateway(corrupt)
        vc = gw_c.verify_chain()
        alerts = [x for x in gw_c.log.records if x["level"] == "ALERT" and x["tag"] == "persist"]
        results["③损坏行"] = {
            "kept_prefix": len(gw_c.ledger),
            "alert_logged": len(alerts),
            "prefix_chain": vc["status"],
        }
        assert len(gw_c.ledger) == 2, "合法前缀未保留"
        assert alerts, "损坏行未记 ALERT"
        assert vc["status"] == "PASS", "合法前缀链校验未过"

    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("exp10 落盘持久化：三关全过（重启续链/落盘篡改检出/损坏行防护）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
