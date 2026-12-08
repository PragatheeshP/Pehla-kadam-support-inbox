import tempfile
import unittest
from pathlib import Path

from support_inbox.cache import ResponseCache
from support_inbox.llm import LLMResponse


class TestResponseCache(unittest.TestCase):
    def test_round_trip_persists_across_instances(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            ResponseCache(path).store("m", "prompt", LLMResponse("out", 3, 4))
            hit = ResponseCache(path).lookup("m", "prompt")
            self.assertEqual((hit.text, hit.input_tokens, hit.output_tokens), ("out", 3, 4))

    def test_key_depends_on_model_and_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = ResponseCache(Path(tmp) / "c.json")
            cache.store("m1", "prompt", LLMResponse("out", 1, 1))
            self.assertIsNone(cache.lookup("m2", "prompt"))
            self.assertIsNone(cache.lookup("m1", "other prompt"))

    def test_corrupt_file_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertIsNone(ResponseCache(path).lookup("m", "p"))


if __name__ == "__main__":
    unittest.main()
