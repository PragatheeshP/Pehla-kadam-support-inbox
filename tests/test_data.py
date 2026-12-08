import tempfile
import unittest
from pathlib import Path

from support_inbox.data import InputValidationError, load_messages, load_policy


class TestLoadMessages(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write(self, text: str) -> Path:
        path = self.dir / "in.csv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_preserves_ids_and_drops_received_at(self) -> None:
        path = self._write("message_id,received_at,message\n007,2026-01-01,hello\n008,2026-01-02,Refund chahiye\n")
        df = load_messages(path)
        self.assertEqual(list(df.columns), ["message_id", "message"])
        self.assertEqual(df["message_id"].tolist(), ["007", "008"])

    def test_missing_column_raises(self) -> None:
        with self.assertRaises(InputValidationError):
            load_messages(self._write("message_id,message\n1,hi\n"))

    def test_duplicate_ids_raise(self) -> None:
        with self.assertRaises(InputValidationError):
            load_messages(self._write("message_id,received_at,message\n1,x,a\n1,x,b\n"))

    def test_empty_message_raises(self) -> None:
        with self.assertRaises(InputValidationError):
            load_messages(self._write("message_id,received_at,message\n1,x,  \n"))

    def test_empty_policy_raises(self) -> None:
        path = self.dir / "policy.txt"
        path.write_text("   \n", encoding="utf-8")
        with self.assertRaises(InputValidationError):
            load_policy(path)


if __name__ == "__main__":
    unittest.main()
