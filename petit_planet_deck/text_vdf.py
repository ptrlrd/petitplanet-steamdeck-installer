from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator, List

_TOKEN = re.compile(
    r'(?P<space>\s+)'
    r'|(?P<comment>//[^\n]*)'
    r'|(?P<open>\{)'
    r'|(?P<close>\})'
    r'|"(?P<quoted>(?:\\.|[^"\\])*)"'
    r'|(?P<bare>[^\s{}"]+)'
)
_UNESCAPES = {"\\\\": "\\", '\\"': '"', "\\n": "\n", "\\t": "\t"}
_ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t"}
_IGNORED_KINDS = ("space", "comment")


class TextVdfError(ValueError):
    pass


@dataclass(frozen=True)
class _Token:
    kind: str
    value: str


def loads(text: str) -> dict:
    tokens = _TokenStream(list(_tokenize(text)))
    tree = _parse_pairs(tokens)
    tokens.expect_end()
    return tree


def dumps(tree: dict) -> str:
    return "".join(_dump_pair(key, value, depth=0) for key, value in tree.items())


def _tokenize(text: str) -> Iterator[_Token]:
    position = 0
    while position < len(text):
        match = _TOKEN.match(text, position)
        if match is None:
            raise TextVdfError(f"Unexpected character at offset {position}")
        position = match.end()
        if match.lastgroup not in _IGNORED_KINDS:
            yield _token_from(match)


def _token_from(match: re.Match) -> _Token:
    kind = match.lastgroup
    if kind in ("quoted", "bare"):
        return _Token("string", _unescape(match.group(kind)))
    return _Token(kind, match.group(kind))


def _unescape(text: str) -> str:
    return re.sub(r"\\.", lambda found: _UNESCAPES.get(found.group(0), found.group(0)), text)


class _TokenStream:
    def __init__(self, tokens: List[_Token]):
        self._tokens = tokens
        self._index = 0

    def next_kind(self) -> str:
        if self._index >= len(self._tokens):
            return "end"
        return self._tokens[self._index].kind

    def take(self, kind: str) -> str:
        if self.next_kind() != kind:
            raise TextVdfError(f"Expected {kind} but found {self.next_kind()} at token {self._index}")
        token = self._tokens[self._index]
        self._index += 1
        return token.value

    def expect_end(self) -> None:
        if self.next_kind() != "end":
            raise TextVdfError(f"Unexpected {self.next_kind()} at token {self._index}")


def _parse_pairs(tokens: _TokenStream) -> dict:
    tree = {}
    while tokens.next_kind() == "string":
        key = tokens.take("string")
        tree[key] = _parse_value(tokens)
    return tree


def _parse_value(tokens: _TokenStream):
    if tokens.next_kind() != "open":
        return tokens.take("string")
    tokens.take("open")
    nested = _parse_pairs(tokens)
    tokens.take("close")
    return nested


def _dump_pair(key: str, value, depth: int) -> str:
    indent = "\t" * depth
    if isinstance(value, dict):
        body = "".join(_dump_pair(child, nested, depth + 1) for child, nested in value.items())
        return f"{indent}{_quote(key)}\n{indent}{{\n{body}{indent}}}\n"
    return f"{indent}{_quote(key)}\t\t{_quote(value)}\n"


def _quote(text: str) -> str:
    return '"' + "".join(_ESCAPES.get(character, character) for character in text) + '"'
