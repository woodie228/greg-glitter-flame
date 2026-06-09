#!/usr/bin/env python3
"""
Generate an accumulated RG track map from an image sequence.

The output stores normalized coordinates:
- R = stable source X coordinate
- G = stable source Y coordinate
- B = 0
- A = 1
"""

from __future__ import annotations

import argparse
import glob
import os
import re

import cv2
import numpy as np


IMAGE_EXTENSIONS = (".exr", ".tif", ".tiff", ".png", ".jpg", ".jpeg", ".bmp")


def _natural_key(path: str):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path)]


def _input_files(pattern: str) -> list[str]:
    paths = sorted(glob.glob(pattern), key=_natural_key)
    return [path for path in paths if path.lower().endswith(IMAGE_EXTENSIONS)]


def _read_gray(path: str, max_width: int) -> np.ndarray:
    image = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if image is None:
        raise RuntimeError("Could not read image: %s" % path)

    if image.ndim == 2:
        rgb = image.astype(np.float32)
    else:
        channels = image[:, :, :3].astype(np.float32)
        if channels.max() > 8.0:
            channels /= 65535.0
        rgb = channels[:, :, ::-1]

    if rgb.ndim == 3:
        gray = cv2.cvtColor(np.clip(rgb, 0.0, 1.0), cv2.COLOR_RGB2GRAY)
    else:
        gray = rgb

    if max_width > 0 and gray.shape[1] > max_width:
        scale = float(max_width) / float(gray.shape[1])
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    return gray.astype(np.float32)


def _identity_map(width: int, height: int) -> np.ndarray:
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)
    xx, yy = np.meshgrid(x, y)
    return np.dstack((xx, yy))


def _write_track_map(path: str, track_map: np.ndarray) -> None:
    height, width = track_map.shape[:2]
    bgra = np.zeros((height, width, 4), dtype=np.float32)
    bgra[:, :, 2] = np.clip(track_map[:, :, 0], 0.0, 1.0)
    bgra[:, :, 1] = np.clip(track_map[:, :, 1], 0.0, 1.0)
    bgra[:, :, 3] = 1.0
    if not cv2.imwrite(path, bgra):
        raise RuntimeError("Could not write image: %s" % path)


def _resize_flow(flow: np.ndarray, width: int, height: int) -> np.ndarray:
    source_height, source_width = flow.shape[:2]
    if source_width == width and source_height == height:
        return flow

    resized = cv2.resize(flow, (width, height), interpolation=cv2.INTER_LINEAR)
    resized[:, :, 0] *= float(width) / float(source_width)
    resized[:, :, 1] *= float(height) / float(source_height)
    return resized


def _calc_flow(current_gray: np.ndarray, previous_gray: np.ndarray, method: str) -> np.ndarray:
    current_u8 = np.clip(current_gray * 255.0, 0.0, 255.0).astype(np.uint8)
    previous_u8 = np.clip(previous_gray * 255.0, 0.0, 255.0).astype(np.uint8)

    if method == "farneback":
        return cv2.calcOpticalFlowFarneback(
            current_u8,
            previous_u8,
            None,
            0.5,
            5,
            21,
            4,
            7,
            1.5,
            0,
        )

    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    flow = dis.calc(current_u8, previous_u8, None)
    return flow


def generate_track_maps(
    input_pattern: str,
    output_dir: str,
    max_width: int,
    method: str,
    smooth_sigma: float,
) -> None:
    files = _input_files(input_pattern)
    if not files:
        raise RuntimeError("No input images matched: %s" % input_pattern)

    os.makedirs(output_dir, exist_ok=True)

    previous_gray_small = _read_gray(files[0], max_width)
    full_image = cv2.imread(files[0], cv2.IMREAD_UNCHANGED)
    if full_image is None:
        raise RuntimeError("Could not read image: %s" % files[0])

    height, width = full_image.shape[:2]
    track_map = _identity_map(width, height)
    map_x, map_y = np.meshgrid(
        np.arange(width, dtype=np.float32),
        np.arange(height, dtype=np.float32),
    )

    for index, path in enumerate(files):
        if index > 0:
            current_gray_small = _read_gray(path, max_width)
            backward_flow_small = _calc_flow(current_gray_small, previous_gray_small, method)
            backward_flow = _resize_flow(backward_flow_small, width, height)

            if smooth_sigma > 0.0:
                backward_flow[:, :, 0] = cv2.GaussianBlur(backward_flow[:, :, 0], (0, 0), smooth_sigma)
                backward_flow[:, :, 1] = cv2.GaussianBlur(backward_flow[:, :, 1], (0, 0), smooth_sigma)

            source_x = map_x + backward_flow[:, :, 0]
            source_y = map_y + backward_flow[:, :, 1]
            track_map = cv2.remap(
                track_map,
                source_x,
                source_y,
                cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
            previous_gray_small = current_gray_small

        output_path = os.path.join(output_dir, "greg_glitter_trackmap.%06d.exr" % (index + 1))
        _write_track_map(output_path, track_map)
        print("wrote %s" % output_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate RG track maps for Greg Glitter.")
    parser.add_argument("input_pattern", help="Input sequence glob, for example '/shot/input.*.exr'")
    parser.add_argument("output_dir", help="Output directory for EXR track maps")
    parser.add_argument("--max-width", type=int, default=960, help="Flow solve width. 0 uses full resolution.")
    parser.add_argument("--method", choices=("dis", "farneback"), default="dis")
    parser.add_argument("--smooth-sigma", type=float, default=1.0)
    args = parser.parse_args()

    generate_track_maps(
        args.input_pattern,
        args.output_dir,
        args.max_width,
        args.method,
        args.smooth_sigma,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
