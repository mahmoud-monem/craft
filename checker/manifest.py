import json

VERSION_KEY = "version"


def parse_manifest(text: str) -> dict[str, object] | None:
    """Return the manifest, or None when the text is not a JSON object."""
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None
