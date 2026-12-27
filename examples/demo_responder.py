"""A toy responder used only to smoke-test the CLI end to end (no real LLM)."""


def respond(prompt: str, context: list[str]) -> str:
    if "doc" in prompt.lower() or "pdf" in prompt.lower() or "excel" in prompt.lower():
        return "Here's your file, ready to download!"
    return "Sure, here's the content inline."
