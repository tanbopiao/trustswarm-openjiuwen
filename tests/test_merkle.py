# -*- coding: utf-8 -*-
"""Merkle 树与路径证明测试。"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "demo"))

from merkle import EMPTY_ROOT, MerkleTree, hash_leaf  # noqa: E402


class MerkleTest(unittest.TestCase):
    def test_root_and_all_proofs(self):
        leaves = [hash_leaf(f"m{i}") for i in range(9)]
        tree = MerkleTree(leaves)
        self.assertNotEqual(tree.root, EMPTY_ROOT)
        for i, leaf in enumerate(leaves):
            self.assertTrue(MerkleTree.verify_proof(leaf, tree.proof(i), tree.root))

    def test_tampered_proof_rejected(self):
        leaves = [hash_leaf(f"m{i}") for i in range(4)]
        tree = MerkleTree(leaves)
        bad = [dict(step) for step in tree.proof(1)]
        bad[0]["hash"] = "0" * 64
        self.assertFalse(MerkleTree.verify_proof(leaves[1], bad, tree.root))

    def test_empty_tree(self):
        self.assertEqual(MerkleTree([]).root, EMPTY_ROOT)

    def test_index_out_of_range(self):
        tree = MerkleTree([hash_leaf("only")])
        with self.assertRaises(IndexError):
            tree.proof(1)


if __name__ == "__main__":
    unittest.main()