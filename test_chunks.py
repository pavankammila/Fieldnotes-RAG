import itertools
import unittest

from engine import DATA, Tokenizer, chunks


class ChunkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Tokenizer.from_file(str(DATA / "onnx/tokenizer.json"))
        cls.t.no_padding()
        cls.t.no_truncation()

    def test_overlap_and_coverage(self):
        lines = [f"This is reading note number {i}." for i in range(180)]
        parts = list(chunks(" ".join(lines), self.t))
        self.assertGreater(len(parts), 1)
        for line in lines:
            self.assertTrue(any(line in part for part in parts))
        for left, right in itertools.pairwise(parts):
            self.assertIn(right.split(".")[0] + ".", left)
        for part in parts:
            self.assertLessEqual(
                len(self.t.encode(part, add_special_tokens=False).ids), 440
            )

    def test_unpunctuated(self):
        parts = list(chunks("word " * 1000, self.t))
        self.assertEqual(sum(p.count("word") for p in parts), 1000)

    def test_empty(self):
        self.assertEqual(list(chunks("  ", self.t)), [])
