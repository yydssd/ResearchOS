import pytest

from research_os.documents.pdf_tables import _geometry_sigma_tables, parse_markdown_tables


def test_task_header_binds_known_dataset_and_preserves_raw_text():
    [table] = parse_markdown_tables("""Table III: Comparison using PSNR and SSIM.

| Method | Deraining<br>on Rain100L | Deblurring on GoPro |
| --- | --- | --- |
| Model-A | 37.80/0.980 | 29.98/0.895 |
""")
    assert [(column.dataset, column.raw) for column in table.columns] == [
        ("Rain100L", "Deraining on Rain100L"),
        ("GoPro", "Deblurring on GoPro"),
    ]
    assert [cell.value for cell in table.rows[0].cells] == [37.8, 29.98]


@pytest.mark.parametrize("fragment", ["Dehazing", "Deraining", "Denoisi", "dataset", "ng on CBSD68"])
def test_task_fragment_never_receives_a_numeric_fact(fragment):
    [table] = parse_markdown_tables(f"""Table II: Benchmark comparison using PSNR and SSIM.

| Method | {fragment} | Rain100L |
| --- | --- | --- |
| Model-A | 28.28/0.808 | 38.21/0.982 |
""")
    assert not table.rows
    assert not any(column.dataset == fragment for column in table.columns)


def test_transposed_method_with_attached_ours_suffix_keeps_its_column():
    [table] = parse_markdown_tables("""Table 3: Deraining results on Rain100L.

| Method | Baseline [1] | PromptIR(Ours) |
| --- | --- | --- |
| PSNR | 36.74 | 37.04 |
| SSIM | 0.978 | 0.979 |
""")
    assert [(row.label, [cell.value for cell in row.cells]) for row in table.rows] == [
        ("Baseline", [36.74, .978]), ("PromptIR(Ours)", [37.04, .979]),
    ]


def _sigma_words(*, span="Denoising on CBSD68 dataset", shift_level=False, metrics=True, last_level="50"):
    items = [
        (20, 10, "Table"), (35, 10, "II:"), (60, 10, "Benchmark"),
        (82, 10, "PSNR" if metrics else "paired"), (96, 10, "and"), (110, 10, "SSIM" if metrics else "scores"),
        (106, 28, "Deraining"), (20, 35, "Method"), (96, 36, "on"), (110, 36, "Rain100L"),
        (152, 36, "σ"), (160, 36, "="), (168, 36, "15"),
        (184 if shift_level else 202, 36, "σ"), (210, 36, "="), (218, 36, last_level),
        (260, 28, "Params."), (260, 36, "(M)"),
    ]
    parts = span.split()
    items.extend((185 + (i - (len(parts) - 1) / 2) * 11, 28, token) for i, token in enumerate(parts))
    for y, name, cells in [
        (49, "Model-A", ["36.55/0.975", "33.84/0.931", "27.90/0.790", "26.13"]),
        (60, "Model-B*", ["38.21/0.982", "34.17/0.936", "28.28/0.808", "23.69"]),
    ]:
        items.append((20, y, name))
        items.extend((x, y, cell) for x, cell in zip([106, 160, 210, 260], cells))
    return [(x - 2, y - 2, x + 2, y + 2, token) for x, y, token in items]


def test_sigma_grid_requires_complete_local_span_and_keeps_each_condition():
    [table] = _geometry_sigma_tables(_sigma_words())
    assert [(col.dataset, col.raw) for col in table.columns] == [
        ("Rain100L", "Deraining on Rain100L"),
        ("CBSD68", "Denoising on CBSD68 dataset σ = 15"),
        ("CBSD68", "Denoising on CBSD68 dataset σ = 50"),
        (None, "Params. (M)"),
    ]
    assert [[m.value for m in cell.values] for cell in table.rows[-1].cells[:3]] == [
        [38.21, .982], [34.17, .936], [28.28, .808],
    ]
    assert (table.columns[-1].label, table.columns[-1].unit) == ("Params", "M")
    assert table.rows[-1].cells[-1].value == 23.69
    assert table.rows[-1].marker == "*"


@pytest.mark.parametrize("options", [
    {"span": "Denoisi dataset"},
    {"span": "Denoising on CBSD68 and BSD68"},
    {"shift_level": True},
    {"metrics": False},
    {"last_level": "5..0"},
])
def test_sigma_grid_rejects_unproven_scope_or_metric_order(options):
    assert not _geometry_sigma_tables(_sigma_words(**options))


def _paired_noise_words(*, gain_level=50, first_metric="PSNR", other_setting="single-task", shift_sigma=False):
    items = []
    for start, number, setting in [(10, 1, other_setting), (75, 2, "single-task")]:
        items.append((20, start, f"Table {number}: Benchmark results in the {setting} setting."))
        for offset, heading, values in [
            (12, "Method", ["Method-A", "Method-B", "Method-C"]),
            (23, first_metric if number == 1 else "PSNR", ["23.21", "26.52", "28.11"]),
            (34, "SSIM", ["0.701", "0.813", "0.864"]),
        ]:
            items.append((20, start + offset, heading))
            items.extend((x, start + offset, value) for x, value in zip((120, 195, 270), values))
    items += [
        (20, 140, "Table 3: Denoising comparison in the single-task setting."),
        (20, 151, f"For σ = {gain_level} on Urban100, our Method-A obtains 0.51 dB gain over Method-B."),
        (140, 172, "BSD68"), (275, 172, "Urban100"), (20, 185, "Method"),
    ]
    centers = [100, 140, 180, 235, 275, 315]
    for i, (x, level) in enumerate(zip(centers, [15, 25, 50] * 2)):
        left = 254 if shift_sigma and i == 4 else x - 8
        items.extend([(left, 185, "σ"), (x, 185, "="), (x+8, 185, str(level))])
    for y, name, values in [
        (197, "Method-A(Ours)", ["34.34/0.938", "31.71/0.897", "28.49/0.813",
                                "34.77/0.952", "32.49/0.929", "29.39/0.881"]),
        (208, "Method-B", ["34.14/0.936", "31.48/0.893", "28.23/0.806",
                            "34.40/0.949", "32.10/0.924", "28.88/0.871"]),
    ]:
        items.append((20, y, name))
        items.extend((x, y, value) for x, value in zip(centers, values))
    return [(x - 2, y - 2, x + 2, y + 2, token) for x, y, token in items]


def test_neighboring_labeled_tables_and_local_gain_confirm_two_noise_groups():
    [table] = _geometry_sigma_tables(_paired_noise_words())
    assert [(col.dataset, col.raw) for col in table.columns] == [
        (dataset, f"{dataset} σ = {sigma}") for dataset in ("BSD68", "Urban100") for sigma in (15, 25, 50)
    ]
    assert [cell.value for cell in table.rows[0].cells] == [34.34, 31.71, 28.49, 34.77, 32.49, 29.39]
    assert [cell.values[1].value for cell in table.rows[0].cells] == [.938, .897, .813, .952, .929, .881]


@pytest.mark.parametrize("options", [
    {"gain_level": 25},
    {"shift_sigma": True},
    {"first_metric": "LPIPS"},
    {"other_setting": "all-in-one"},
])
def test_implicit_pair_abstains_when_noise_or_local_corroboration_disagrees(options):
    assert not _geometry_sigma_tables(_paired_noise_words(**options))
