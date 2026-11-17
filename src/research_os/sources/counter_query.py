"""Counter-queries for P7 falsification (plan §2.2).

Deterministic on purpose: query rewriting is a semantic judgment, and this phase
only needs a search string that can be audited and tested. The identity key has
seven segments (`research/claims.py:107-126`):

    0=subject 1=task 2=dataset 3=metric 4=direction 5=conditions 6=value_bucket

Only `subject` and the first `dataset` are useful here. Measured on the real
database, segment 0 is a *slot* rather than a name in 144 of 334 supported
claims (`self@sv_…` 129, empty 13, literal "None" 2), so a query built by
formatting it directly would read `"self@sv_c37f54b95bc2 negative ablation"`.
"""

from __future__ import annotations

import re

_SEGMENT_SPLIT = "|"
# Words that carry no search signal; a claim's verbs are not a method name.
_VERBS = frozenset(
    """achieves achieve obtains obtain provides provide demonstrates demonstrate shows
    show improves improve outperform outperforms outperforming restores restore
    compared comparison recent method methods results result""".split()
)
_NUMERIC = re.compile(r"^\d+(?:\.\d+)?$")
_STOPWORDS = frozenset(
    """the a an our we us this that these those in on of for with and or when while
    not only also notably specifically particularly instance table tables figure figures
    shows show shown method methods approach recent previous best over than compared
    comparison paper works work""".split()
)

# Phrases that actually occur in this field's metadata. Measured on the real
# database (582 titles / 214 abstracts): `fails`, `negative`, `worse` and
# `not improve` scored 0 everywhere, and `degradation` scored 100% of abstracts
# as the field's own topic word — listing them would suggest coverage that does
# not exist. `limitation` is also excluded: 28% of abstracts, mostly
# "limitations of existing methods".
NEGATIVE_PHRASES = ("fail to", "fails to", "does not", "cannot", "limited by")


def identity_parts(identity_key: str | None) -> list[str]:
    return (identity_key or "").split(_SEGMENT_SPLIT)


def is_usable_subject(value: str | None) -> bool:
    """A subject slot is a name only when it is neither empty nor a reference."""
    text = (value or "").strip()
    if not text or text == "None":
        return False
    # `self@<source_version_id>` is a pointer into our own store (claims.py:237),
    # not something a search engine has ever heard of.
    return not text.startswith("self@")


def subject_of(identity_key: str | None) -> str | None:
    parts = identity_parts(identity_key)
    if not parts or not is_usable_subject(parts[0]):
        return None
    return parts[0].strip()


def dataset_of(identity_key: str | None) -> str | None:
    """The first dataset: `dnd,sidd` is a stored set, not a search phrase."""
    parts = identity_parts(identity_key)
    if len(parts) < 3:
        return None
    first = parts[2].split(",")[0].strip()
    return first or None


def clean_subject(value: str | None) -> str | None:
    """Trim a paper title down to something a search engine would accept.

    Titles arrive as `MIRNet: Learning Enriched Features for Real Image
    Restoration`; the part before the colon is the method name, and anything
    past a parenthesis is a venue or a year.
    """
    text = (value or "").strip()
    if not text:
        return None
    text = re.split(r"[:(]", text)[0].strip()
    words = text.split()
    return " ".join(words[:5]) or None


def _looks_like_method(token: str) -> bool:
    """A capitalized, hyphenated or numeric token — the shape method names take.

    Measured on the acceptance run: falling back to the paper title produced
    `"Learning Enriched Features for Real negative ablation"`, which searches
    for a title fragment, not a method. The claim's own sentence names the
    method far more often (`MIRNet obtains 3.27 dB …`), so text beats title.
    """
    if len(token) < 3 or token.lower() in _STOPWORDS or token.lower() in _VERBS or _NUMERIC.match(token):
        return False
    return any(ch.isupper() for ch in token) or "-" in token or "+" in token


def fallback_subject(claim_text: str) -> str | None:
    """The method name as the claim itself spells it, else two content words."""
    tokens = [token.strip("-+") for token in re.split(r"[^A-Za-z0-9\-\+]+", claim_text or "")]
    for token in tokens:
        if _looks_like_method(token):
            return token
    words: list[str] = []
    for token in tokens:
        lowered = token.lower()
        if len(lowered) < 3 or lowered in _VERBS or lowered in _STOPWORDS or _NUMERIC.match(lowered):
            continue
        if lowered not in words:
            words.append(lowered)
        if len(words) == 2:
            break
    return " ".join(words) or None


def counter_queries(
    identity_key: str | None,
    *,
    claim_text: str = "",
    subject_override: str | None = None,
    title_fallback: str | None = None,
    limit: int = 2,
) -> list[str]:
    """≤`limit` counter-queries, each one a literal string you can re-run by hand.

    Order of preference: the identity key's subject, an override the caller
    resolved (method profile), the claim's own wording, and only then the paper
    title — see `_looks_like_method` for why the title is last.
    """
    subject = (
        subject_override
        or subject_of(identity_key)
        or fallback_subject(claim_text)
        or clean_subject(title_fallback)
        or ""
    ).strip()
    if not subject:
        return []
    dataset = dataset_of(identity_key)
    candidates = [
        f"{subject} negative ablation",
        f"{subject} fails on {dataset}" if dataset else f"{subject} limitations",
    ]
    queries: list[str] = []
    for query in candidates:
        if query not in queries:
            queries.append(query)
    return queries[: max(limit, 0)]
