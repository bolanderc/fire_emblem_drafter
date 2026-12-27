"""Executable documentation examples form part of the release contract."""

import contextlib
import io
import re
import unittest
from pathlib import Path


class DocumentationExamples(unittest.TestCase):
    def test_python_examples(self):
        path = Path(__file__).resolve().parents[1] / "README.md"
        text = path.read_text(encoding="utf-8")
        examples = re.findall(r"^\x60\x60\x60python\s*\n(.*?)^\x60\x60\x60\s*$", text, re.M | re.S)
        self.assertGreaterEqual(len(examples), 14)
        for index, snippet in enumerate(examples, 1):
            with self.subTest(example=index), contextlib.redirect_stdout(io.StringIO()):
                exec(compile(snippet, "README example {}".format(index), "exec"), {"__name__": "__main__"})


if __name__ == "__main__":
    unittest.main()
