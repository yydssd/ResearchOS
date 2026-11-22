# -*- coding: utf-8 -*-
"""Index-level curation: choose candidate indices from candidates_v35/<slug>.txt.
A string entry is used verbatim as an anchor (for picks outside the top-ranked
candidate window). materialize_picks_v35.py expands ints to full sentence text.
"""

PICKS_INDEX = {
    "colbertv2": {
        "result_sentences": [3, 4, 13, 19, 20],
        "mechanism_or_caption": [1, 2, 6],
        "tradeoff_or_condition": [7, 9],
        "scope_statements": [1, 3, 11],
        "own_name_sentences": [1, 2],
    },
    "cql": {
        "result_sentences": [3, 12, "attaining scores that are 2-9x those of the next best offline RL method",
                             "attaining over 40% success rate on all tasks",
                             "exceeding their final returns by 2-5x"],
        "mechanism_or_caption": [1, 2, 7],
        "tradeoff_or_condition": [5, 3],
        "scope_statements": [7, 9, 11],
        "own_name_sentences": [1, 2],
    },
    "ddpm": {
        "result_sentences": [1, 2, 3, 8, 4],
        "mechanism_or_caption": [3, 5, 6],
        "tradeoff_or_condition": [1, 5],
        "scope_statements": [2, 3, 12],
        "own_name_sentences": [1, 2],
    },
    "bytetrack": {
        "result_sentences": [1, 2, 5, 6, 8],
        "mechanism_or_caption": [1, 2, 12],
        "tradeoff_or_condition": [5, 6],
        "scope_statements": [3, 4, 11],
        "own_name_sentences": [2, 5],
    },
    "depth-anything": {
        "result_sentences": [15, 16, 17, 5, 11],
        "mechanism_or_caption": [1, 4, 6],
        "tradeoff_or_condition": [2, 3],
        "scope_statements": [1, 12, 7],
        "own_name_sentences": [2, 8],
    },
    "conformer": {
        "result_sentences": [1, 5, 4, 12, 13],
        "mechanism_or_caption": [1, 3, 8],
        "tradeoff_or_condition": [1, 2],
        "scope_statements": [4, 5, 11],
        "own_name_sentences": [4, 3],
    },
    "starcoder": {
        "result_sentences": [1, 3, 8, 9, 17],
        "mechanism_or_caption": [1, 4, 11],
        "tradeoff_or_condition": [6, 8],
        "scope_statements": [2, 5, 12],
        "own_name_sentences": [1, 2],
    },
    "segment-anything": {
        "result_sentences": [5, 6, 10, 13, 7],
        "mechanism_or_caption": [1, 6, 9],
        "tradeoff_or_condition": [3, 5],
        "scope_statements": [1, 3, 6],
        "own_name_sentences": [5, 6],
    },
    "albef": {
        "result_sentences": [4, 9, 13, 8,
                             "ALBEF achieves absolute improvements of 2.37% on VQA test-std"],
        "mechanism_or_caption": [3, 4, 11],
        "tradeoff_or_condition": [6, 8],
        "scope_statements": [10, 3, 6],
        "own_name_sentences": [2, 3],
    },
    "mask-rcnn": {
        "result_sentences": [2, 9, 12, 15, 7],
        "mechanism_or_caption": [9, 11, 6],
        "tradeoff_or_condition": [2, 8],
        "scope_statements": [1, 5, 9],
        "own_name_sentences": [2, 4],
    },
    "wav2vec2": {
        "result_sentences": [1, 2, 5, 6, 11],
        "mechanism_or_caption": [2, 5, 6],
        "tradeoff_or_condition": [5, 7],
        "scope_statements": [10, 12, 17],
        "own_name_sentences": [5, 6],
    },
    "t5": {
        "result_sentences": [
            "We achieved a state-of-the-art average GLUE score of 90.3",
            "we improved upon the state-of-the-art by a large margin (from an average score of 84.6",
            "produced a SuperGLUE score of 73.24",
            "BERTBASE achieved an exact match score of 80.8 on SQuAD",
            1,
        ],
        "mechanism_or_caption": [1, 5, 11],
        "tradeoff_or_condition": [1, 9],
        "scope_statements": [4, 9, 12],
        "own_name_sentences": [1, 8],
    },
}
