# Original-table screenshot briefing

Use reviewed crop coordinates to show original tables without rebuilding them
from PDF text. This is an opt-in mode; the normal briefing and ledger are unchanged.

    research-os brief RUN_ID --db RUN_DB --table-screenshots MANIFEST.json --out brief.md

Keep the adjacent table-assets/ directory with the Markdown. The run must
register the matching local PDF. The tool regenerates each crop from the
original page and verifies the PNG hash.

Only add an explicit cell selector when the report needs a number:

    --table-cell "wang-table-4:BM3D:SET12:PSNR:15/255"

Repeat the flag for more cells. An exact condition label is required. A dash
remains “not reported”; ambiguous or unsupported cells are not filled from prose.

The manifest contains cards with id, page (1-based physical page), table,
crop_points (PDF points), source_sha256, image_sha256 (3x PNG), and optional
cells. Each reviewed cell has method, dataset, metric, condition_raw, shown,
and pdf_rect. Hashes bind the source and image, not the manually reviewed
headers or row labels. This mode does not auto-detect table boundaries or OCR
scanned pages.

The unified manifest (`research-os/table-evidence-manifest/v1`) is also accepted:

- only `reviewed` cards are delivered; `unreviewed` / `contested` cards abort the brief; `reviewed` cards need a non-empty `reviewer`;
- each `primary` card needs `claim_id`, and one claim can have only one primary;
- `pdf_page` cards are re-rendered from the registered PDF and verified by `image_sha256`;
- `author_html` cards are copied from `image_path` and verified by `image_sha256`; the snapshot is verified by `document_sha256`; the HTML is not re-rendered.

Legacy manifests still work through the original path.
