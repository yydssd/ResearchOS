import pytest

from research_os.documents.pdf_tables import _geometry_positioned_tables


def _word(x, y, token, width=4):
    return (x - width / 2, y - 2, x + width / 2, y + 2, token)


def _grid(*, offset=0, datasets=("RealBlur-R", "RealBlur-J"), markers=("", "‡"), missing=False):
    centers = (105, 150, 195, 240)
    words = [_word(128, 48, datasets[0]), _word(218, 48, datasets[1]), _word(46, 58, "Method")]
    words += [_word(x, 58, label, 16) for x, label in zip(centers, ("PSNR", "SSIM", "PSNR", "SSIM"))]
    for n, (y, row, values) in enumerate([
        (72, f"{markers[0]}Model-A", ("35.99", ".952", "28.70", ".873")),
        (83, f"{markers[1]}Model-A", ("39.31", ".972", "31.76", ".922")),
    ]):
        words.append(_word(46, y, row))
        for i, (x, value) in enumerate(zip(centers, values)):
            if missing and n == 1 and i == 1:
                continue
            words.extend([_word(x - 8, y, value, 9), _word(x + 6, y, "(12.3%)", 13)])
    return [(a + offset, y, b + offset, bottom, token) for a, y, b, bottom, token in words]


def _caption(definition):
    return (43, 28, 260, 32, f"Table 4: Applying the GoPro model directly on RealBlur. {definition}")


_DEFINITION = "Training and testing on RealBlur data where methods are denoted with symbol ‡."


def test_relative_error_suffixes_do_not_replace_scores_and_markers_keep_conditions():
    [table] = _geometry_positioned_tables([_caption(_DEFINITION)] + _grid(missing=True))
    assert table.footnotes == {"‡": _DEFINITION}
    assert "Applying the GoPro model directly on RealBlur." in table.caption
    assert [c.dataset for c in table.columns] == ["RealBlur-R", "RealBlur-R", "RealBlur-J", "RealBlur-J"]
    assert [(r.label, r.marker, [c.value for c in r.cells]) for r in table.rows] == [
        ("Model-A", None, [35.99, .952, 28.70, .873]),
        ("Model-A", "‡", [39.31, None, 31.76, .922]),
    ]


@pytest.mark.parametrize("definition", ["The symbol ‡ also appears in the figure.",
                                        f"{_DEFINITION} Results collected elsewhere are marked with symbol ‡."])
def test_duplicate_method_marker_requires_an_unambiguous_definition(definition):
    assert not _geometry_positioned_tables([_caption(definition)] + _grid())


@pytest.mark.parametrize("mode", ["bare_percent", "orphan_percent"])
def test_bare_or_orphan_percent_is_not_used_as_a_metric(mode):
    words = _grid()
    # Change the first SSIM cell so its percentage has no proven owner.
    value = _word(142, 72, ".952", 9)
    words.remove(value)
    if mode == "bare_percent":
        words.append(_word(142, 72, "0.95%", 9))
    assert not _geometry_positioned_tables([_caption(_DEFINITION)] + words)


def test_native_blocks_separate_side_by_side_captions_at_the_same_height():
    left = (43, 28, 260, 32, "Table 3: GoPro and HIDE results.")
    right = (280, 28, 497, 32, f"Table 4: RealBlur results. {_DEFINITION}")

    class Page:
        def get_text(self, mode):
            assert mode == "blocks"
            return [(*left, 1, 0), (*right, 2, 0)]

    left_grid = _grid(datasets=("GoPro", "HIDE"), markers=("", ""))
    left_grid = [(*word[:4], "Model-B" if word[4] == "Model-A" and word[1] > 75 else word[4]) for word in left_grid]
    first, second = _geometry_positioned_tables([left, right, *left_grid, *_grid(offset=237)], page=Page())
    assert (first.label, second.label) == ("Table 3", "Table 4")
    assert set(c.dataset for c in first.columns) == {"GoPro", "HIDE"}
    assert set(c.dataset for c in second.columns) == {"RealBlur-R", "RealBlur-J"}
    assert first.footnotes == {} and second.footnotes == {"‡": _DEFINITION}
