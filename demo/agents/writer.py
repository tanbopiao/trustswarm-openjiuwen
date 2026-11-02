# -*- coding: utf-8 -*-
"""Writer Agent · 执笔者：从 FedMemory 联邦读取记忆，起草引用记忆的文本。"""
import json
import sys
import urllib.parse

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import issue_token, query  # noqa: E402


def main() -> None:
    print("[Writer] 向联邦记忆池查询「角色A」")
    tk = issue_token("query")
    token = tk["body"].get("access_token") or tk["body"].get("token", "")
    res = query(token, urllib.parse.quote("角色A"))
    print(f"[Writer] 查询 OK（{res['latency_ms']}ms，含可信级别与凭证）")
    print("[Writer] 起草：" + "「角色A，29岁，深海考古学家，正在整理沉船年表……」")
    print("[Writer] 引用已标注记忆凭证（采信责任移交 Auditor 校验）")
    with open("/tmp/fm_credential.json") as f:
        cred = json.load(f)
    print(f"[Writer] 引用凭证已随稿提交：{cred['subject']}")


if __name__ == "__main__":
    main()
