import hashlib
import unittest

from diff import compare
from langcordon import verify


class Properties(unittest.TestCase):
    def test_bounds(self) -> None:
        for a in range(0, 10001, 100):
            for b in (0, 500, 501, 10000):
                result = compare(a, b)
                self.assertEqual(result["result"] == "expansion", b > a)
                if a != b:
                    witness = result["witness_cents"]
                    self.assertNotEqual(witness <= a, witness <= b)

    def test_anchor(self) -> None:
        anchor = hashlib.sha256(b'{"Events":[1]}').hexdigest()
        self.assertTrue(verify({"Events": [1]}, anchor))
        self.assertFalse(verify({"Events": []}, anchor))
