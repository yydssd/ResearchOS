from research_os.domain.enums import EvidenceType
from research_os.domain.models import Evidence, QuantitativeEvidence
from research_os.reporting.memo import RunGraph, render_memo


def _evidence(evidence_id: str, text: str) -> Evidence:
    return Evidence(
        id=evidence_id,
        source_version_id="sv-test",
        evidence_type=EvidenceType.TABLE,
        text=text,
        section="Experiments",
        page_label="html",
        table="Table 1",
    )


def _fact(evidence_id: str, row: str, column: str, value: float, unit: str, **kwargs) -> QuantitativeEvidence:
    return QuantitativeEvidence(
        evidence_id=evidence_id,
        dataset=None,
        metric=column,
        method=row,
        value=value,
        unit=unit,
        table="Table 1",
        row=row,
        column=column,
        row_index=kwargs.get("row_index", 0),
        col_index=kwargs.get("col_index", 1),
        marker=kwargs.get("marker"),
        footnote=kwargs.get("footnote"),
    )


def _graph(facts: list[QuantitativeEvidence], gaps: list[dict] | None = None) -> RunGraph:
    quantitative: dict[str, list[QuantitativeEvidence]] = {}
    for fact in facts:
        quantitative.setdefault(fact.evidence_id, []).append(fact)
    return RunGraph(
        run_id="run-test",
        question_text="Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?",
        sources=[],
        evidence=[],
        claims=[],
        quantitative=quantitative,
        table_gaps=gaps or [],
    )


def test_brief_prints_the_same_table_answer_as_the_memo():
    """The readable brief, not just the audit memo, must answer a table question."""
    from research_os.reporting.briefing import Briefing, render_briefing

    facts = [
        _fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms"),
        _fact("e-adair", "AdaIR†", "Runtime", 58.64, "ms", marker="†", footnote="From [18]."),
    ]
    graph = _graph(facts)
    brief = Briefing(
        run_id="run-test",
        question_text=graph.question_text,
        findings=(),
        source_count=1,
        claim_count=0,
        supported_count=0,
        unsupported_count=0,
        evidence_count=0,
        scope_text="local source",
    )

    text = render_briefing(brief, graph=graph)

    assert "# Table Answer" in text
    assert "FReSH-IR 11.42 ms vs AdaIR† 58.64 ms" in text


def test_brief_omits_table_answer_when_no_table_was_parsed():
    from research_os.reporting.briefing import Briefing, render_briefing

    brief = Briefing(
        run_id="run-test",
        question_text="q",
        findings=(),
        source_count=1,
        claim_count=0,
        supported_count=0,
        unsupported_count=0,
        evidence_count=0,
        scope_text="local source",
    )

    assert "# Table Answer" not in render_briefing(brief, graph=_graph([]))


def test_brief_shows_table_answer_for_a_generic_better_than_question():
    from research_os.reporting.briefing import Briefing, render_briefing

    facts = [
        _fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms"),
        _fact("e-adair", "AdaIR†", "Runtime", 58.64, "ms"),
    ]
    graph = _graph(facts)
    graph.question_text = "Is FReSH-IR better than AdaIR?"
    brief = Briefing(
        run_id="run-test",
        question_text=graph.question_text,
        findings=(),
        source_count=1,
        claim_count=0,
        supported_count=0,
        unsupported_count=0,
        evidence_count=0,
        scope_text="local source",
    )

    assert "# Table Answer" in render_briefing(brief, graph=graph)


def test_brief_omits_table_answer_when_question_names_no_metric():
    """A table-heavy paper should not push an unasked comparison into the brief."""
    from research_os.reporting.briefing import Briefing, render_briefing

    facts = [
        _fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms"),
        _fact("e-adair", "AdaIR†", "Runtime", 58.64, "ms"),
    ]
    graph = _graph(facts)
    graph.question_text = "What method does the paper propose?"
    brief = Briefing(
        run_id="run-test",
        question_text=graph.question_text,
        findings=(),
        source_count=1,
        claim_count=0,
        supported_count=0,
        unsupported_count=0,
        evidence_count=0,
        scope_text="local source",
    )

    assert "# Table Answer" not in render_briefing(brief, graph=graph)


def test_memo_omits_table_answer_for_a_method_question_but_keeps_the_rows():
    facts = [
        _fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms"),
        _fact("e-adair", "AdaIR†", "Runtime", 58.64, "ms"),
    ]
    graph = _graph(facts)
    graph.question_text = "What method does the paper propose?"

    memo = render_memo(graph)

    assert "# Table Answer" not in memo
    assert "# Table Evidence" in memo
    assert "11.42" in memo


def test_table_answer_lines_cite_the_two_rows_they_compared():
    facts = [
        _fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms"),
        _fact("e-adair", "AdaIR†", "Runtime", 58.64, "ms"),
    ]

    memo = render_memo(_graph(facts))

    assert "`e-fresh`, `e-adair`" in memo


def test_table_answer_states_the_tradeoff_and_the_footnote():
    fresh = _evidence("e-fresh", "FReSH-IR | Runtime 11.42 ms | PSNR-Y 31.11 dB.")
    adair = _evidence("e-adair", "AdaIR† | Runtime 58.64 ms | PSNR-Y 31.58 dB.")
    facts = [
        _fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms", row_index=0, col_index=1),
        _fact("e-fresh", "FReSH-IR", "PSNR-Y", 31.11, "dB", row_index=0, col_index=2),
        _fact(
            "e-adair",
            "AdaIR†",
            "Runtime",
            58.64,
            "ms",
            row_index=1,
            col_index=1,
            marker="†",
            footnote="Data from [18], not a run under our setup.",
        ),
        _fact(
            "e-adair",
            "AdaIR†",
            "PSNR-Y",
            31.58,
            "dB",
            row_index=1,
            col_index=2,
            marker="†",
            footnote="Data from [18], not a run under our setup.",
        ),
    ]
    graph = _graph(facts)
    memo = render_memo(graph)

    assert "# Table Answer" in memo
    assert "FReSH-IR 11.42 ms vs AdaIR† 58.64 ms" in memo
    assert "AdaIR† 31.58 dB vs FReSH-IR 31.11 dB" in memo
    assert "联合比较不成立" in memo
    assert "Data from [18]" in memo
    assert "# Table Evidence" in memo
    assert "| Table 1 | AdaIR† | Runtime | — | 58.64 ms | † |" in memo


def test_one_row_is_insufficient_not_a_winner():
    facts = [_fact("e-fresh", "FReSH-IR", "Runtime", 11.42, "ms")]
    memo = render_memo(_graph(facts))
    assert "不足以判断" in memo
    assert "FReSH-IR 在 1 项领先" not in memo


def test_unparseable_table_says_what_is_missing():
    memo = render_memo(_graph([], gaps=[{"table": "Table 1", "notes": ["no numeric cell"]}]))
    assert "不足以判断" in memo
    assert "Table 1" in memo
    assert "no numeric cell" in memo


def test_same_metric_family_is_not_reported_missing():
    """PSNR-Y was compared; single-method PSNR rows elsewhere do not make the
    question's PSNR request unanswered."""
    facts = [
        _fact("e-fresh", "FReSH-IR", "PSNR-Y", 31.11, "dB"),
        _fact("e-adair", "AdaIR†", "PSNR-Y", 31.58, "dB"),
    ]
    for index in range(3):
        facts.append(
            _fact(f"e-other-{index}", f"Other-{index}", "PSNR", 25.0 + index, "dB").model_copy(
                update={"table": f"Table {index + 2}"}
            )
        )
    memo = render_memo(_graph(facts))

    assert "PSNR-Y" in memo
    assert "问题中的 PSNR 没有" not in memo


def test_a_metric_the_question_asked_for_and_no_table_compares_is_listed_once():
    facts = [
        _fact("e-fresh", "FReSH-IR", "PSNR-Y", 31.11, "dB"),
        _fact("e-adair", "AdaIR†", "PSNR-Y", 31.58, "dB"),
        _fact("e-fresh-ssim", "FReSH-IR", "SSIM", 0.871, ""),
    ]
    graph = _graph(facts)
    graph.question_text = "Does FReSH-IR beat AdaIR on average PSNR-Y and SSIM?"

    memo = render_memo(graph)

    assert memo.count("问题中的 SSIM 没有") == 1
    assert "问题中的 PSNR 没有" not in memo


def test_values_from_different_datasets_are_not_compared():
    """A dataset-columned table can put one method on Snow100K and the other on
    Average. Same table + same metric is not the same condition."""
    facts = [
        _fact("e-fresh", "FReSH-IR", "PSNR-Y", 31.11, "dB", col_index=1).model_copy(
            update={"dataset": "Snow100K"}
        ),
        _fact("e-adair", "AdaIR†", "PSNR-Y", 31.58, "dB", col_index=2).model_copy(
            update={"dataset": "Average"}
        ),
    ]
    memo = render_memo(_graph(facts))

    assert "不同数据集" in memo
    assert "在 1 项领先" not in memo
    assert "联合比较不成立" not in memo



_JOINT_QUESTION = "Does Net-A reduce parameters vs Net-B while keeping PSNR competitive?"


def _joint_graph() -> RunGraph:
    facts = [
        _fact("joint-a", "Net-A", "Params", 2.1, "M", row_index=0, col_index=1),
        _fact("joint-a", "Net-A", "PSNR", 31.6, "dB", row_index=0, col_index=2).model_copy(
            update={"dataset": "SIDD"}
        ),
        _fact("joint-b", "Net-B", "Params", 3.8, "M", row_index=1, col_index=1),
        _fact("joint-b", "Net-B", "PSNR", 31.5, "dB", row_index=1, col_index=2).model_copy(
            update={"dataset": "SIDD"}
        ),
    ]
    graph = _graph(facts)
    graph.question_text = _JOINT_QUESTION
    from research_os.domain.enums import SourceType
    from research_os.domain.models import SourceVersion

    graph.sources = [SourceVersion(id="sv-test", work_id="work-test", title="Test benchmark", source_type=SourceType.HTML, verified=True)]
    graph.evidence = [
        _evidence(eid, row).model_copy(
            update={"chunk_id": "table-chunk", "char_start": start, "char_end": start + len(row)}
        )
        for eid, row, start in [("joint-a", "Net-A | 2.1 | 31.6", 10), ("joint-b", "Net-B | 3.8 | 31.5", 34)]
    ]
    return graph


def test_joint_answer_is_in_executive_conclusion_with_exact_evidence():
    from research_os.reporting.briefing import Briefing, render_briefing

    graph = _joint_graph()
    brief = Briefing(
        run_id=graph.run_id, question_text=graph.question_text, findings=(),
        source_count=1, claim_count=0, supported_count=0, unsupported_count=0,
        evidence_count=2, scope_text="local source",
    )
    for text in (render_memo(graph), render_briefing(brief, graph=graph)):
        conclusion = text.split("# Executive Conclusion", 1)[1].split("# ", 1)[0]
        assert "Net-A 2.1 M / 31.6 dB vs Net-B 3.8 M / 31.5 dB" in conclusion
        assert "without a lower PSNR" in conclusion
        assert "joint-a" in conclusion and "joint-b" in conclusion
        assert "does not establish an all-in-one advantage in general" in conclusion


def test_joint_question_does_not_substitute_an_unrequested_pair_or_single_metric():
    from research_os.reporting.briefing import Briefing, render_briefing

    graph = _joint_graph()
    graph.question_text = "Do all-in-one image restoration models reduce parameters while keeping PSNR competitive?"
    graph.quantitative = {eid: [items[1]] for eid, items in graph.quantitative.items()}
    brief = Briefing(
        run_id=graph.run_id, question_text=graph.question_text, findings=(),
        source_count=1, claim_count=0, supported_count=0, unsupported_count=0,
        evidence_count=2, scope_text="local source",
    )
    for text in (render_memo(graph), render_briefing(brief, graph=graph)):
        assert "Insufficient evidence" in text and "lack parameter counts" in text
        assert "# Table Answer" not in text


def test_joint_answer_sidecar_reports_evidence_without_inventing_claim_links():
    from research_os.reporting.memo import collect_conclusion_basis

    sentences = collect_conclusion_basis(_joint_graph())["sentences"]
    [row] = [sentence for sentence in sentences if sentence.get("basis") == "quantitative_table"]
    assert row["evidence_ids"] == ["joint-a", "joint-b"]
    assert row["claim_ids"] == []
    assert sum("Net-A 2.1 M" in sentence["text"] for sentence in sentences) == 1


def test_joint_answer_never_joins_same_table_label_across_chunks():
    graph = _joint_graph()
    graph.evidence[1] = graph.evidence[1].model_copy(update={"chunk_id": "other-table-chunk"})
    text = render_memo(graph)
    assert "No traceable pair" in text
    assert "without a lower PSNR" not in text


def test_joint_comparison_refuses_unverifiable_or_qualified_rows():
    for change in ({"source_version_id": "unrelated"}, {"char_start": None}, {"page_label": "p.5"}):
        graph = _joint_graph()
        graph.evidence[1] = graph.evidence[1].model_copy(update=change)
        assert "No traceable pair" in render_memo(graph)
    graph = _joint_graph()
    graph.quantitative["joint-b"][1] = graph.quantitative["joint-b"][1].model_copy(update={"marker": "†"})
    assert "No traceable pair" in render_memo(graph)


def test_joint_answer_never_joins_protocol_dataset_channel_or_column():
    for change in (
        {"dataset": "DND"}, {"protocol": "zero-shot"}, {"metric": "PSNR-Y"}, {"col_index": 3},
    ):
        graph = _joint_graph()
        graph.quantitative["joint-b"][1] = graph.quantitative["joint-b"][1].model_copy(update=change)
        assert "No traceable pair" in render_memo(graph)


def test_joint_answer_does_not_assume_a_psnr_loss_is_competitive():
    graph = _joint_graph()
    graph.quantitative["joint-a"][1] = graph.quantitative["joint-a"][1].model_copy(update={"value": 31.49})
    assert "requires an explicit tolerance" in render_memo(graph)


def test_joint_result_does_not_generalize_an_unnamed_pair_and_keywords_are_not_findings():
    from research_os.reporting.artifacts import ClaimKind, classify_claim

    graph = _joint_graph()
    graph.question_text = "Do all-in-one models reduce params while maintaining PSNR?"
    assert "Insufficient evidence for a class-wide conclusion" in render_memo(graph)
    assert classify_claim("Keywords: all-in-one · parameter efficient 1 Introduction ...") == ClaimKind.FRONT_MATTER


def test_ambiguous_same_dataset_noise_columns_do_not_pick_first_score():
    from research_os.reporting.memo import render_table_answer

    rows = [
        _fact(eid, name, "PSNR", val, "dB", col_index=col).model_copy(update={"dataset": "BSD68"})
        for eid, name, val, col in (
            ("a", "FReSH-IR", 33.3, 1), ("a", "FReSH-IR", 28.2, 3),
            ("b", "AdaIR", 33.1, 1), ("b", "AdaIR", 28.5, 3),
        )
    ]
    graph = _graph(rows)
    graph.question_text = "Compare FReSH-IR and AdaIR PSNR on BSD68 at sigma=50"
    result = "\n".join(render_table_answer(graph))
    assert "no verified values at the requested noise level" in result
    assert "33.3 dB vs" not in result and "28.5 dB vs" not in result


def test_same_dataset_but_different_physical_columns_are_not_compared():
    from research_os.reporting.memo import render_table_answer

    facts = [
        _fact("a", "FReSH-IR", "PSNR", 33.3, "dB", col_index=1),
        _fact("b", "AdaIR", "PSNR", 28.5, "dB", col_index=3),
    ]
    graph = _graph([f.model_copy(update={"dataset": "BSD68"}) for f in facts])
    graph.question_text = "Compare FReSH-IR and AdaIR PSNR on BSD68"
    result = "\n".join(render_table_answer(graph))
    assert "not uniquely aligned" in result and "33.3 dB vs" not in result


def test_same_table_label_in_two_sources_is_not_one_comparison():
    from research_os.reporting.memo import render_table_answer

    graph = _graph([
        _fact("a", "FReSH-IR", "PSNR", 33.3, "dB"),
        _fact("b", "AdaIR", "PSNR", 28.5, "dB"),
    ])
    graph.evidence = [_evidence("a", "Row A"), _evidence("b", "Row B").model_copy(
        update={"source_version_id": "different-source"}
    )]
    graph.question_text = "Compare FReSH-IR and AdaIR PSNR"
    result = "\n".join(render_table_answer(graph))
    assert "not uniquely aligned" in result and "33.3 dB vs" not in result


def test_table_answer_never_assigns_a_winner_on_reported_equal_values():
    facts = [
        _fact("tie-a", "Net-A", "PSNR", 24.71, "dB"),
        _fact("tie-b", "Net-B", "PSNR", 24.71, "dB"),
    ]
    graph = _graph(facts)
    graph.question_text = "Compare Net-A and Net-B on PSNR"
    answer = render_memo(graph).split("# Table Answer", 1)[1].split("#", 1)[0]

    assert "Net-A 24.71 dB vs Net-B 24.71 dB" in answer
    assert "按原表报告精度持平" in answer
    assert "`tie-a`, `tie-b`" in answer
    assert "领先" not in answer and "更高 0" not in answer


def test_table_answer_reports_mixed_wins_and_ties_separately():
    facts = [
        _fact("tie-a", "Net-A", "PSNR", 24.71, "dB"),
        _fact("tie-b", "Net-B", "PSNR", 24.71, "dB"),
        _fact("tie-a", "Net-A", "SSIM", 0.82, "", col_index=2),
        _fact("tie-b", "Net-B", "SSIM", 0.81, "", col_index=2),
    ]
    graph = _graph(facts)
    graph.question_text = "Compare Net-A and Net-B on PSNR and SSIM"
    answer = render_memo(graph).split("# Table Answer", 1)[1].split("#", 1)[0]

    assert "Net-A 在 1 项领先，有 1 项按原表报告精度持平" in answer
    assert "所有可比指标上领先" not in answer


def test_unscoped_comparison_does_not_pick_one_of_two_realblur_protocol_rows():
    from research_os.reporting.memo import render_table_answer

    rows = [
        _fact("gopro", "Net-A", "PSNR", 35.99, "dB", row_index=0),
        _fact("realblur", "Net-A", "PSNR", 39.31, "dB", row_index=1,
              marker="‡", footnote="Training and testing on RealBlur data."),
        _fact("reference", "Net-B", "PSNR", 36.10, "dB", row_index=2),
    ]
    graph = _graph([f.model_copy(update={"dataset": "RealBlur-R"}) for f in rows])
    graph.evidence = [_evidence(f.evidence_id, f.row or "") for f in rows]
    graph.question_text = "Compare Net-A and Net-B PSNR on RealBlur-R"
    answer = "\n".join(render_table_answer(graph))

    assert "experiment row" in answer and "not uniquely aligned" in answer
    assert "35.99" not in answer and "39.31" not in answer
    memo = render_memo(graph)
    assert "| 35.99 dB |" in memo and "| 39.31 dB |" in memo
    assert "Training and testing on RealBlur data." in memo


def test_duplicated_anchor_method_blocks_cross_setting_comparison_of_other_methods():
    from research_os.reporting.memo import render_table_answer

    rows = [
        _fact("control-a", "Anchor", "PSNR", 34.6, "dB", row_index=0),
        _fact("control-b", "Anchor", "PSNR", 39.0, "dB", row_index=1,
              marker="‡", footnote="Training and testing on RealBlur data."),
        _fact("gopro", "Net-A", "PSNR", 35.99, "dB", row_index=2),
        _fact("realblur", "Net-B", "PSNR", 39.31, "dB", row_index=3,
              marker="‡", footnote="Training and testing on RealBlur data."),
        _fact("same-setting", "Net-C", "PSNR", 38.65, "dB", row_index=4,
              marker="‡", footnote="Training and testing on RealBlur data."),
    ]
    graph = _graph([f.model_copy(update={"dataset": "RealBlur-R"}) for f in rows])
    graph.evidence = [_evidence(f.evidence_id, f.row or "") for f in rows]
    graph.question_text = "Compare Net-A and Net-B PSNR on RealBlur-R"
    answer = "\n".join(render_table_answer(graph))
    assert "different marked experiment settings" in answer
    assert "35.99" not in answer and "39.31" not in answer

    graph.question_text = "Compare Net-B and Net-C PSNR on RealBlur-R"
    answer = "\n".join(render_table_answer(graph))
    assert "Net-B 39.31 dB vs Net-C 38.65 dB" in answer


def test_named_plus_variant_is_not_replaced_with_the_base_model():
    from research_os.reporting.memo import render_table_answer

    graph = _graph([
        _fact("base", "FFDNet", "PSNR", 22, "dB"),
        _fact("plus", "FFDNet+", "PSNR", 33, "dB"),
        _fact("other", "RIDNet", "PSNR", 32, "dB"),
    ])
    graph.question_text = "Compare FFDNet+ and RIDNet PSNR"
    answer = "\n".join(render_table_answer(graph))
    assert "FFDNet+ 33 dB vs RIDNet 32 dB" in answer
    assert "22 dB" not in answer
