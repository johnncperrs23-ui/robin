#!/usr/bin/env python3
"""Run a Robin investigation from the terminal, without the Streamlit UI.

Usage:
    python robin_cli.py "your query"
    python robin_cli.py "your query" --model claude-sonnet-5 --preset threat_intel
    python robin_cli.py --list-models
"""
import argparse
import sys

from config import RobinConfig
from llm_utils import get_model_choices
from pipeline import PipelineError, run_investigation
from prompts import PRESETS

STAGES = {
    "load_llm": "Loading model",
    "refine": "Refining query",
    "search": "Searching dark web engines over Tor",
    "filter": "Filtering results",
    "scrape": "Reading pages",
    "summarize": "Writing summary",
    "pivots": "Suggesting follow-up queries",
    "save": "Saving investigation",
}


def main():
    p = argparse.ArgumentParser(description="Robin dark web OSINT, command-line version")
    p.add_argument("query", nargs="?", help="what to investigate")
    p.add_argument("--model", help="model name (see --list-models); default: first available")
    p.add_argument("--preset", default=None, choices=sorted(PRESETS), help="report style")
    p.add_argument("--max-results", type=int, default=None)
    p.add_argument("--max-scrape", type=int, default=None)
    p.add_argument("--threads", type=int, default=None)
    p.add_argument("--list-models", action="store_true", help="show available models and exit")
    p.add_argument("--no-save", action="store_true", help="don't save to investigations/")
    args = p.parse_args()

    cfg = RobinConfig.from_env()
    models = get_model_choices(cfg)

    if args.list_models:
        print("\n".join(models) if models else "No models found: put an API key in .env")
        return 0
    if not args.query:
        p.error("give a query, or use --list-models")
    if not models and not args.model:
        print("No models found. Put an API key in .env (see .env.example).", file=sys.stderr)
        return 1

    model = args.model or models[0]
    print(f"Model: {model}\n", file=sys.stderr)

    def on_stage(name, _inv):
        print(f"[*] {STAGES.get(name, name)}...", file=sys.stderr)

    try:
        inv = run_investigation(
            cfg,
            args.query,
            model,
            preset=args.preset or cfg.default_preset,
            max_results=args.max_results or cfg.default_max_results,
            max_scrape=args.max_scrape or cfg.default_max_scrape,
            content_chars=cfg.default_content_chars,
            threads=args.threads or cfg.default_threads,
            on_stage=on_stage,
            investigations_dir=cfg.investigations_dir,
            save=not args.no_save,
        )
    except PipelineError as exc:
        print(f"\nFailed: {exc}", file=sys.stderr)
        return 1

    print(f"\nStatus: {inv.status}  (results: {len(inv.results)}, "
          f"kept: {len(inv.filtered)}, read: {len(inv.scraped or {})})\n")
    if inv.refined:
        print(f"Refined query: {inv.refined}\n")
    if inv.summary:
        print(inv.summary)
    if inv.filtered:
        print("\nSources:")
        for r in inv.filtered:
            print(f"  - {r.get('title', '')}  {r.get('link', '')}")
    if inv.pivots:
        print("\nFollow-up queries:")
        for q in inv.pivots:
            print(f"  - {q}")
    if inv.saved_as:
        print(f"\nSaved to {inv.saved_as}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
