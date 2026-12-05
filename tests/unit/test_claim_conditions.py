"""Conditions describe the experimental setup a claim's number came from."""

from __future__ import annotations

from research_os.research.claims import extract_identity, may_merge
from research_os.research.conditions import extract_condition_map, extract_conditions
from research_os.research.scope import BlockScope


def test_table_row_does_not_invent_a_scale_from_a_params_cell():
    text = "Full model | PSNR-Y 31.11 dB | Params 3.46 M."
    # The prose extractor reads "3.46 M" as a model scale. In a table row that
    # cell is the parameter count of the method, not the experimental setting.
    assert extract_condition_map(text)["scale"] == "3.46m"

    identity = extract_identity(
        text,
        source_version_id="sv-test",
        scope=None,
        quantitative=[],
        from_table=True,
    )
    assert identity.conditions == ()
    assert identity.condition_tiers == {}


def test_backbone_is_extracted():
    assert extract_conditions("We train a Transformer-based model.") == ("backbone=transformer",)
    assert extract_conditions("A CNN backbone is used for comparison.") == ("backbone=cnn",)


def test_degradation_level_is_extracted():
    assert extract_conditions("At noise level 25 the gain is largest.") == ("degradation=25",)
    assert extract_conditions("Images suffer from heavy rain.") == ("degradation=heavy",)


def test_greek_sigma_is_a_degradation_level():
    """`σ=100` is the noise level, not an inherited section value.

    The old regex only matched the ASCII word `sigma`; after `\\sigma` was
    normalised to `σ`, the sentence condition disappeared and the section's
    older `degradation=60` leaked in.
    """
    assert extract_conditions("At σ=100, MLMIR achieves 21.58 dB PSNR.") == (
        "degradation=100",
    )
    assert extract_conditions("At \\sigma=25, the gain is 0.4 dB.") == (
        "degradation=25",
    )


def test_baseline_is_extracted():
    assert extract_conditions("Compared with MPRNet, the gain is 0.4 dB.") == ("baseline=mprnet",)


def test_training_protocol_is_extracted():
    assert extract_conditions("All models are trained from scratch.") == ("training=from-scratch",)


def test_multiple_kinds_are_sorted_and_deduplicated():
    text = "The Transformer model trained from scratch is compared with MPRNet."
    assert extract_conditions(text) == (
        "backbone=transformer",
        "baseline=mprnet",
        "training=from-scratch",
    )


def test_no_condition_means_empty_not_a_default():
    assert extract_conditions("Our method improves PSNR by 0.42 dB.") == ()


def test_conditions_carry_their_provenance():
    """Sentence-level conditions are stated by the sentence itself. That is the
    strongest tier, and the only one that can later support a contradiction:
    an inherited condition says "someone in this section said so", not "this
    claim used it"."""
    identity = extract_identity(
        "We train a Transformer backbone and improve PSNR on SIDD.",
        source_version_id="sv_1",
        scope=None,
        quantitative=[],
    )

    assert identity.conditions == ("backbone=transformer",)
    assert identity.condition_tiers == {"backbone": "sentence"}


def test_inherited_conditions_are_tagged_with_where_they_came_from():
    scope = BlockScope(
        task="denoising",
        datasets=frozenset({"SIDD"}),
        conditions={"backbone": "transformer"},
        condition_tiers={"backbone": "section-first-mention"},
    )

    identity = extract_identity(
        "The gain reaches 0.42 dB on SIDD.",
        source_version_id="sv_1",
        scope=scope,
        quantitative=[],
    )

    assert identity.conditions == ("backbone=transformer",)
    assert identity.condition_tiers == {"backbone": "section-first-mention"}


def test_no_conditions_means_no_provenance():
    identity = extract_identity(
        "Our method improves PSNR by 0.42 dB on SIDD.",
        source_version_id="sv_1",
        scope=None,
        quantitative=[],
    )

    assert identity.conditions == ()
    assert identity.condition_tiers == {}


def test_condition_map_is_the_primitive_and_the_tuple_is_derived():
    """`extract_conditions` keeps its tuple contract for every existing caller;
    the map is what per-kind provenance needs (S4)."""
    assert extract_condition_map("A Transformer trained from scratch.") == {
        "backbone": "transformer",
        "training": "from-scratch",
    }
    # Sorted by kind: `backbone` before `training`, deterministically.
    assert extract_conditions("A Transformer trained from scratch.") == (
        "backbone=transformer",
        "training=from-scratch",
    )
    # 设计 §8.1 / §9 / 交接 §9.4：值里的 ';' 会被 ";".join 撕成幽灵条件，
    # '|' 会把 identity_key 撕成第 8 段。两类必须拦在抽取器出口。
    # 实跑后果：值 "protocol=5-shot;x=y" → _conditions(claim) 解析成
    #   ('protocol=5-shot', 'x=y', 'scale=7b')，凭空多一个 kind；
    #   值 "protocol=zero|shot" → key.split("|") 得 8 段（应为 7）。
    for text in (
        "A Transformer trained from scratch.",
        "We train a 7B model.",
        "Experiments run on 8×A100 GPUs.",
        "We evaluate zero-shot.",
        "Reported under the 5-shot setting.",
        "It improves PSNR by 0.42 dB.",
        "At noise level 25 the gain is largest.",
        "Compared with MPRNet, the gain is 0.4 dB.",
    ):
        assert all(
            ";" not in value and "|" not in value
            for value in extract_condition_map(text).values()
        ), text


def test_model_scale_is_a_condition():
    """P4's seven dimensions include model scale (plan §16); it had no home."""
    assert extract_condition_map("We train a 7B model.") == {"scale": "7b"}
    assert extract_condition_map("Experiments run on 8×A100 GPUs.") == {"scale": "8xa100"}


def test_evaluation_protocol_is_a_condition():
    assert extract_condition_map("We evaluate zero-shot.") == {"protocol": "zero-shot"}
    assert extract_condition_map("Reported under the 5-shot setting.") == {"protocol": "5-shot"}

    # 设计 §9 / 交接 §9 起手第 3 条「必带对照测试」：仅在这两维不同的两句
    # → may_merge() == False（「字段有值」不算通过）。原计划把这条漏了，
    # 并入本用例，不新增用例数（累计数仍 +4）。
    a = extract_identity(
        "Our method improves PSNR on SIDD under zero-shot evaluation.",
        source_version_id="sv", scope=None, quantitative=[],
    )
    b = extract_identity(
        "Our method improves PSNR on SIDD under 5-shot evaluation.",
        source_version_id="sv", scope=None, quantitative=[],
    )
    c = extract_identity(
        "We train a 7B model and improve PSNR on SIDD.",
        source_version_id="sv", scope=None, quantitative=[],
    )
    d = extract_identity(
        "We train a 70B model and improve PSNR on SIDD.",
        source_version_id="sv", scope=None, quantitative=[],
    )
    assert a.conditions == ("protocol=zero-shot",)
    assert b.conditions == ("protocol=5-shot",)
    assert c.conditions == ("scale=7b",)
    assert d.conditions == ("scale=70b",)
    assert not may_merge(a, b) and not may_merge(c, d)
    assert may_merge(a, a)  # 对照：同设置仍能合并，不是「一律不合并」的假通过


def test_a_metric_is_not_a_protocol_and_a_unit_is_not_a_scale():
    """Same boundary as S2's MethodSetup (design §6.3): "success rate" is a metric
    and a dB value is a unit; reading either as a condition would let two claims
    look like they share a setup."""
    assert extract_condition_map("It improves PSNR by 0.42 dB.") == {}
    assert extract_condition_map("It reaches a 70% success rate.") == {}


def test_a_sentence_stating_one_kind_keeps_the_inherited_others():
    """The core of design §8.2: "ours reaches 70% with 5-shot" states a protocol
    and nothing else, so the section's backbone and training must survive, each
    with its own tier."""
    scope = BlockScope(
        task="denoising",
        datasets=frozenset({"SIDD"}),
        inherited_from={"conditions": "section-first-mention"},
        conditions={"backbone": "transformer", "training": "from-scratch"},
        condition_tiers={"backbone": "section-first-mention", "training": "section-first-mention"},
    )
    identity = extract_identity(
        "Our method reaches 70% with 5-shot on SIDD.",
        source_version_id="sv_1", scope=scope, quantitative=[],
    )

    assert identity.conditions == ("backbone=transformer", "protocol=5-shot", "training=from-scratch")
    assert identity.condition_tiers == {
        "protocol": "sentence",
        "backbone": "section-first-mention",
        "training": "section-first-mention",
    }


def test_a_sentence_kind_overrides_the_inherited_value_for_that_kind_only():
    scope = BlockScope(
        conditions={"backbone": "cnn"},
        condition_tiers={"backbone": "section-first-mention"},
    )
    identity = extract_identity(
        "The Transformer backbone improves PSNR on SIDD.",
        source_version_id="sv_1", scope=scope, quantitative=[],
    )

    assert identity.conditions == ("backbone=transformer",)
    assert identity.condition_tiers == {"backbone": "sentence"}


def test_baseline_skips_article_qualifiers_and_generic_noun():
    """'over the previous best model, IDR [65]' names IDR as the baseline. The
    old pattern required the capitalised name right after 'over', so the
    baseline stayed missing and the claim inherited the section's baseline,
    hiding that two sentences compare against different methods (CP-15)."""
    assert extract_condition_map(
        "with improvements of 2.58 dB over the previous best model, IDR [65]."
    )["baseline"] == "idr"
    assert extract_condition_map("over AirNet [27] and PromptIR [37]")["baseline"] == "airnet"
    assert extract_condition_map("compared with the SOTA method, PromptIR")["baseline"] == "promptir"
    # a generic noun with no name after it is still not a baseline
    assert "baseline" not in extract_condition_map("compared with the baseline")


def test_ablation_arm_is_extracted_from_switch_to():
    """'when we switch to the Gaussian filter of size 5x5' names one ablation arm.
    The doubled LaTeX token is collapsed so the value is stable."""
    found = extract_condition_map(
        "Similarly, when we switch to the Gaussian filter of size 5×5{5\\times 5}, "
        "the model achieves only 30.22 dB PSNR."
    )
    assert found["arm"] == "gaussian filter of size 5×5"


def test_method_prose_contrast_is_not_an_arm():
    """'rather than' / 'instead of' are mostly method description, not a
    result-bearing ablation arm; treating them as arms would over-fire."""
    assert "arm" not in extract_condition_map(
        "We use frequency mining rather than direct regression."
    )
    assert "arm" not in extract_condition_map(
        "Instead of contrast we use brightness for improved noise cancellation."
    )

def test_an_average_over_tasks_is_tagged_as_an_aggregate():
    """An average over tasks/settings is not a benchmark. Without the tag the
    claim looks like one whose dataset could not be extracted, and the pair is
    dropped as "missing dataset" with no explanation for the reader."""
    assert extract_condition_map(
        "When averaged across various restoration tasks and settings, our AdaIR "
        "obtains 0.63 dB PSNR gain over PromptIR."
    )["aggregate"] == "mean"
    assert extract_condition_map(
        "Notably, our model improves the average PSNR by 1.52 dB over AirNet."
    )["aggregate"] == "mean"
    assert extract_condition_map("On average, we gain 0.4 dB.")["aggregate"] == "mean"


def test_average_pooling_is_not_an_aggregate_scope():
    """'average pooling' is a layer, not an average over benchmarks; the pattern
    must not tag every sentence that mentions it."""
    assert "aggregate" not in extract_condition_map(
        "We use average pooling to obtain the low-frequency features."
    )
    assert "aggregate" not in extract_condition_map(
        "The dataset contains an average of 800 images per class."
    )
