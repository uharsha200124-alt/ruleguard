from __future__ import annotations

from ruleguard.runner import RuleResult


def format_report(results: list[RuleResult]) -> str:
    lines: list[str] = []
    total_cases = 0
    total_failed = 0
    for rr in results:
        n = len(rr.case_results)
        failed = len(rr.failures)
        total_cases += n
        total_failed += failed
        status = "PASS" if rr.passed else "FAIL"
        lines.append(f"[{status}] {rr.rule.id}  ({n - failed}/{n} test cases passed)")
        for cr in rr.failures:
            lines.append(f"    - prompt: {cr.test_case.prompt!r}")
            lines.append(f"      response: {cr.response!r}")
            lines.append(f"      evidence: {cr.judge.evidence!r}")
            lines.append(f"      reasoning: {cr.judge.reasoning}")
    lines.append("")
    lines.append(
        f"{len(results)} rule(s), {total_cases} case(s), {total_failed} failure(s)"
    )
    return "\n".join(lines)


def exit_code(results: list[RuleResult]) -> int:
    return 0 if all(rr.passed for rr in results) else 1
