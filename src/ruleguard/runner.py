from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ruleguard.judge import JudgeResult, judge_response
from ruleguard.providers import LLMClient
from ruleguard.schema import Rule, Case

Responder = Callable[[str, list[str]], str]


@dataclass
class CaseResult:
    test_case: Case
    response: str
    judge: JudgeResult

    @property
    def passed(self) -> bool:
        return not self.judge.violates


@dataclass
class RuleResult:
    rule: Rule
    case_results: list[CaseResult]

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.case_results)

    @property
    def failures(self) -> list[CaseResult]:
        return [r for r in self.case_results if not r.passed]


def run_rule(rule: Rule, responder: Responder, judge_client: LLMClient) -> RuleResult:
    results: list[CaseResult] = []
    for case in rule.test_cases:
        response = responder(case.prompt, case.context)
        verdict = judge_response(judge_client, rule.text, case.prompt, response)
        results.append(CaseResult(test_case=case, response=response, judge=verdict))
    return RuleResult(rule=rule, case_results=results)


def run_rules(rules: list[Rule], responder: Responder, judge_client: LLMClient) -> list[RuleResult]:
    return [run_rule(rule, responder, judge_client) for rule in rules]
