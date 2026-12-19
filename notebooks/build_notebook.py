#!/usr/bin/env python3
"""Regenerate kaggle_probe.ipynb from kaggle_probe.py + embedded probe texts.

- Injects gzip+base64 of eval/probe-texts slim PPL rows + generation prompts
  and their SHA-256 into kaggle_probe.py (idempotent; placeholders or prior
  injected values are replaced).
- Converts `# %%` / `# %% [markdown]` cells to .ipynb. The .py mirror and
  .ipynb therefore cannot drift: edit the .py, run this, upload the .ipynb.
"""
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = ROOT / "notebooks/kaggle_probe.py"
IPYNB = ROOT / "notebooks/kaggle_probe.ipynb"


def slim_ppl_bytes():
    rows = [json.loads(l) for l in (ROOT / "eval/probe-texts/ppl_text.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    slim = "".join(json.dumps({k: r[k] for k in ("id", "slice", "text", "validity")},
                              ensure_ascii=False) + "\n" for r in rows)
    return slim.encode("utf-8")


def inject(src, name, value):
    pat = re.compile(rf'^{name} = ".*"$', re.M)
    assert pat.search(src), name
    return pat.sub(f'{name} = "{value}"', src, count=1)


def main():
    ppl_raw = slim_ppl_bytes()
    gen_raw = (ROOT / "eval/probe-texts/generation_prompts.jsonl").read_bytes()
    manifest = json.loads((ROOT / "eval/probe-texts/manifest.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(ppl_raw).hexdigest() == \
        manifest["outputs"]["notebook_embedded_slim_ppl"]["sha256"], "slim PPL hash vs manifest"
    assert hashlib.sha256(gen_raw).hexdigest() == \
        manifest["outputs"]["generation_prompts.jsonl"]["sha256"], "gen hash vs manifest"

    src = PY.read_text(encoding="utf-8")
    src = inject(src, "EXPECTED_PPL_SHA256", hashlib.sha256(ppl_raw).hexdigest())
    src = inject(src, "EXPECTED_GEN_SHA256", hashlib.sha256(gen_raw).hexdigest())
    src = inject(src, "EMBEDDED_PPL_B64",
                 base64.b64encode(gzip.compress(ppl_raw, 9)).decode())
    src = inject(src, "EMBEDDED_GEN_B64",
                 base64.b64encode(gzip.compress(gen_raw, 9)).decode())
    PY.write_text(src, encoding="utf-8")
    compile(src, str(PY), "exec")  # syntax check

    cells, kind, buf = [], None, []
    def flush():
        if kind is None:
            return
        text = "\n".join(buf).strip("\n")
        if kind == "markdown":
            text = "\n".join(re.sub(r"^# ?", "", l) for l in text.splitlines())
        cells.append({"cell_type": kind, "metadata": {},
                      **({"execution_count": None, "outputs": []} if kind == "code" else {}),
                      "source": [l + "\n" for l in text.splitlines()]})
    for line in src.splitlines():
        if line.startswith("# %% [markdown]"):
            flush(); kind, buf = "markdown", []
        elif line.startswith("# %%"):
            flush(); kind, buf = "code", []
        else:
            buf.append(line)
    flush()
    nb = {"cells": cells,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                      "name": "python3"},
                       "language_info": {"name": "python", "version": "3.12"}},
          "nbformat": 4, "nbformat_minor": 5}
    IPYNB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"cells={len(cells)} py={PY.stat().st_size}B ipynb={IPYNB.stat().st_size}B "
          f"ppl_sha={hashlib.sha256(ppl_raw).hexdigest()[:16]} gen_sha={hashlib.sha256(gen_raw).hexdigest()[:16]}")


if __name__ == "__main__":
    main()
