"""Dataset names are read from a curated list plus the paper's own "… datasets" list."""

from __future__ import annotations

from research_os.research.lexicon import datasets_in


def test_a_curated_name_is_returned_as_written():
    assert datasets_in("On SIDD, the model reaches 39.18 dB.") == {"SIDD"}


def test_a_list_before_the_noun_datasets_is_harvested():
    text = (
        "DVANet achieves PSNR values of 23.14 dB and 26.51 dB on the "
        "LOL-v2-Real and LOL-v2-Syn datasets, respectively."
    )

    assert datasets_in(text) == {"lol-v2-real", "lol-v2-syn"}


def test_a_harvested_variant_does_not_also_count_as_the_bare_curated_name():
    """`LOL` is a substring of `LOL-v2-Real`; keeping both would let a LOL number
    be compared with a LOL-v2 number."""
    text = "Results on the LOL-v2-Real dataset are reported in Table 3."

    assert datasets_in(text) == {"lol-v2-real"}


def test_a_list_of_benchmarks_outside_the_curated_domains_is_harvested():
    text = "Experiments on SegSTRONG-C and CEC datasets demonstrate that EndoIR generalises."

    assert datasets_in(text) == {"cec", "segstrong-c"}


def test_a_list_of_task_names_is_not_a_dataset_list():
    """"on the deraining and desnowing datasets" names tasks, not benchmarks, and
    the tokens are lowercase precisely because they are not proper names."""
    assert datasets_in("We evaluate on the deraining and desnowing datasets.") == set()


def test_a_count_is_not_a_dataset_list():
    assert datasets_in("We evaluate on three datasets.") == set()


def test_a_curated_and_a_harvested_name_do_not_duplicate_each_other():
    text = "Following SOTS, we also report numbers on the Rain100L datasets."

    assert datasets_in(text) == {"SOTS", "Rain100L"}
