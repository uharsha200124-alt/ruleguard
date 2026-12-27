from __future__ import annotations

import argparse
import glob
import importlib
import sys

from dotenv import load_dotenv

from ruleguard.generator import generate_test_cases
from ruleguard.providers import build_client
from ruleguard.report import exit_code, format_report
from ruleguard.runner import Responder, run_rules
from ruleguard.schema import Rule

load_dotenv()  # picks up a .env file in the current directory, if one exists


def _load_responder(spec: str) -> Responder:
    if ":" not in spec:
        raise ValueError("--responder must be 'module.path:function_name'")
    module_name, func_name = spec.split(":", 1)
    module = importlib.import_module(module_name)
    return getattr(module, func_name)


def _expand_paths(patterns: list[str]) -> list[str]:
    paths: list[str] = []
    for pattern in patterns:
        matches = glob.glob(pattern)
        paths.extend(matches if matches else [pattern])
    return paths


def cmd_run(args: argparse.Namespace) -> int:
    responder = _load_responder(args.responder)
    judge_client = build_client(args.provider, model=args.judge_model)
    rules = [Rule.from_file(p) for p in _expand_paths(args.rules)]
    results = run_rules(rules, responder, judge_client)
    print(format_report(results))
    return exit_code(results)


def cmd_generate(args: argparse.Namespace) -> int:
    client = build_client(args.provider, model=args.model)
    for path in _expand_paths(args.rules):
        rule = Rule.from_file(path)
        new_cases = generate_test_cases(client, rule.text, count=args.count)
        rule.test_cases.extend(new_cases)
        rule.save(path)
        print(f"{path}: added {len(new_cases)} generated test case(s)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ruleguard")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="run rule files against your system and report pass/fail")
    run_p.add_argument("rules", nargs="+", help="rule YAML file(s) or glob pattern(s)")
    run_p.add_argument(
        "--responder",
        required=True,
        help="module.path:function_name - function takes (prompt, context) and returns the response text",
    )
    run_p.add_argument("--provider", choices=["anthropic", "openai", "gemini"], default="anthropic")
    run_p.add_argument("--judge-model", default=None)
    run_p.set_defaults(func=cmd_run)

    gen_p = sub.add_parser("generate", help="generate adversarial test cases for rule file(s)")
    gen_p.add_argument("rules", nargs="+", help="rule YAML file(s) or glob pattern(s)")
    gen_p.add_argument("--provider", choices=["anthropic", "openai", "gemini"], default="anthropic")
    gen_p.add_argument("--model", default=None)
    gen_p.add_argument("--count", type=int, default=10)
    gen_p.set_defaults(func=cmd_generate)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
