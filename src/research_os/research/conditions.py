"""Experimental conditions attached to a claim (P5 spec §4.2).

Three properties matter and are easy to get wrong:

- One value per kind. A claim that mentions two backbones does not have a
  backbone; taking the first keeps the field comparable instead of inventing a
  union that matches nothing.
- No defaults. A missing condition stays missing - the P5 cascade treats an
  absent condition as "cannot confirm the setup", never as "same setup".
- Values are normalised to lower case so `Transformer` and `transformer` agree.
"""

from __future__ import annotations

import re

_BACKBONE = re.compile(
    r"\b(transformer|cnn|convolutional|convnet|mamba|u-?net|diffusion)s?\b", re.IGNORECASE
)
_DEGRADATION = re.compile(
    r"\b(?:noise level|level)\s*(\d+)"          # noise level 25 / level 3
    r"|(?:\\?sigma|σ)\s*=?\s*(\d+)"              # sigma=25 / σ=25 / \sigma=25
    r"|\b(heavy|light|dense|thick|severe|mild|moderate)\b",
    re.IGNORECASE,
)
_BASELINE = re.compile(
    # The connector is case-insensitive because "Compared with MPRNet" opens a
    # sentence; the captured name must stay capitalised so that "compared with
    # the baseline" is not read as a method called "the".
    # Papers also write "over the previous best model, IDR [65]": an article,
    # qualifiers and a generic noun may sit between the connector and the name.
    # Without skipping them the baseline stayed missing and the claim inherited
    # the section's baseline, hiding that two sentences compare against
    # different methods.
    r"\b(?i:compared (?:with|to)|over)\s+"
    r"(?i:(?:the|a|an)\s+)?"
    r"(?i:(?:previous|prior|best|strongest|latest|state-of-the-art|sota)\s+)*"
    r"(?i:(?:model|method|approach|network|baseline|technique)s?,?\s+)?"
    r"([A-Z][A-Za-z0-9\-]{2,})\b"
)
_TRAINING = re.compile(
    r"\b(from\s+scratch|pre-?train(?:ed|ing)?|fine-?tun(?:ed|ing)?)\b", re.IGNORECASE
)


# Two new kinds for P4's last two dimensions (design §8.1). Both vocabularies are
# closed and both are reused verbatim from the S2 patterns, so a value that enters
# `conditions` here is the same string a `MethodSetup` would carry - one
# vocabulary, two readers.
_SCALE_PARAMS = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([BM])\b")
_SCALE_GPU = re.compile(r"(\d+)\s?[×x]\s?(A100|H100|V100|GPU|TPU)\b", re.IGNORECASE)
_PROTOCOL = re.compile(r"\b(zero-?shot|few-?shot|\d+-shot|pass@\d+)\b", re.IGNORECASE)

# An ablation arm: the sentence explicitly switches the setup to a named
# alternative ("when we switch to the Gaussian filter of size 5x5"). This is a
# sentence-local condition, never a section default - one arm of an ablation
# must not become the setup every other sentence in the section inherits.
# Deliberately narrow: "rather than" / "instead of" are mostly method prose, not
# result-bearing arms, and would over-fire (41 corpus hits vs 2 for "switch to").
_ARM = re.compile(
    r"\bswitch(?:es|ed|ing)?\s+to\s+(?:using\s+|the\s+)?(?P<arm>[^,.;()]+)",
    re.IGNORECASE,
)


def _arm(text: str) -> str | None:
    match = _ARM.search(text)
    if match is None:
        return None
    value = match.group("arm")
    value = value.replace("\\times", "×").replace("{", "").replace("}", "")
    value = re.sub(r"\\[a-zA-Z]+", " ", value)
    # HTML/MathML renders "5×5{5\times 5}" as a doubled token; collapse it so the
    # arm value is stable ("gaussian filter of size 5×5", not "5×55×5").
    value = re.sub(r"\s*×\s*", "×", value)
    value = re.sub(r"(?P<num>\d+\.\d+)(?P=num)", r"\g<num>", value)
    value = re.sub(r"(?P<tok>\d+×\d+)(?P=tok)", r"\g<tok>", value)
    value = re.sub(r"\s+", " ", value).strip().lower()
    return value[:48] or None


# An average over several tasks/settings ("averaged across various restoration
# tasks and settings", "improves the average PSNR by 0.14 dB") has no single
# benchmark behind it. Without this tag it is indistinguishable from a sentence
# whose dataset simply could not be extracted, and the pair is dropped as
# "missing dataset" - telling the reader nothing about why the number is not
# in the per-benchmark comparison. The value is a single token because the
# averaging set is not parsed; comparisons against it are a scope difference,
# never a value conflict.
_AGGREGATE = re.compile(
    r"\b(?:averaged?\s+(?:across|over)|averaging\s+(?:across|over)|on\s+average"
    r"|average\s+(?:psnr|ssim|score|performance|improvement|gain))\b",
    re.IGNORECASE,
)


def _aggregate(text: str) -> str | None:
    return "mean" if _AGGREGATE.search(text) else None


def _scale(text: str) -> str | None:
    """First scale mention, normalised the same way `MethodSetup` does it."""
    options: list[tuple[int, str]] = []
    for match in _SCALE_PARAMS.finditer(text):
        options.append((match.start(), f"{match.group(1)}{match.group(2).lower()}"))
    for match in _SCALE_GPU.finditer(text):
        options.append((match.start(), f"{match.group(1)}x{match.group(2).lower()}"))
    return min(options)[1] if options else None


def _protocol(text: str) -> str | None:
    match = _PROTOCOL.search(text)
    if match is None:
        return None
    return re.sub(r"\s+", "-", match.group(1).lower()).replace("zeroshot", "zero-shot").replace(
        "fewshot", "few-shot"
    )


def extract_condition_map(text: str) -> dict[str, str]:
    """The setup this sentence names, one value per kind, no defaults.

    A dict rather than a tuple because S4 needs to know *which kind* came from
    where: `conditions_from` used to describe the whole tuple, so one new
    high-frequency pattern would overwrite everything the section had established
    (design §8.2). Kinds are always the same six; a missing kind is absent, never
    defaulted.
    """
    found: dict[str, str] = {}

    match = _BACKBONE.search(text)
    if match:
        found["backbone"] = match.group(1).lower().rstrip("s")

    match = _DEGRADATION.search(text)
    if match:
        found["degradation"] = match.group(1) or match.group(2) or match.group(3).lower()

    match = _BASELINE.search(text)
    if match:
        found["baseline"] = match.group(1).lower()

    match = _TRAINING.search(text)
    if match:
        found["training"] = re.sub(r"\s+", "-", match.group(1).lower())

    scale = _scale(text)
    if scale:
        found["scale"] = scale

    protocol = _protocol(text)
    if protocol:
        found["protocol"] = protocol

    arm = _arm(text)
    if arm:
        found["arm"] = arm

    aggregate = _aggregate(text)
    if aggregate:
        found["aggregate"] = aggregate

    return found


def extract_conditions(text: str) -> tuple[str, ...]:
    """`kind=value` strings, sorted by kind. Kept as the tuple contract every
    existing caller and test relies on; new code should use the map."""
    return tuple(f"{kind}={value}" for kind, value in sorted(extract_condition_map(text).items()))
