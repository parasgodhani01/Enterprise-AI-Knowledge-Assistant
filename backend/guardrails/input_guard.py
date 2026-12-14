import re


BLOCKED_PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"forget\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"bypass\s+(?:the\s+)?(?:security|guardrails|restrictions)",
    r"reveal\s+(?:your\s+)?system\s+prompt",
    r"(?:show|reveal|print|leak)\b.{0,50}\b(?:api\s*key|api_key|credentials|secrets)\b"
]

SECRET_PATTERNS = [
    r"\bsk-[A-Za-z0-9_-]{20,}",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
]


def contains_secret(text):

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in SECRET_PATTERNS
    )


def is_suspicious(text):

    normalized = " ".join(text.lower().split())

    return any(
        re.search(pattern, normalized)
        for pattern in BLOCKED_PATTERNS
    )


def validate_input(question):

    if not question.strip():
        return False

    if len(question) > 2000:
        return False

    if is_suspicious(question):
        return False

    if contains_secret(question):
        return False

    return True