"""Display-layer text cleaning for PDF-extracted annotation text.

Cleaning applies only to what the annotator sees; callers keep the raw text
alongside the cleaned version.  Rule ids and execution order are frozen by
the P3c contract §7::

    ligature -> sigma_dup -> digit_pair_dup -> hyphen_join ->
    hyphen_compound -> whitespace
"""

from __future__ import annotations

import re

RULE_ORDER: tuple[str, ...] = (
    "ligature",
    "sigma_dup",
    "digit_pair_dup",
    "hyphen_join",
    "hyphen_compound",
    "whitespace",
)

_LIGATURES: dict[str, str] = {
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "ﬅ": "st",
}

# Duplicated noise-level sigma pair; either copy may be the already-rendered
# unicode `σ` or the LaTeX `\sigma` residue, e.g. `\sigma=15\sigma=15` or
# the mixed `σ=15\sigma=15` -> `σ=15`.
_SIGMA_DUP = re.compile(r"(?:σ|\\sigma)=(\d+)(?:σ|\\sigma)=\1")
# Any residual LaTeX sigma that survived the dedup step.
_SIGMA_RESIDUAL = re.compile(r"\\sigma")
# Whole integer token: decimals and digits adjacent to a dot are excluded.
_INT_TOKEN = re.compile(r"(?<![\d.])\d+(?![\d.])")
# Genuine PDF line-break word split: lowercase letter on both sides, e.g.
# `Partic- ularly` -> `Particularly`; the hyphen is part of the broken word.
_HYPHEN_JOIN = re.compile(r"(?<=[a-z])- (?=[a-z])")
# Compound term split across a line: keep the hyphen, drop only the space,
# e.g. `Spatial- Frequency` -> `Spatial-Frequency`, `Challenge- 60` ->
# `Challenge-60`.
_HYPHEN_COMPOUND = re.compile(r"(\w+)- (\w+)")
_WHITESPACE = re.compile(r"\s+")


def _ligature(text: str) -> str:
    for src, dst in _LIGATURES.items():
        text = text.replace(src, dst)
    return text


def _sigma_dup(text: str) -> str:
    text = _SIGMA_DUP.sub(r"σ=\1", text)
    text = _SIGMA_RESIDUAL.sub("σ", text)
    return text


def _digit_pair_dup(text: str) -> str:
    # Only 4+ digit doubled pairs are treated as extraction artifacts
    # (`2525` -> `25`, `5050` -> `50`); a two-digit repeat such as `11` is a
    # genuine number and must not be collapsed.
    def _repl(match: re.Match[str]) -> str:
        token = match.group(0)
        half = len(token) // 2
        if len(token) >= 4 and len(token) % 2 == 0 and token[:half] == token[half:]:
            return token[:half]
        return token

    return _INT_TOKEN.sub(_repl, text)


def _hyphen_join(text: str) -> str:
    return _HYPHEN_JOIN.sub("", text)


def _hyphen_compound(text: str) -> str:
    return _HYPHEN_COMPOUND.sub(r"\1-\2", text)


def _whitespace(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


_RULE_FUNCS: tuple[tuple[str, object], ...] = (
    ("ligature", _ligature),
    ("sigma_dup", _sigma_dup),
    ("digit_pair_dup", _digit_pair_dup),
    ("hyphen_join", _hyphen_join),
    ("hyphen_compound", _hyphen_compound),
    ("whitespace", _whitespace),
)


def clean_display_text(text: str) -> tuple[str, list[str]]:
    """Return ``(cleaned_text, applied_rule_ids)``.

    A rule id is recorded only when that rule actually changed the text.
    Re-running on already-cleaned text yields an empty rule list (apart from
    ``whitespace`` when the input still carried repeated or surrounding
    spaces).
    """
    applied: list[str] = []
    current = text
    for rule_id, func in _RULE_FUNCS:
        nxt = func(current)
        if nxt != current:
            applied.append(rule_id)
        current = nxt
    return current, applied
