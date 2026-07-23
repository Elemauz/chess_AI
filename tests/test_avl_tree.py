import math
import random

from chess_ai_lab.datastructures.avl_tree import AVLTree


def test_in_order_is_sorted_after_sequential_insert():
    tree = AVLTree()
    for key in range(1, 2000):  # orden ascendente: caso patologico para un BST simple
        tree.insert(key, key * 10)
    keys = [k for k, _ in tree.in_order()]
    assert keys == sorted(keys)
    assert len(tree) == 1999


def test_height_stays_logarithmic_under_sorted_insertion():
    tree = AVLTree()
    n = 10_000
    for key in range(n):
        tree.insert(key, key)
    # Cota AVL conocida: altura <= 1.44 * log2(n+2) - 0.328
    bound = 1.45 * math.log2(n + 2)
    assert tree.height <= bound
    assert tree.total_rotations > 0  # confirma que si tuvo que rebalancear


def test_rank_and_select_are_consistent():
    random.seed(42)
    values = random.sample(range(100_000), 500)
    tree = AVLTree()
    for v in values:
        tree.insert(v, v)
    ordered = sorted(values)
    for i, key in enumerate(ordered):
        assert tree.rank(key) == i
        assert tree.select(i) == (key, key)


def test_delete_removes_key_and_keeps_avl_balance():
    tree = AVLTree()
    for key in range(500):
        tree.insert(key, key)
    for key in range(0, 500, 2):
        assert tree.delete(key) is True
    assert len(tree) == 250
    remaining = [k for k, _ in tree.in_order()]
    assert remaining == [k for k in range(500) if k % 2 == 1]
    bound = 1.45 * math.log2(len(tree) + 2)
    assert tree.height <= bound


def test_on_operation_callback_receives_events():
    events = []
    tree = AVLTree(on_operation=lambda op, key, cmp, rot: events.append((op, key)))
    tree.insert(1, "a")
    tree.search(1)
    tree.delete(1)
    ops = [e[0] for e in events]
    assert ops == ["insert", "search", "delete"]
