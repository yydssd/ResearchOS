# -*- coding: utf-8 -*-
"""
Build seeds_v34.json from materials_v34.json + curated anchor picks.

Pick modes:
  sentence  -> locate the enclosing sentence containing the anchor substring
  exact     -> anchor IS the full verbatim text (table rows etc.)

Run dry-run:  python build_seeds_v34.py --dry
Write JSON:   python build_seeds_v34.py
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAT_PATH = os.path.join(HERE, "materials_v34.json")
OUT_PATH = os.path.join(ROOT, "seeds_v34.json")

BUCKETS = [
    "result_sentences", "mechanism_or_caption", "tradeoff_or_condition",
    "scope_statements", "own_name_sentences",
]

# ---------------------------------------------------------------------------
# Curated picks: bucket -> list of (mode, anchor)
# ---------------------------------------------------------------------------
PICKS = {
    "detr-end-to-end-detection": {
        "result_sentences": [
            ("sentence", "Even though both Faster R-CNN and DETR"),
            ("sentence", "The model has 41.3M parameters"),
            ("sentence", "DETR models achieve comparable results to heavily tuned"),
            ("sentence", "Both AP and AP50 improve after every layer"),
            ("sentence", "DETR-DC5 with the same number of parameters"),
        ],
        "mechanism_or_caption": [
            ("sentence", "We present a new method that views object detection"),
            ("sentence", "Our approach streamlines the detection pipeline"),
            ("sentence", "The difference with the original trans"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "This modification increases the resolution by a factor of two"),
            ("sentence", "It obtains, however, lower perfor"),
        ],
        "scope_statements": [
            ("sentence", "We show that it significantly outperforms"),
            ("sentence", "The approach achieves comparable results to an optimized Faster R-CNN"),
        ],
        "own_name_sentences": [
            ("sentence", "To simplify these pipelines, we propose a direct set prediction"),
            ("sentence", "In our model we are able to remove this hand-crafted"),
            ("sentence", "We hope that the sim"),
        ],
    },
    "segformer-semantic-segmentation": {
        "result_sentences": [
            ("sentence", "For example, SegFormer-B4 achieves 50.3% mIoU"),
            ("sentence", "Our best model, SegFormer-B5, achieves 84.0% mIoU on Cityscapes validation"),
            ("sentence", "On Citysapces, our lightweight model, SegFormer-B0"),
            ("sentence", "On ADE20K, this model sets a new state-of-the-art of 51.8% mIoU"),
            ("sentence", "As shown, on ADE20K, SegFormer-B0 yields 37.4% mIoU"),
        ],
        "mechanism_or_caption": [
            ("sentence", "SegFormer has two appealing features"),
            ("sentence", "As depicted in Figure 2, SegFormer consists of two main modules"),
            ("sentence", "The proposed MLP decoder aggregates information from different layers"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "One limitation is that although our smallest 3.7M"),
            ("sentence", "Moreover, our approach is less sensitive to differences in the test resolution"),
        ],
        "scope_statements": [
            ("sentence", "On the other hand, our SegFormer-B5, the largest model"),
            ("sentence", "SegFormer achieves a new state-of-the-art 51.0% mIoU"),
        ],
        "own_name_sentences": [
            ("sentence", "In contrast to previous methods, our framework redesigns"),
            ("sentence", "Second, we propose a lightweight MLP decoder"),
            ("sentence", "Moreover, our approach is significantly more robust"),
        ],
    },
    "vits-end-to-end-tts": {
        "result_sentences": [
            ("sentence", "Removing the normalizing flow in the prior encoder"),
            ("sentence", "Replacing the linear-scale spectrogram for posterior input"),
            ("sentence", "Model Speed (kHz) Real-time Glow-TTS + HiFi-GAN"),
            ("sentence", "Our model achieved -0.106 and -0.270 CMOS"),
            ("sentence", "The LJ Speech dataset consists of 13,100"),
        ],
        "mechanism_or_caption": [
            ("sentence", "Our method adopts variational inference aug"),
            ("sentence", "The overall architecture of the proposed model consists"),
            ("sentence", "PRIOR ENCODER The prior encoder consists"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "Note that Glow-TTS could increase the diversity"),
            ("sentence", "windowed generator training"),
        ],
        "scope_statements": [
            ("sentence", "VITS outper"),
            ("sentence", "Our experimental results show that our method outperforms"),
        ],
        "own_name_sentences": [
            ("sentence", "In this work, we present a parallel end"),
            ("sentence", "With the uncertainty modeling over latent variables"),
            ("sentence", "Since our model does not require modules"),
        ],
    },
    "diffusion-policy-visuomotor": {
        "result_sentences": [
            ("sentence", "We benchmark Diffusion Policy across 15 different tasks"),
            ("sentence", "We found Diffusion Policy to consistently outperform"),
            ("sentence", "it outperforms baselines on both tasks by a large margin"),
            ("sentence", "This is especially true for the CLIP-trained ViT-B/16"),
            ("sentence", "Diffusion policy is able to complete this task with 90%"),
        ],
        "mechanism_or_caption": [
            ("sentence", "This design allows the policy to continuously re-plan"),
            ("sentence", "Time-series diffusion transformer To reduce the over"),
            ("sentence", "This formulation allows the model to predict actions"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "If performance is low due to task complexity"),
            ("sentence", "Second, diffusion policy has higher computational costs"),
        ],
        "scope_statements": [
            ("sentence", "Diffusion Policy outperforms alternative methods"),
            ("sentence", "Through a comprehensive evaluation of 15 tasks"),
        ],
        "own_name_sentences": [
            ("sentence", "We propose a new transformer-based diffusion network"),
            ("sentence", "Third, we removed inpainting-based goal state conditioning"),
            ("sentence", "To construct effective visuomotor control policies"),
        ],
    },
    "lightgcn-graph-rec": {
        "result_sentences": [
            ("sentence", "Such simple, linear, and neat model is much easier"),
            ("sentence", "on Gowalla the highest recall reported in the NGCF paper"),
            ("sentence", "On average, the recall improvement on the three datasets"),
            ("sentence", "We can see that LightGCN consistently outperforms"),
            ("sentence", "Density Gowalla 29, 858"),
        ],
        "mechanism_or_caption": [
            ("sentence", "To achieve this, it performs graph convolution iteratively"),
            ("sentence", "The graph convolution operation (a.k.a., propagation rule"),
            ("sentence", "However, as we have shown before, this is redundant"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "In such a case, given the ID embedding"),
            ("sentence", "This indicates that smoothing a node’s embedding"),
        ],
        "scope_statements": [
            ("sentence", "In all cases, LightGCN outperforms NGCF"),
            ("sentence", "While for CF accuracy, LightGCN outperforms GCN"),
        ],
        "own_name_sentences": [
            ("sentence", "In this work, we aim to simplify the design of GCN"),
            ("sentence", "Driven by these findings, we set the goal"),
            ("sentence", "Specifically, after associating each user"),
        ],
    },
    "patchcore-industrial-anomaly": {
        "result_sentences": [
            ("sentence", "On the challenging, widely used MVTec AD benchmark"),
            ("sentence", "It achieves state-of-the-art image-level detection scores on MVTec AD"),
            ("sentence", "Please note, that a reduc"),
            ("sentence", "In addition, PatchCore achieves state-of-the-art anomaly segmentation"),
            ("sentence", "Compared to image-level memory approaches in [10]"),
        ],
        "mechanism_or_caption": [
            ("sentence", "The usage of mid-level network patch features allows"),
            ("sentence", "Nominal samples are broken down into a memory bank"),
            ("sentence", "For reduced redundancy and inference time, this memory bank"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "More global context can also be achieved by moving down"),
            ("sentence", "However, as PatchCore outperforms adaptive methods"),
        ],
        "scope_statements": [
            ("sentence", "Relying on the fact that an image can be already classified"),
            ("sentence", "The result is a state-of-the-art cold-start image anomaly detection"),
        ],
        "own_name_sentences": [
            ("sentence", "Some ex- amples from the MVTec AD benchmark along with results from our proposed method"),
            ("sentence", "We thus propose to use a memory bank M"),
            ("sentence", "We make use of an efficient patch-feature memory bank"),
        ],
    },
    "hrnet-high-resolution-pose": {
        "result_sentences": [
            ("sentence", "our small net- work, HRNet-W32, achieves an AP of 74.9"),
            ("sentence", "Considering the input size 384 × 288, our HRNet-W32"),
            ("sentence", "In comparison to the SimpleBaseline [72] that uses ResNet-152"),
            ("sentence", "Our HRNet-W32 achieves a 92.3 PKCh@0.5"),
            ("sentence", "Our big network - HRNet-W48 achieves the su"),
        ],
        "mechanism_or_caption": [
            ("sentence", "We introduce exchange units across parallel subnetworks"),
            ("sentence", "The first stage contains 4 residual units"),
            ("sentence", "One exchange block con- tains 4 residual units"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "This implies that our ap- proach is more advantageous"),
            ("sentence", "The variant achieves an AP of 72.5"),
        ],
        "scope_statements": [
            ("sentence", "Our approach is significantly better than bottom-up"),
            ("sentence", "Our models can achieve comparable performance as those networks"),
        ],
        "own_name_sentences": [
            ("sentence", "Thus, our approach is able to main"),
            ("sentence", "Our approach repeats multi-scale fusion"),
            ("sentence", "We train our model on COCO train2017"),
        ],
    },
    "efficientnet-model-scaling": {
        "result_sentences": [
            ("sentence", "In particular, our EfficientNet-B7 achieves state-of-the-art 84.3%"),
            ("sentence", "Our EfficientNets also transfer well"),
            ("sentence", "Compared to the widely used ResNet-50"),
            ("sentence", "our EfficientNet-B3 achieves higher accuracy than ResNeXt"),
            ("sentence", "our EfficientNet-B7 achieves 84.3% top1 accuracy with 66M"),
        ],
        "mechanism_or_caption": [
            ("sentence", "In this paper, we propose a new compound scaling method"),
            ("sentence", "Intuitively, the compound scaling method makes sense"),
            ("sentence", "Notably, the FLOPS of a regular convolution op"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "However, extremely wide but shallow networks"),
            ("sentence", "Notably, it is possible to achieve even better performance"),
        ],
        "scope_statements": [
            ("sentence", "Figure 1 summarizes the ImageNet perfor"),
            ("sentence", "Powered by this compound scaling method"),
        ],
        "own_name_sentences": [
            ("sentence", "Based on this observation, we propose a new scaling method"),
            ("sentence", "Our method solves this issue"),
            ("sentence", "To address this issue, we propose a simple and highly effective compound scaling"),
        ],
    },
    "gin-powerful-gnn": {
        "result_sentences": [
            ("exact", "SUM–MLP (GIN-0) 75.1 ± 5.1 52.3 ± 2.8 92.4 ± 2.5 57.5 ± 1.5 80.2 ± 1.9 89.4 ± 5.6 76.2 ± 2.8 64.6 ± 7.0 82.7 ± 1.7"),
            ("exact", "MEAN–MLP 73.7 ± 3.7 52.3 ± 3.1 50.0 ± 0.0 20.0 ± 0.0 79.2 ± 2.3 83.5 ± 6.3 75.5 ± 3.4 66.6 ± 6.9 80.9 ± 1.8"),
            ("sentence", "Even if node degrees are provided as input features"),
            ("sentence", "First, GINs, especially GIN-0, outperform"),
            ("exact", "# graphs 1000 1500 2000 5000 5000 188 1113 344 4110"),
        ],
        "mechanism_or_caption": [
            ("sentence", "Our framework is inspired by the close connection"),
            ("sentence", "To mathematically formalize the above insight"),
            ("sentence", "For graph classification tasks we propose the following"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "Thus, the mean captures the distribution"),
            ("sentence", "The mean aggregator may perform well"),
        ],
        "scope_statements": [
            ("sentence", "We empirically validate our theoretical findings"),
            ("sentence", "In contrast, our results above provide a general framework"),
        ],
        "own_name_sentences": [
            ("sentence", "Here, we present a theoretical framework"),
            ("sentence", "Our results characterize the discriminative power"),
            ("sentence", "We start with an overview of our framework"),
        ],
    },
    "chinchilla-compute-optimal-llm": {
        "result_sentences": [
            ("sentence", "By training over 400 language models"),
            ("sentence", "As a highlight, Chinchilla reaches a state-of-the-art average accuracy of 67.5%"),
            ("sentence", "On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity"),
            ("sentence", "On this benchmark, Chinchilla significantly outperforms Gopher"),
            ("sentence", "final word prediction dataset LAMBADA"),
        ],
        "mechanism_or_caption": [
            ("sentence", "Following a classical risk decomposition"),
            ("sentence", "Approach 2: IsoFLOP profiles"),
            ("sentence", "The feed-forward size is always set to 4 × dmodel"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "Whilst our method allows us to make predictions"),
            ("sentence", "Due to the cost of training large models, we only have two comparable"),
        ],
        "scope_statements": [
            ("sentence", "Chinchilla uniformly and significantly outperforms Gopher"),
            ("sentence", "We directly test this hypothesis by training Chinchilla"),
        ],
        "own_name_sentences": [
            ("sentence", "Our approach leads to considerably different results"),
            ("sentence", "We highlight our results in Figure 1"),
            ("sentence", "We propose three predictive approaches"),
        ],
    },
    "slowfast-video-recognition": {
        "result_sentences": [
            ("sentence", "In comparison to the previous state-of-the-art [56] our best model"),
            ("sentence", "In particular, our model (79.8%) is 5.9% absolutely better"),
            ("sentence", "SlowFast increases over this baseline by 3.1 mAP"),
            ("sentence", "The default instantiations of the Slow and Fast path"),
            ("sentence", "Our method improves massively by 5.2 mAP"),
        ],
        "mechanism_or_caption": [
            ("sentence", "Our model involves (i) a Slow pathway"),
            ("sentence", "In a nutshell, our Fast pathway is a convolutional network"),
            ("sentence", "Our Fast pathway not only has a high input resolution"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "Our cost per spacetime view can be low"),
            ("sentence", "doubling the num- ber of frames in the Slow pathway"),
        ],
        "scope_statements": [
            ("sentence", "We evaluate our method on the Kinetics-400"),
            ("sentence", "It achieves state-of-the-art accuracy for video ac"),
        ],
        "own_name_sentences": [
            ("sentence", "By treating the raw video at different temporal rates"),
            ("sentence", "Our method does not compute optical flow"),
            ("sentence", "We evaluate our approach on four video recognition datasets"),
        ],
    },
    "roberta-robust-pretraining": {
        "result_sentences": [
            ("sentence", "When trained for longer over additional data, our model achieves a score of 88.5"),
            ("sentence", "Our model establishes a new state-of-the-art on 4/9"),
            ("sentence", "On the SQuAD v2.0 development set, RoBERTa sets"),
            ("sentence", "We ob- serve further improvements in performance across all downstream tasks"),
            ("sentence", "We consider five English-language corpora of varying sizes"),
        ],
        "mechanism_or_caption": [
            ("sentence", "BERT uni- formly selects 15% of the input tokens"),
            ("sentence", "Of the selected tokens, 80% are replaced"),
            ("sentence", "We additionally found training to be very sensitive"),
        ],
        "tradeoff_or_condition": [
            ("sentence", "Training is computationally expensive"),
            ("sentence", "However, because the DOC-SENTENCES format results in variable batch sizes"),
        ],
        "scope_statements": [
            ("sentence", "Our best model achieves state-of-the-art results on GLUE"),
            ("sentence", "Crucially, RoBERTa uses the same masked language modeling"),
        ],
        "own_name_sentences": [
            ("sentence", "We present a replication study of BERT pretraining"),
            ("sentence", "We release our model, pretraining and fine-tuning code"),
            ("sentence", "We pretrain our model using 1024 V100 GPUs"),
        ],
    },
}

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“])")


def split_sents(text):
    parts = SENT_SPLIT.split(text)
    out, pos = [], 0
    for p in parts:
        idx = text.find(p, pos)
        if idx < 0:
            idx = pos
        out.append((idx, idx + len(p), p))
        pos = idx + len(p)
    return out


def page_of(text, idx):
    marks = list(re.finditer(r"\[\[PAGE (\d+)\]\]", text))
    n = 1
    for m in marks:
        if m.start() <= idx:
            n = int(m.group(1))
        else:
            break
    return n


def resolve(text, mode, anchor):
    if mode == "exact":
        i = text.find(anchor)
        if i < 0:
            return None, "exact substring not found"
        return (i, i + len(anchor), anchor), None
    for a, b, s in split_sents(text):
        if anchor in s:
            return (a, b, s), None
    return None, "anchor not found: " + anchor[:60]


def main():
    dry = "--dry" in sys.argv
    mat = json.load(open(MAT_PATH, encoding="utf-8"))
    seeds = []
    failures = []

    for rec in mat["seeds"]:
        slug = rec["slug"]
        text = open(os.path.join(ROOT, "text", slug + ".txt"), encoding="utf-8").read()
        picks = PICKS[slug]
        entry = dict(rec)
        entry.pop("arxiv_id", None)
        entry["license"] = ("arXiv non-exclusive distribution license; publicly accessible "
                            "preprint (no CC badge on arXiv page)")
        entry["text_chars"] = len(text)
        entry["text_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        for bucket in BUCKETS:
            out = []
            for mode, anchor in picks[bucket]:
                res, err = resolve(text, mode, anchor)
                if err:
                    failures.append("%s/%s: %s" % (slug, bucket, err))
                    continue
                a, b, s = res
                if "[[PAGE" in s:
                    failures.append("%s/%s: spans page marker: %s" % (slug, bucket, anchor[:50]))
                digit = bool(re.search(r"\d", s))
                ab = rec["method_abbrev"]
                has_ab = bool(ab) and ab in s
                out.append({
                    "text": s,
                    "char_start": a,
                    "char_end": b,
                    "locator": "p.%d" % page_of(text, a),
                    "_digit": digit,
                    "_has_abbrev": has_ab,
                })
            entry[bucket] = out
        seeds.append(entry)

    # validation summary
    for e in seeds:
        ab = e["method_abbrev"]
        rs = e["result_sentences"]
        if len(rs) < 5:
            failures.append("%s: result < 5" % e["slug"])
        if not any(x["_digit"] for x in rs):
            failures.append("%s: result no digit" % e["slug"])
        for b in BUCKETS[1:]:
            if len(e[b]) < 2:
                failures.append("%s: %s < 2" % (e["slug"], b))
        for x in e["own_name_sentences"]:
            if ab in x["text"]:
                failures.append("%s: own_name contains abbrev: %s" % (e["slug"], x["text"][:60]))
        # cross-bucket duplicates
        flat = [(b, x["text"]) for b in BUCKETS for x in e[b]]
        for i in range(len(flat)):
            for j in range(i + 1, len(flat)):
                if flat[i][1] == flat[j][1]:
                    failures.append("%s: dup %s/%s" % (e["slug"], flat[i][0], flat[j][0]))

    for e in seeds:
        print("=" * 100)
        print(e["slug"], "|", e["method_abbrev"], "|", e["domain"], "|", e["venue"], e["year"])
        for b in BUCKETS:
            for x in e[b]:
                flags = ("D" if x["_digit"] else "-") + ("A" if x["_has_abbrev"] else "-")
                print("  [%s] %-24s %s %s" % (flags, b[:20], x["locator"], x["text"][:130]))

    print("\nFAILURES: %d" % len(failures))
    for f in failures:
        print("  FAIL:", f)

    if dry or failures:
        sys.exit(1 if failures else 0)

    # strip helper flags and write JSON
    for e in seeds:
        for b in BUCKETS:
            for x in e[b]:
                del x["_digit"]
                del x["_has_abbrev"]
    payload = {
        "schema": "p3c-v34-seeds",
        "generated": "2026-11-21",
        "seeds": seeds,
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print("written:", OUT_PATH)


if __name__ == "__main__":
    main()
