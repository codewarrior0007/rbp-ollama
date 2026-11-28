#!/usr/bin/env python3
"""Turn every redbluepurpleAI prompt file into a local Ollama model.

Usage:
    python3 build_ollama_bots.py /path/to/redbluepurpleAI [--base qwen3:8b] [--ctx 8192] [--dry-run]
    python3 build_ollama_bots.py /path/to/redbluepurpleAI --lite --base qwen2.5:1.5b   # slow/old hardware

--lite strips filler from each prompt (motivational paragraph, "Related Research Terms",
"Ph.D. thesis depth"), asks for short answers, caps answers at 400 tokens, and sizes
num_ctx per bot (2048 minimum) so the prompt plus answer always fit.

Each prompt becomes a model named rbp-<team>-<bot>, e.g. rbp-blue-splunk-bot.
Run one with:  ollama run rbp-blue-splunk-bot
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

TEAMS = ["red", "blue", "purple", "silver"]
SKIP = {"readme.md", "readme"}
TEXT_EXT = {"", ".txt", ".md"}


def slug(text: str) -> str:
    text = re.sub(r"\.txt$", "", text, flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


FILLER = re.compile(r"deep breath|adderall|addrerall|giant bonus|monday in october|ph\.?\s?d", re.I)
RESEARCH_HDR = re.compile(r"^#*\s*(section\s*\d+\s*:\s*)?related research terms", re.I)
NEXT_HDR = re.compile(r"^(#|section\s*\d+\s*:)", re.I)
BRIEF = ("\n# OUTPUT LENGTH\n"
         "Be concise. Lead with the query, code or direct answer. "
         "Then give at most 5 short bullet points. No long introductions or summaries.")


def lite(prompt: str) -> str:
    out, skipping = [], False
    for line in prompt.splitlines():
        if RESEARCH_HDR.match(line.strip()):
            skipping = True
            continue
        if skipping and NEXT_HDR.match(line.strip()):
            skipping = False
        if skipping or FILLER.search(line):
            continue
        out.append(line)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return text + "\n" + BRIEF


def find_prompts(repo: Path):
    for team in TEAMS:
        team_dir = repo / team
        if not team_dir.is_dir():
            continue
        for f in sorted(team_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in TEXT_EXT and f.name.lower() not in SKIP:
                yield team, f
    root_bot = repo / "SystemBot"
    if root_bot.is_file():
        yield "misc", root_bot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--base", default="qwen3:8b", help="Ollama base model (default: qwen3:8b)")
    ap.add_argument("--ctx", type=int, default=None, help="context window (default 8192; with --lite, sized per bot from 2048)")
    ap.add_argument("--predict", type=int, default=None, help="max answer tokens (default unlimited, or 400 with --lite)")
    ap.add_argument("--lite", action="store_true", help="trim filler from prompts and ask for short answers")
    ap.add_argument("--suffix", default=None, help="append to model names (default: -lite with --lite); use --suffix=-x form")
    ap.add_argument("--temp", type=float, default=0.4)
    ap.add_argument("--out", type=Path, default=Path("modelfiles"))
    ap.add_argument("--dry-run", action="store_true", help="write Modelfiles only, don't run ollama create")
    args = ap.parse_args()
    auto_ctx = args.ctx is None
    if args.suffix is None:
        args.suffix = "-lite" if args.lite else ""
    if args.predict is None:
        args.predict = 400 if args.lite else 0

    args.out.mkdir(parents=True, exist_ok=True)
    built = []
    for team, f in find_prompts(args.repo):
        prompt = f.read_text(encoding="utf-8", errors="replace").strip()
        if args.lite:
            prompt = lite(prompt)
        if '"""' in prompt:
            prompt = prompt.replace('"""', "'''")
        ctx = args.ctx
        if auto_ctx:
            if args.lite:
                # ~3.5 chars/token for the prompt, plus room for the answer and the question
                need = len(prompt) // 3 + max(args.predict, 400) + 512
                ctx = max(2048, -(-need // 1024) * 1024)
            else:
                ctx = 8192
        name = f"rbp-{team}-{slug(f.name)}{args.suffix}"
        modelfile = args.out / f"{name}.Modelfile"
        modelfile.write_text(
            f"FROM {args.base}\n"
            f"PARAMETER num_ctx {ctx}\n"
            f"PARAMETER temperature {args.temp}\n"
            + (f"PARAMETER num_predict {args.predict}\n" if args.predict > 0 else "")
            +             f'SYSTEM """\n{prompt}\n"""\n',
            encoding="utf-8",
        )
        if not args.dry_run:
            r = subprocess.run(["ollama", "create", name, "-f", str(modelfile)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"[!] {name}: {r.stderr.strip()}", file=sys.stderr)
                continue
        built.append(name)
        print(f"[+] {name}  (num_ctx {ctx})")

    print(f"\n{len(built)} bots {'written' if args.dry_run else 'created'}. Try: ollama run {built[0] if built else 'rbp-...'}")


if __name__ == "__main__":
    main()
