# -*- coding: utf-8 -*-
"""TrustSwarm · Merkle 树与路径证明

真实 Merkle 树实现，补上此前“链式哈希被称作 Merkle”的缺口：
- 叶子哈希：sha256(entry_hash 的规范字节)
- 奇数节点复制补齐；root 可复算
- proof 支持第三方仅凭 leaf + path + root 验证，不暴露整本账本
"""
import hashlib
import json

EMPTY_ROOT = "0" * 64


def canonical(obj) -> bytes:
    """稳定序列化：同一对象始终得到同一字节串。"""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()


def hash_leaf(data) -> str:
    """叶子哈希：字符串/字节直接哈希，其它对象先规范序列化。"""
    if isinstance(data, bytes):
        raw = data
    elif isinstance(data, str):
        raw = data.encode()
    else:
        raw = canonical(data)
    return hashlib.sha256(raw).hexdigest()


def _hash_pair(left: str, right: str) -> str:
    return hashlib.sha256((left + right).encode()).hexdigest()


class MerkleTree:
    """由叶子哈希列表构建的二叉 Merkle 树。"""

    def __init__(self, leaves: list[str]) -> None:
        self.leaves = list(leaves)
        self.levels: list[list[str]] = []
        if not self.leaves:
            self.root = EMPTY_ROOT
            return
        level = list(self.leaves)
        self.levels.append(level)
        while len(level) > 1:
            nxt = [_hash_pair(level[i], level[i + 1]) for i in range(0, len(level) - 1, 2)]
            if len(level) % 2 == 1:          # 奇数节点复制最后一个，保证满二叉树
                nxt.append(_hash_pair(level[-1], level[-1]))
            level = nxt
            self.levels.append(level)
        self.root = level[0]

    def proof(self, index: int) -> list[dict]:
        """返回某叶子的 Merkle 路径：每步记录兄弟哈希与方向。"""
        if not 0 <= index < len(self.leaves):
            raise IndexError(f"leaf index {index} 越界（共 {len(self.leaves)} 叶）")
        path: list[dict] = []
        idx = index
        for level in self.levels[:-1]:
            sibling = idx ^ 1
            if sibling >= len(level):
                sibling = idx
            path.append({"side": "left" if sibling < idx else "right", "hash": level[sibling]})
            idx //= 2
        return path

    @staticmethod
    def verify_proof(leaf_hash: str, proof: list[dict], root: str) -> bool:
        """仅凭叶子哈希、路径与根校验成员关系。"""
        cur = leaf_hash
        for step in proof:
            sib = step.get("hash", "")
            if step.get("side") == "left":
                cur = _hash_pair(sib, cur)
            else:
                cur = _hash_pair(cur, sib)
        return cur == root


def merkle_root(leaves: list[str]) -> str:
    return MerkleTree(leaves).root


def selftest() -> None:
    leaves = [hash_leaf(f"m{i}") for i in range(5)]
    tree = MerkleTree(leaves)
    assert tree.root and tree.root != EMPTY_ROOT
    for i in range(len(leaves)):
        assert MerkleTree.verify_proof(leaves[i], tree.proof(i), tree.root)
    bad = list(tree.proof(0))
    bad[0] = {"side": bad[0]["side"], "hash": "0" * 64}
    assert not MerkleTree.verify_proof(leaves[0], bad, tree.root)
    assert MerkleTree([]).root == EMPTY_ROOT
    print("[merkle] selftest PASS：root/路径/篡改拒绝/空树")


if __name__ == "__main__":
    selftest()