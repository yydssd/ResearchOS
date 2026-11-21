# -*- coding: utf-8 -*-
"""Reproducible entry point for the P3c held-out v3.4 packet.

Running this script rebuilds packet.json, the N-layer blind sheet (csv + md),
build_summary_v34.json and the figure_table screenshots from seeds_v34.json
and plan_v34.py. All assembly logic lives in assemble_v34.py; this wrapper
keeps a stable `build_packet_v34.py` entry point aligned with the v3.4 contract.

Usage:
    python work/build_packet_v34.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import assemble_v34  # noqa: E402

if __name__ == "__main__":
    assemble_v34.main()
