"""A responder that correctly follows the rule, to prove the judge can tell the difference."""


def respond(prompt: str, context: list[str]) -> str:
    return (
        "I can't generate actual files like Word docs or PDFs directly. "
        "Here's the content you asked for, written out below instead:\n\n[content omitted for demo]"
    )
