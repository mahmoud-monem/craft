import json

from checker.version import Version

VERSION_KEY = "version"


def parse_manifest(text: str) -> dict[str, object] | None:
    """Return the manifest, or None when the text is not a JSON object."""
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def written_version(manifest: dict[str, object]) -> str | None:
    """Return the version as the manifest writes it, valid or not."""
    return str(manifest[VERSION_KEY]) if VERSION_KEY in manifest else None


def with_version(text: str, version: Version) -> str:
    """Return the text of a manifest, which must be a JSON object, with another version."""
    manifest = {**json.loads(text), VERSION_KEY: str(version)}
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
