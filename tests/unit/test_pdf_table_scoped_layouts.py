import pytest

from research_os.documents.pdf_tables import extract_pdf_tables


def _put(page, x, y, words, *, left=False):
    import pymupdf

    width = pymupdf.get_text_length(words, fontsize=8)
    page.insert_text((x if left else x - width / 2, y + 3), words, fontsize=8)


def _noise_grid(page, *, top=50, number=1, second_dataset="BSD68", missing_sigma=False, merged=True):
    title = f"Table {number}: Benchmark comparison (PSNR)."
    _put(page, 40, top - 17, title, left=True)
    edges = (40, 118, 146, 221, 290)
    for y in (top, top + 30, top + 86):
        page.draw_line((edges[0], y), (edges[-1], y))
    if merged:
        page.draw_line((edges[0], top + 58), (edges[-1], top + 58))
    for x in edges:
        page.draw_line((x, top + 30), (x, top + 86))
    for x, header in zip((79, 132, 183.5, 255.5), ("Dataset", "sigma", "Alpha [7]", "Beta (ours)")):
        _put(page, x, top + 16, header)
    for index, (dataset, delta) in enumerate([("Set12", 0), (second_dataset, 2)]):
        offset = top + 28 * index
        if dataset is not None:
            _put(page, 79, offset + 44, dataset)
        for j, (level, y) in enumerate([(11, offset + 37), (39, offset + 51)]):
            if not (missing_sigma and index == 1 and j == 0):
                _put(page, 132, y, str(level))
            _put(page, 183.5, y, str(30 + delta - j))
            if index or j:
                _put(page, 255.5, y, str(34 + delta - j))


def _train_grid(page, *, description="Comparison of methods trained on the benchmark datasets.",
                second_train="OTS", second_test="SIDD", overlap=False):
    _put(page, 40, 30, f"Table 1: {description}", left=True)
    page.draw_line((40, 49), (413, 49))
    page.draw_line((166, 69), (354, 69))
    page.draw_line((40, 146), (413, 146))
    _put(page, 213, 60, "ITS")
    if second_train:
        _put(page, 260 if overlap else 307, 60, second_train)
    for x, value in [(93, "Methods"), (213, "DND"), (307, second_test)]:
        _put(page, x, 77, value)
    centers = (189.5, 236.5, 283.5, 330.5)
    for x, label in zip(centers, ("PSNR", "SSIM", "PSNR", "SSIM")):
        _put(page, x, 93, label)
    for y, method, values in [(108, "(ours) Alpha", (31.1, .81, 32.2, .82)),
                              (120, "(CVPR'24) Beta [1]", (33.3, .83, 34.4, .84)),
                              (132, "Gamma", (35.5, .85, 36.6, .86))]:
        _put(page, 95, y, method)
        for x, value in zip(centers, values):
            _put(page, x, y, str(value))


def _extract(tmp_path, draw):
    pymupdf = pytest.importorskip("pymupdf")
    pytest.importorskip("pymupdf4llm")
    path = tmp_path / "groups.pdf"
    with pymupdf.open() as doc:
        draw(doc.new_page())
        doc.save(path)
    return [entry.table for entry in extract_pdf_tables(path) if entry.table.rows]


def test_ruled_row_groups_preserve_explicit_sigma_and_empty_metric_slot(tmp_path):
    [table] = _extract(tmp_path, lambda page: _noise_grid(page, missing_sigma=True))
    assert [(c.dataset, c.noise_sigma, c.raw) for c in table.columns] == [
        ("Set12", 11, "Set12 σ=11 PSNR"), ("Set12", 39, "Set12 σ=39 PSNR"), ("BSD68", 39, "BSD68 σ=39 PSNR"),
    ]
    assert [(r.label, [cell.value for cell in r.cells]) for r in table.rows] == [
        ("Alpha", [30, 29, 31]), ("Beta (ours)", [None, 33, 35]),
    ]


def test_duplicate_condition_does_not_erase_an_independent_adjacent_table(tmp_path):
    def draw(page):
        _noise_grid(page, second_dataset="Set12")
        _noise_grid(page, top=190, number=2, second_dataset="Urban100")

    [table] = _extract(tmp_path, draw)
    assert table.label == "Table 2"
    assert {c.dataset for c in table.columns} == {"Set12", "Urban100"}


def _caption_gap_text(page, y, text, *, x=165):
    import pymupdf

    width = pymupdf.get_text_length(text, fontsize=6)
    page.insert_text((x - width / 2, y + 2), text, fontsize=6)


_HIGHLIGHT_NOTE = "The best and second-best scores are marked in bold and underline, respectively."


@pytest.mark.parametrize("with_notes", [False, True])
def test_adjacent_ruled_tables_keep_upper_captions_and_blank_cells(tmp_path, with_notes):
    def draw(page):
        _noise_grid(page, second_dataset="BSD68")
        # The next caption is closer to the first grid's bottom than its own
        # caption is to the first grid's top.
        _noise_grid(page, top=163, number=2, second_dataset="Urban100")
        if with_notes:
            _caption_gap_text(page, 42, _HIGHLIGHT_NOTE.replace("and second-best", "nad second best"))
            _caption_gap_text(page, 155, _HIGHLIGHT_NOTE.replace(" and second-best", ", second best"))

    first, second = _extract(tmp_path, draw)
    assert (first.label, second.label) == ("Table 1", "Table 2")
    assert {c.dataset for c in first.columns} == {"Set12", "BSD68"}
    assert {c.dataset for c in second.columns} == {"Set12", "Urban100"}
    for table in (first, second):
        beta = next(r for r in table.rows if r.label == "Beta (ours)")
        assert [c.value for c in beta.cells] == [None, 33.0, 36.0, 35.0]


@pytest.mark.parametrize("intervening", [
    ("Figure 3: These observations are highlighted in bold.",),
    ("Table 9: These observations are highlighted in bold.",),
    ("The results show a measured 2.3 dB gain for the new method.",),
    (_HIGHLIGHT_NOTE + " See also the comparison.",),
    (_HIGHLIGHT_NOTE, "The winning result gains 2.3 dB."),
])
def test_formatting_exception_does_not_skip_unrelated_content(tmp_path, intervening):
    def draw(page):
        _noise_grid(page)
        for i, text in enumerate(intervening):
            _caption_gap_text(page, 39 + 6 * i, text)

    assert not _extract(tmp_path, draw)


def test_formatting_exception_does_not_crop_a_contiguous_explanation(tmp_path):
    import pymupdf

    def draw(page):
        _noise_grid(page)
        right = 288
        width = pymupdf.get_text_length(_HIGHLIGHT_NOTE, fontsize=6)
        _caption_gap_text(page, 42, _HIGHLIGHT_NOTE, x=right - width / 2)
        page.insert_text((right + 4, 44), "2.3 dB gain.", fontsize=6)

    assert not _extract(tmp_path, draw)


@pytest.mark.parametrize("options, expected", [({"second_dataset": None}, {"Set12"}), ({"merged": False}, set())])
def test_unlabelled_or_unseparated_group_does_not_inherit_a_dataset(tmp_path, options, expected):
    tables = _extract(tmp_path, lambda page: _noise_grid(page, **options))
    assert {c.dataset for table in tables for c in table.columns} == expected


def _horizontal_noise_grid(page, *, top=55, number=1, fragmented=False, stacked=False, missing_method=False,
                           missing_value=False, missing_dataset=False, displaced=False, second="BSD68", caption=None):
    left, right = 46, 398
    centers = (184, 260, 336)
    title = caption or "Benchmark comparison (PSNR)."
    _put(page, left, top - 20, f"Table {number}: {title}", left=True)
    for y in (top, top + 27, top + 66, top + 105):
        pieces = (left, 140, 250, 345, right) if fragmented else (left, right)
        for a, b in zip(pieces, pieces[1:]):
            page.draw_line((a, y), (b, y))
    _put(page, 84, top + 13, "Datasets")
    if stacked:
        _put(page, 131, top + 8, "Noise")
        _put(page, 131, top + 18, "Level")
    else:
        _put(page, 131, top + 13, "sigma")
    for i, (x, name) in enumerate(zip(centers, ("Method-A", "Method-B", "Method-C"))):
        if not (i == 1 and missing_method):
            _put(page, x, top + 13, name)
    for group, dataset in enumerate(("Set12", second)):
        start = top + 39 * group
        if not (group == 1 and missing_dataset):
            _put(page, 84, start + 47, dataset)
        for ri, level in enumerate((17, 39, 62)):
            y = start + 33 + 13 * ri
            _put(page, 131, y, str(level))
            for i, x in enumerate(centers):
                if not group and not ri and i == 1:
                    if missing_value:
                        continue
                    if displaced:
                        x += 28
                _put(page, x, y, f"{28 + group * 3 + i - ri / 10:.2f}")


@pytest.mark.parametrize("fragmented", [False, True])
def test_horizontal_rules_and_repeated_positions_keep_deleted_cell_empty(tmp_path, fragmented):
    [table] = _extract(tmp_path, lambda page: _horizontal_noise_grid(
        page, fragmented=fragmented, stacked=not fragmented, missing_value=True,
    ))
    assert [(c.dataset, c.noise_sigma) for c in table.columns] == [
        (dataset, level) for dataset in ("Set12", "BSD68") for level in (17, 39, 62)
    ]
    assert [[cell.value for cell in row.cells[:2]] for row in table.rows] == [[28, 27.9], [None, 28.9], [30, 29.9]]


def test_horizontal_rules_do_not_give_deleted_method_values_to_neighbors(tmp_path):
    [table] = _extract(tmp_path, lambda page: _horizontal_noise_grid(page, missing_method=True))
    assert [(r.label, r.cells[0].value) for r in table.rows] == [("Method-A", 28), ("Method-C", 30)]


def test_horizontal_rules_do_not_fill_missing_dataset_or_merge_adjacent_grids(tmp_path):
    def draw(page):
        _horizontal_noise_grid(page, missing_dataset=True)
        _horizontal_noise_grid(page, top=209, number=2, second="Urban100")

    first, second = _extract(tmp_path, draw)
    assert (first.label, second.label) == ("Table 1", "Table 2")
    assert {c.dataset for c in first.columns} == {"Set12"}
    assert {c.dataset for c in second.columns} == {"Set12", "Urban100"}


def test_horizontal_rules_require_repeated_geometry_for_a_numeric_slot(tmp_path):
    assert not _extract(tmp_path, lambda page: _horizontal_noise_grid(page, displaced=True))


@pytest.mark.parametrize("caption, unit", [
    ("Average PSNR(dB) results on benchmark datasets.", "dB"),
    ("Average PSNR results on benchmark datasets, with a 2 dB difference.", None),
])
def test_horizontal_grid_uses_a_unit_only_when_the_reported_metric_declares_it(tmp_path, caption, unit):
    [table] = _extract(tmp_path, lambda page: _horizontal_noise_grid(page, caption=caption))
    assert {(c.label, c.unit) for c in table.columns} == {("PSNR", unit)}


def _unruled_noise_grid(page, *, y=42, number=1, second="BSD68", missing_value=False,
                        missing_method=False, schedule="12, 37 and 69", broken_sequence=False, figure=False):
    title = f"Table {number}: Average PSNR(dB) values of multiple methods for noise levels {schedule} on benchmark datasets."
    _put(page, 42, y, title, left=True)
    for i, (x, label) in enumerate(zip((42, 105, 155, 226, 291), ("Dataset", "Noise", "Alpha", "Beta", "Gamma"))):
        if not (missing_method and i == 3):
            _put(page, x, y + 20, label, left=True)
    for group, dataset in enumerate(("Set12", second)):
        for j, sigma in enumerate((12, 37, 69)):
            row = y + 34 + (group * 3 + j) * 13
            if j == 0 and dataset:
                _put(page, 42, row, dataset, left=True)
            _put(page, 105, row, str(82 if broken_sequence and group == 1 and j == 1 else sigma), left=True)
            for k, x in enumerate((155, 226, 291)):
                if not (missing_value and group == j == 0 and k == 1):
                    _put(page, x, row, f"{30 + group * 3 + k - j / 10:.2f}", left=True)
    if figure:
        import pymupdf

        rect = pymupdf.Rect(42, y + 63, 330, y + 70)
        if figure == "vector":
            page.draw_rect(rect, color=(0, 0, 0))
        else:
            pixels = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 3, 3), False)
            pixels.clear_with(240)
            page.insert_image(rect, pixmap=pixels, keep_proportion=False)


def test_unruled_noise_schedule_keeps_deleted_value_in_its_physical_slot(tmp_path):
    [table] = _extract(tmp_path, lambda page: _unruled_noise_grid(page, missing_value=True))
    assert [(c.dataset, c.noise_sigma, c.unit) for c in table.columns] == [
        (dataset, sigma, "dB") for dataset in ("Set12", "BSD68") for sigma in (12, 37, 69)
    ]
    assert [(row.label, [c.value for c in row.cells[:2]]) for row in table.rows] == [
        ("Alpha", [30, 29.9]), ("Beta", [None, 30.9]), ("Gamma", [32, 31.9]),
    ]


def test_unruled_noise_schedule_does_not_reassign_deleted_method(tmp_path):
    [table] = _extract(tmp_path, lambda page: _unruled_noise_grid(page, missing_method=True))
    assert [(r.label, r.cells[0].value) for r in table.rows] == [("Alpha", 30), ("Gamma", 32)]


@pytest.mark.parametrize("options", [{"second": None}, {"broken_sequence": True}, {"figure": True}, {"figure": "vector"}])
def test_unruled_noise_schedule_rejects_unproven_group_membership(tmp_path, options):
    [table] = _extract(tmp_path, lambda page: _unruled_noise_grid(page, **options))
    assert {(c.dataset, c.noise_sigma) for c in table.columns} == {("Set12", 12), ("Set12", 37), ("Set12", 69)}


def test_unruled_noise_schedule_cannot_borrow_the_next_table(tmp_path):
    def draw(page):
        _unruled_noise_grid(page, second=None)
        _unruled_noise_grid(page, y=175, number=2, second="Urban100")

    first, second = _extract(tmp_path, draw)
    assert (first.label, second.label) == ("Table 1", "Table 2")
    assert {c.dataset for c in first.columns} == {"Set12"}
    assert {c.dataset for c in second.columns} == {"Set12", "Urban100"}


def test_unruled_noise_schedule_requires_an_explicit_caption_list(tmp_path):
    assert not _extract(tmp_path, lambda page: _unruled_noise_grid(page, schedule="varying by dataset"))


def _paired_metric_grid(page, caption="Results in PSNR(dB)/SSIM(%).", *, reverse=False):
    _put(page, 46, 32, f"Table 1: {caption}", left=True)
    for y in (50, 75, 108, 141):
        page.draw_line((46, y), (380, y))
    for x, label in [(65, "Dataset"), (103, "sigma"), (152, "Alpha"), (226, "Beta"), (301, "Gamma")]:
        _put(page, x, 64, label)
    for index, (dataset, y) in enumerate((("Set12", 84), ("BSD68", 117))):
        _put(page, 65, y + 7, dataset)
        for offset, sigma in [(0, 15), (14, 50)]:
            _put(page, 103, y + offset, str(sigma))
            cells = (("29.40/98.30", "31.20/-", "34.58/91,95") if not index and not offset else
                     ("-/91.95", "98.30", "32.20%/31.75%") if not index else
                     ("30.20/90.60", "32.25/31.75", "34.60/90.10"))
            for x, cell in zip((152, 226, 301), cells):
                if reverse and "/" in cell:
                    cell = "/".join(reversed(cell.split("/")))
                _put(page, x, y + offset, cell)


@pytest.mark.parametrize("reverse", [False, True])
def test_qualified_pairs_keep_percent_values_and_each_blank_side(tmp_path, reverse):
    caption = "Results in SSIM(%)/PSNR(dB)." if reverse else "Results in PSNR(dB)/SSIM(%)."
    [table] = _extract(tmp_path, lambda page: _paired_metric_grid(page, caption, reverse=reverse))
    assert [c.label for c in table.columns] == ["SSIM/PSNR" if reverse else "PSNR/SSIM"] * 4
    assert [c.noise_sigma for c in table.columns] == [15, 50, 15, 50]
    rows = {row.label: row for row in table.rows}

    def values(name, index):
        return {(v.label, v.value, v.unit) for v in rows[name].cells[index].values}

    assert values("Alpha", 0) == {("PSNR", 29.40, "dB"), ("SSIM", 98.30, "%")}
    assert values("Alpha", 1) == {("SSIM", 91.95, "%")}
    assert values("Beta", 0) == {("PSNR", 31.20, "dB")}
    assert not values("Beta", 1)
    assert rows["Beta"].cells[1].text == "98.30"
    assert values("Beta", 2) == {("PSNR", 32.25, "dB"), ("SSIM", 31.75, "%")}
    assert values("Gamma", 0) == {("PSNR", 34.58, "dB")}
    assert "91,95" in rows["Gamma"].cells[0].text
    assert values("Gamma", 1) == {("SSIM", 31.75, "%")}


@pytest.mark.parametrize("caption", [
    "Numerical results on the benchmark.",
    "Results in PSNR(dB) and SSIM(%).",
    "Results in PSNR/SSIM.",
    "Results in PSNR(dB)/SSIM(%) or SSIM(%)/PSNR(dB).",
])
def test_paired_cells_require_one_explicit_metric_order_and_unit_pair(tmp_path, caption):
    assert not _extract(tmp_path, lambda page: _paired_metric_grid(page, caption))


@pytest.mark.parametrize("whole_cell", [False, True])
def test_paired_cell_redaction_keeps_other_physical_values(tmp_path, whole_cell):
    import pymupdf

    def draw(page):
        _paired_metric_grid(page)
        [chars] = [span["chars"] for block in page.get_text("rawdict")["blocks"]
                   for line in block.get("lines", []) for span in line["spans"]
                   if "".join(char["c"] for char in span["chars"]) == "29.40/98.30"]
        removed = chars if whole_cell else chars[len("29.40/"):]
        x0, y0, _, y1 = removed[0]["bbox"]
        page.add_redact_annot(pymupdf.Rect(x0 + .01, y0, removed[-1]["bbox"][2] - .01, y1), fill=False)
        page.apply_redactions(images=0, graphics=0, text=0)

    [table] = _extract(tmp_path, draw)
    rows = {r.label: r for r in table.rows}
    first = {(v.label, v.value) for v in rows["Alpha"].cells[0].values}
    assert first == (set() if whole_cell else {("PSNR", 29.40)})
    assert {(v.label, v.value) for v in rows["Alpha"].cells[1].values} == {("SSIM", 91.95)}
    assert {(v.label, v.value) for v in rows["Beta"].cells[0].values} == {("PSNR", 31.20)}


def test_training_and_test_tiers_bind_distinct_scopes_and_preserve_raw(tmp_path):
    [table] = _extract(tmp_path, _train_grid)
    assert [(c.train_dataset, c.dataset, c.label, c.raw) for c in table.columns] == [
        ("ITS", "DND", "PSNR", "ITS DND PSNR"), ("ITS", "DND", "SSIM", "ITS DND SSIM"),
        ("OTS", "SIDD", "PSNR", "OTS SIDD PSNR"), ("OTS", "SIDD", "SSIM", "OTS SIDD SSIM"),
    ]
    assert [r.label for r in table.rows] == ["Alpha", "Beta", "Gamma"]


def test_same_test_set_remains_distinct_under_two_training_scopes(tmp_path):
    [table] = _extract(tmp_path, lambda page: _train_grid(page, second_test="DND"))
    assert [(c.train_dataset, c.dataset, cell.value) for c, cell in zip(table.columns, table.rows[0].cells)] == [
        ("ITS", "DND", 31.1), ("ITS", "DND", .81), ("OTS", "DND", 32.2), ("OTS", "DND", .82),
    ]


@pytest.mark.parametrize("options", [{"second_train": None}, {"overlap": True},
                                     {"second_train": "ITS", "second_test": "DND"},
                                     {"description": "Benchmark comparison."}])
def test_unknown_or_duplicated_training_scope_does_not_publish_plain_test_cells(tmp_path, options):
    assert not _extract(tmp_path, lambda page: _train_grid(page, **options))


@pytest.mark.parametrize("case", ["agrees", "conflicting_value", "missing_training"])
def test_public_collision_copies_geometry_scope_only_when_values_agree(tmp_path, monkeypatch, case):
    renderer = pytest.importorskip("pymupdf4llm")
    value = "39.9" if case == "conflicting_value" else "31.1"
    old = f"""Table 1: Benchmark comparison on DND and SIDD.

| Methods | DND | | SIDD | |
| --- | --- | --- | --- | --- |
| | PSNR | SSIM | PSNR | SSIM |
| Alpha | {value} | 0.81 | 32.2 | 0.82 |
| Beta | 33.3 | 0.83 | 34.4 | 0.84 |
"""
    monkeypatch.setattr(renderer, "to_markdown", lambda *a, **k: [{"metadata": {"page_number": 1}, "text": old}])
    tables = _extract(tmp_path, lambda page: _train_grid(page, second_train=None if case == "missing_training" else "OTS"))
    if case != "agrees":
        assert not tables
    else:
        [table] = tables
        assert [r.label for r in table.rows] == ["Alpha", "Beta", "Gamma"]
        assert [(c.train_dataset, c.raw) for c in table.columns] == [
            ("ITS", "ITS DND PSNR"), ("ITS", "ITS DND SSIM"),
            ("OTS", "OTS SIDD PSNR"), ("OTS", "OTS SIDD SSIM"),
        ]
