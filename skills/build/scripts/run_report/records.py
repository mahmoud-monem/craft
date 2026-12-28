from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from .prices import Request, Tokens

Record = dict[str, Any]

_NOT_A_MODEL = "<synthetic>"
UNKNOWN_FORMAT = "unknown transcript format"
_VERDICT_LINE = re.compile(r"^VERDICT:(.*)$", re.MULTILINE)


class NumbersNotAvailable(Exception):
    """No number of the run can be determined; the message is the reason."""


def has_known_shape(record: Record) -> bool:
    match record:
        case {"timestamp": at} if not isinstance(at, str):
            return False
        case {"type": "user", "origin": origin} if not isinstance(origin, dict | None):
            return False
        case {"type": "user", "timestamp": _, "message": {"content": str()}}:
            return True
        case {"type": "user", "timestamp": _, "message": {"content": [*blocks]}}:
            return all(map(_is_known_block, blocks))
        case {
            "type": "assistant",
            "timestamp": _,
            "message": {
                "id": str(),
                "model": str(),
                "content": [*blocks],
                "usage": {
                    "input_tokens": int(),
                    "cache_creation": {
                        "ephemeral_5m_input_tokens": int(),
                        "ephemeral_1h_input_tokens": int(),
                    },
                    "cache_read_input_tokens": int(),
                    "output_tokens": int(),
                },
            },
        }:
            return all(map(_is_known_block, blocks))
        case {"type": "user" | "assistant"}:
            return False
        case {"subtype": "turn_duration"} if "timestamp" not in record:
            return False
        case {"type": str()}:
            return True
        case _:
            return False


def _is_known_block(block: object) -> bool:
    match block:
        case (
            {"type": "text", "text": str()}
            | {"type": "tool_use", "id": str(), "name": str()}
            | {"type": "tool_result", "tool_use_id": str()}
        ):
            return True
        case {"type": "text" | "tool_use" | "tool_result"}:
            return False
        case {"type": str()}:
            return True
        case _:
            return False


def prompt_of(records: Sequence[Record]) -> str | None:
    """The words of the first record from the user; None when they cannot be read."""
    # A forked agent starts with a reply, so the first record of all is not it.
    match next(filter(is_from_the_user, records), None):
        case {"type": "user", "message": {"content": str(words)}}:
            return words
        case {"type": "user", "message": {"content": [*blocks]}}:
            return _words(blocks) or None
    return None


def is_from_the_user(record: Record) -> bool:
    """By either mark, so that a prompt that lacks one of them is not passed over."""
    match record:
        case {"type": "user"} | {"message": {"role": "user"}}:
            return True
    return False


def is_reply(record: Record) -> bool:
    """Say whether a model wrote the record, and not Claude Code in its place."""
    match record:
        case {"type": "assistant", "message": {"model": model}}:
            return model != _NOT_A_MODEL
    return False


def _words(blocks: list[object]) -> str:
    words = []
    for block in blocks:
        match block:
            case {"type": "text", "text": str(text)}:
                words.append(text)
    return "\n".join(words)


def time_of(record: Record) -> datetime:
    try:
        at = datetime.fromisoformat(record["timestamp"])
    except ValueError as exc:
        raise NumbersNotAvailable(UNKNOWN_FORMAT) from exc
    # A time without a zone cannot be compared with the others.
    if at.tzinfo is None:
        raise NumbersNotAvailable(UNKNOWN_FORMAT)
    return at


def requests_of(records: Sequence[Record]) -> tuple[Request, ...]:
    # Several records repeat one message and its usage.
    messages = {
        record["message"]["id"]: record["message"]
        for record in records
        if record["type"] == "assistant"
    }.values()
    return tuple(
        Request(message["model"], _tokens(message["usage"]))
        for message in messages
        if message["model"] != _NOT_A_MODEL
    )


def _tokens(usage: Record) -> Tokens:
    return Tokens(
        usage["input_tokens"],
        usage["cache_creation"]["ephemeral_5m_input_tokens"],
        usage["cache_creation"]["ephemeral_1h_input_tokens"],
        usage["cache_read_input_tokens"],
        usage["output_tokens"],
    )


def verdict_of(records: Sequence[Record]) -> str | None:
    texts = []
    for record in records:
        if record["type"] == "assistant":
            texts += [block["text"] for block in blocks_of(record) if _has_words(block)]
    verdicts = _VERDICT_LINE.findall(texts[-1]) if texts else []
    return verdicts[-1].strip() if verdicts else None


def _has_words(block: Record) -> bool:
    return block["type"] == "text" and bool(block["text"].strip())


def blocks_of(record: Record) -> list[Record]:
    content = record["message"].get("content")
    return content if isinstance(content, list) else []
