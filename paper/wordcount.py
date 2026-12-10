#!/usr/bin/env python3
"""Count the words in the body of paper.md (JOSS asks for 750-1750).

The YAML header, HTML comments and the reference list are not counted.
"""

import pathlib
import re
import sys

text = (pathlib.Path(__file__).parent / "paper.md").read_text()
body = text.split("---", 2)[2]
body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
body = body.split("# References")[0]
words = len(re.findall(r"[A-Za-z0-9][\w'’-]*", body))
print(f"{words} words")
sys.exit(0 if 750 <= words <= 1750 else 1)
