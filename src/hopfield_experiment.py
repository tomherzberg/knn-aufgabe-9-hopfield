from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

DATASET_LABELS = [f"P{index:02d}" for index in range(1, 21)]
PATTERN_ORDER = [
    "P09",
    "P01",
    "P02",
    "P03",
    "P08",
    "P07",
    "P05",
    "P17",
    "P04",
    "P12",
    "P06",
    "P10",
    "P11",
    "P13",
    "P14",
    "P15",
    "P16",
    "P18",
    "P19",
    "P20",
]
TARGET_SYMBOL = "P09"
TRAINING_SIZES = [5, 10, 15, 20]
DETAILED_NOISE_LEVELS = list(range(0, 51))
SUMMARY_NOISE_LEVELS = list(range(0, 51))
TARGET_TRIALS = 25
SUMMARY_TRIALS = 25
PATTERN_SIDE = 20
PIXELS_PER_PERCENT = 4
GLOBAL_SEED = 42
MAX_PATTERN_CORRELATION = 0.16
SMOOTHING_PASSES = 1


@dataclass
class HopfieldNetwork:
    weights: np.ndarray

    @classmethod
    def from_patterns(cls, patterns: np.ndarray) -> "HopfieldNetwork":
        num_neurons = patterns.shape[1]
        weights = (patterns.T @ patterns) / float(num_neurons)
        np.fill_diagonal(weights, 0.0)
        return cls(weights=weights.astype(np.float64))

    def energy(self, state: np.ndarray) -> float:
        return float(-0.5 * state @ self.weights @ state)

    def synchronous_update(self, state: np.ndarray) -> np.ndarray:
        current = np.asarray(state, dtype=np.int8)
        field = self.weights @ current
        updated = current.copy()
        updated[field > 0] = 1
        updated[field < 0] = -1
        return updated

    def is_synchronous_fixed_point(self, state: np.ndarray) -> bool:
        return bool(np.array_equal(self.synchronous_update(state), np.asarray(state, dtype=np.int8)))

    def reconstruct(self, initial_state: np.ndarray, max_steps: int = 20) -> np.ndarray:
        state = np.asarray(initial_state, dtype=np.int8).copy()
        previous_state: np.ndarray | None = None

        for _ in range(max_steps):
            field = self.weights @ state
            updated = state.copy()
            updated[field > 0] = 1
            updated[field < 0] = -1

            if np.array_equal(updated, state):
                return updated

            if previous_state is not None and np.array_equal(updated, previous_state):
                return self._asynchronous_cleanup(updated)

            previous_state = state
            state = updated

        return state

    def _asynchronous_cleanup(self, start_state: np.ndarray, max_sweeps: int = 6) -> np.ndarray:
        state = start_state.copy()
        for _ in range(max_sweeps):
            changed = False
            for idx in range(state.size):
                local_field = float(self.weights[idx] @ state)
                if local_field > 0 and state[idx] != 1:
                    state[idx] = 1
                    changed = True
                elif local_field < 0 and state[idx] != -1:
                    state[idx] = -1
                    changed = True
            if not changed:
                break
        return state


def build_dataset() -> Dict[str, np.ndarray]:
    dataset: Dict[str, np.ndarray] = {}
    accepted_patterns: List[np.ndarray] = []
    rng = np.random.default_rng(GLOBAL_SEED)

    while len(dataset) < len(DATASET_LABELS):
        base_field = rng.normal(size=(PATTERN_SIDE, PATTERN_SIDE))
        for _ in range(SMOOTHING_PASSES):
            base_field = _smooth_field(base_field)

        threshold = float(np.median(base_field))
        pattern = np.where(base_field >= threshold, 1, -1).astype(np.int8)

        if abs(int(pattern.sum())) / pattern.size > 0.02:
            continue

        flat = pattern.reshape(-1)
        if any(abs(float(flat @ existing.reshape(-1)) / flat.size) > MAX_PATTERN_CORRELATION for existing in accepted_patterns):
            continue

        label = DATASET_LABELS[len(dataset)]
        if pattern.shape != (PATTERN_SIDE, PATTERN_SIDE):
            raise ValueError(f"Unexpected pattern size for {label}: {pattern.shape}")
        dataset[label] = pattern
        accepted_patterns.append(pattern)

    return dataset


def _smooth_field(field: np.ndarray) -> np.ndarray:
    smoothed = 2.0 * field
    for shift_x in (-1, 0, 1):
        for shift_y in (-1, 0, 1):
            if shift_x == 0 and shift_y == 0:
                continue
            smoothed += np.roll(np.roll(field, shift_x, axis=0), shift_y, axis=1)
    return smoothed


def pattern_to_vector(pattern: np.ndarray) -> np.ndarray:
    return pattern.astype(np.int8).reshape(-1)


def vector_to_pattern(vector: np.ndarray) -> np.ndarray:
    return np.asarray(vector, dtype=np.int8).reshape(PATTERN_SIDE, PATTERN_SIDE)


def disturbance_order(vector_size: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).permutation(vector_size)


def disturb_pattern(vector: np.ndarray, noise_percent: int, order: np.ndarray) -> np.ndarray:
    noisy = vector.copy()
    flips = noise_percent * PIXELS_PER_PERCENT
    if flips <= 0:
        return noisy
    noisy[order[:flips]] *= -1
    return noisy


def exact_match(left: np.ndarray, right: np.ndarray) -> bool:
    return bool(np.array_equal(left, right))


def ensure_output_dirs(root: Path) -> Dict[str, Path]:
    data_dir = root / "output" / "data"
    figure_dir = root / "output" / "figures"
    pattern_dir = figure_dir / "patterns"
    report_dir = root / "output" / "report"

    for path in (data_dir, figure_dir, pattern_dir, report_dir):
        path.mkdir(parents=True, exist_ok=True)

    for file_path in data_dir.glob("*"):
        if file_path.is_file():
            file_path.unlink()
    for file_path in figure_dir.glob("*.png"):
        file_path.unlink()
    for file_path in pattern_dir.glob("*.png"):
        file_path.unlink()

    return {
        "data": data_dir,
        "figures": figure_dir,
        "patterns": pattern_dir,
        "report": report_dir,
    }


def _load_font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def pattern_to_image(pattern: np.ndarray, scale: int = 10) -> Image.Image:
    binary = np.where(pattern > 0, 0, 255).astype(np.uint8)
    image = Image.fromarray(binary, mode="L")
    image = image.resize((pattern.shape[1] * scale, pattern.shape[0] * scale), Image.Resampling.NEAREST)
    return image.convert("RGB")


def _center_text(draw: ImageDraw.ImageDraw, box: Sequence[int], text: str, font: ImageFont.ImageFont, fill: str) -> None:
    left, top, right, bottom = box
    bbox = draw.textbbox((0, 0), text, font=font)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    x_pos = left + (right - left - width) / 2
    y_pos = top + (bottom - top - height) / 2
    draw.text((x_pos, y_pos), text, font=font, fill=fill)


def save_pattern_library(dataset: Dict[str, np.ndarray], pattern_dir: Path) -> None:
    for label, pattern in dataset.items():
        tile = pattern_to_image(pattern, scale=10)
        tile.save(pattern_dir / f"{label}.png")


def save_dataset_grid(dataset: Dict[str, np.ndarray], out_path: Path) -> None:
    cols = 4
    rows = (len(dataset) + cols - 1) // cols
    tile_width = 210
    tile_height = 240
    title_height = 70

    canvas = Image.new("RGB", (cols * tile_width + 50, rows * tile_height + title_height + 30), "white")
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(26)
    body_font = _load_font(18)
    draw.text((25, 20), "Datensatz: 20 native 20x20-Binärmuster", fill="black", font=title_font)

    for index, label in enumerate(DATASET_LABELS):
        row = index // cols
        col = index % cols
        x_pos = 25 + col * tile_width
        y_pos = title_height + row * tile_height
        draw.rectangle((x_pos, y_pos, x_pos + 180, y_pos + 200), outline="#cccccc", width=2)
        image = pattern_to_image(dataset[label], scale=8)
        canvas.paste(image, (x_pos + 10, y_pos + 10))
        _center_text(draw, (x_pos, y_pos + 170, x_pos + 180, y_pos + 200), label, body_font, "black")

    canvas.save(out_path)


def save_reconstruction_grid(cases: Sequence[Dict[str, object]], out_path: Path) -> None:
    cols = 4
    row_height = 180
    title_height = 80
    canvas = Image.new("RGB", (cols * 210 + 50, len(cases) * row_height + title_height + 30), "white")
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(24)
    body_font = _load_font(16)
    small_font = _load_font(14)

    draw.text(
        (25, 20),
        f"Rekonstruktionsbeispiele für das Zielmuster {TARGET_SYMBOL} (Netz mit 10 Trainingsmustern)",
        fill="black",
        font=title_font,
    )
    headers = ["Original", "Gestört", "Rekonstruiert", "Bewertung"]
    for col, header in enumerate(headers):
        x_pos = 25 + col * 210
        _center_text(draw, (x_pos, 45, x_pos + 180, 72), header, body_font, "black")

    for row, case in enumerate(cases):
        y_base = title_height + row * row_height
        draw.text((25, y_base), f"Störung: {case['noise_percent']} % ({case['flipped_pixels']} Pixel)", fill="black", font=body_font)

        original = pattern_to_image(vector_to_pattern(np.asarray(case["original"])), scale=5)
        noisy = pattern_to_image(vector_to_pattern(np.asarray(case["noisy"])), scale=5)
        reconstructed = pattern_to_image(vector_to_pattern(np.asarray(case["reconstructed"])), scale=5)
        images = [original, noisy, reconstructed]
        for col, image in enumerate(images):
            x_pos = 25 + col * 210
            canvas.paste(image, (x_pos + 40, y_base + 30))
            draw.rectangle((x_pos + 40, y_base + 30, x_pos + 139, y_base + 129), outline="#666666", width=1)

        x_pos = 25 + 3 * 210
        draw.rectangle((x_pos + 18, y_base + 50, x_pos + 168, y_base + 115), outline="#666666", width=1)
        status = "exakte Rekonstruktion" if case["match"] else "keine exakte Rekonstruktion"
        color = "#1b5e20" if case["match"] else "#b71c1c"
        _center_text(draw, (x_pos + 22, y_base + 58, x_pos + 164, y_base + 100), status, body_font, color)
        if not case["match"]:
            similarity = case["similarity_percent"]
            _center_text(
                draw,
                (x_pos + 22, y_base + 102, x_pos + 164, y_base + 126),
                f"Ähnlichkeit: {similarity:.1f} %",
                small_font,
                "black",
            )

    canvas.save(out_path)


def save_line_chart(
    series: Dict[str, Sequence[float]],
    x_values: Sequence[int],
    out_path: Path,
    title: str,
    subtitle: str,
) -> None:
    width, height = 1300, 820
    margin_left, margin_right = 100, 280
    margin_top, margin_bottom = 100, 100
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom
    palette = ["#0b57d0", "#c5221f", "#188038", "#f9ab00", "#7e57c2"]

    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(26)
    body_font = _load_font(17)
    small_font = _load_font(15)

    draw.text((margin_left, 24), title, fill="black", font=title_font)
    draw.text((margin_left, 58), subtitle, fill="#555555", font=body_font)

    x_min = min(x_values)
    x_max = max(x_values)

    def x_to_px(x_value: float) -> float:
        fraction = 0.0 if x_max == x_min else (x_value - x_min) / (x_max - x_min)
        return margin_left + fraction * plot_width

    def y_to_px(y_value: float) -> float:
        return margin_top + (1.0 - y_value) * plot_height

    for y_tick in range(0, 101, 10):
        y_value = y_tick / 100.0
        y_pos = y_to_px(y_value)
        draw.line((margin_left, y_pos, margin_left + plot_width, y_pos), fill="#e0e0e0", width=1)
        draw.text((20, y_pos - 8), f"{y_tick} %", fill="black", font=small_font)

    for x_tick in x_values:
        x_pos = x_to_px(x_tick)
        draw.line((x_pos, margin_top, x_pos, margin_top + plot_height), fill="#f0f0f0", width=1)
        bbox = draw.textbbox((0, 0), str(x_tick), font=small_font)
        draw.text((x_pos - (bbox[2] - bbox[0]) / 2, margin_top + plot_height + 12), str(x_tick), fill="black", font=small_font)

    draw.line((margin_left, margin_top, margin_left, margin_top + plot_height), fill="black", width=2)
    draw.line((margin_left, margin_top + plot_height, margin_left + plot_width, margin_top + plot_height), fill="black", width=2)
    draw.text((margin_left + plot_width / 2 - 45, height - 52), "Störung in %", fill="black", font=body_font)
    draw.text((18, margin_top - 26), "Erfolg", fill="black", font=body_font)

    legend_x = margin_left + plot_width + 35
    legend_y = margin_top + 20

    for index, (label, y_values) in enumerate(series.items()):
        color = palette[index % len(palette)]
        points = [(x_to_px(x_val), y_to_px(float(y_val))) for x_val, y_val in zip(x_values, y_values)]
        draw.line(points, fill=color, width=4, joint="curve")
        for x_pos, y_pos in points:
            draw.ellipse((x_pos - 4, y_pos - 4, x_pos + 4, y_pos + 4), fill=color, outline=color)

        draw.line((legend_x, legend_y, legend_x + 40, legend_y), fill=color, width=4)
        draw.text((legend_x + 55, legend_y - 10), label, fill="black", font=body_font)
        legend_y += 34

    canvas.save(out_path)


def save_grouped_bar_chart(
    categories: Sequence[int],
    first_values: Sequence[float],
    second_values: Sequence[float],
    out_path: Path,
    title: str,
    first_label: str,
    second_label: str,
) -> None:
    width, height = 1100, 760
    margin_left, margin_right = 100, 240
    margin_top, margin_bottom = 100, 90
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom
    max_value = max(max(first_values), max(second_values), 1.0)
    upper_limit = max(50, int(np.ceil(max_value / 10.0) * 10))
    step = 10

    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(26)
    body_font = _load_font(17)
    small_font = _load_font(15)
    color_a = "#0b57d0"
    color_b = "#188038"

    draw.text((margin_left, 24), title, fill="black", font=title_font)

    for y_tick in range(0, upper_limit + step, step):
        fraction = y_tick / max(upper_limit, 1.0)
        y_pos = margin_top + plot_height - fraction * plot_height
        draw.line((margin_left, y_pos, margin_left + plot_width, y_pos), fill="#e0e0e0", width=1)
        draw.text((25, y_pos - 8), f"{y_tick} %", fill="black", font=small_font)

    group_width = plot_width / len(categories)
    bar_width = group_width * 0.28

    for index, category in enumerate(categories):
        group_left = margin_left + index * group_width
        x_center = group_left + group_width / 2
        values = [first_values[index], second_values[index]]
        colors = [color_a, color_b]
        labels = [first_label, second_label]
        offsets = [-bar_width * 0.7, bar_width * 0.7]

        for value, color, offset, label in zip(values, colors, offsets, labels):
            x1 = x_center + offset - bar_width / 2
            x2 = x_center + offset + bar_width / 2
            y2 = margin_top + plot_height
            y1 = y2 - (value / max(upper_limit, 1.0)) * plot_height
            draw.rectangle((x1, y1, x2, y2), fill=color, outline=color)
            value_text = f"{value:.1f}"
            bbox = draw.textbbox((0, 0), value_text, font=small_font)
            draw.text((x_center + offset - (bbox[2] - bbox[0]) / 2, y1 - 20), value_text, fill="black", font=small_font)

        label_box = draw.textbbox((0, 0), str(category), font=body_font)
        draw.text((x_center - (label_box[2] - label_box[0]) / 2, margin_top + plot_height + 12), str(category), fill="black", font=body_font)

    draw.line((margin_left, margin_top, margin_left, margin_top + plot_height), fill="black", width=2)
    draw.line((margin_left, margin_top + plot_height, margin_left + plot_width, margin_top + plot_height), fill="black", width=2)

    legend_x = margin_left + plot_width + 35
    legend_y = margin_top + 50
    for color, label in ((color_a, first_label), (color_b, second_label)):
        draw.rectangle((legend_x, legend_y - 8, legend_x + 26, legend_y + 8), fill=color, outline=color)
        draw.text((legend_x + 40, legend_y - 12), label, fill="black", font=body_font)
        legend_y += 36

    canvas.save(out_path)


def compare_similarity(left: np.ndarray, right: np.ndarray) -> float:
    return float(np.mean(left == right) * 100.0)


def evaluate_target(dataset_vectors: Dict[str, np.ndarray]) -> Dict[str, Dict[str, object]]:
    target_vector = dataset_vectors[TARGET_SYMBOL]
    results: Dict[str, Dict[str, object]] = {}

    for size in TRAINING_SIZES:
        active_labels = PATTERN_ORDER[:size]
        network = HopfieldNetwork.from_patterns(np.vstack([dataset_vectors[label] for label in active_labels]))
        success_rates: List[float] = []
        disturbance_orders = [
            disturbance_order(target_vector.size, GLOBAL_SEED + size * 10_000 + trial)
            for trial in range(TARGET_TRIALS)
        ]

        for noise_percent in DETAILED_NOISE_LEVELS:
            successes = 0
            for order in disturbance_orders:
                noisy = disturb_pattern(target_vector, noise_percent, order)
                reconstructed = network.reconstruct(noisy)
                successes += int(exact_match(reconstructed, target_vector))
            success_rates.append(successes / TARGET_TRIALS)

        reliable_threshold = max((noise for noise, rate in zip(DETAILED_NOISE_LEVELS, success_rates) if rate >= 0.5), default=0)
        possible_threshold = max((noise for noise, rate in zip(DETAILED_NOISE_LEVELS, success_rates) if rate > 0.0), default=0)

        results[str(size)] = {
            "labels": active_labels,
            "success_rates": success_rates,
            "reliable_threshold": reliable_threshold,
            "possible_threshold": possible_threshold,
        }

    return results


def build_target_example_cases(dataset_vectors: Dict[str, np.ndarray]) -> List[Dict[str, object]]:
    target_vector = dataset_vectors[TARGET_SYMBOL]
    network = HopfieldNetwork.from_patterns(np.vstack([dataset_vectors[label] for label in PATTERN_ORDER[:10]]))
    cases: List[Dict[str, object]] = []
    order = disturbance_order(target_vector.size, GLOBAL_SEED + 500_000)

    for noise_percent in (0, 10, 20, 30, 40, 50):
        noisy = disturb_pattern(target_vector, noise_percent, order)
        reconstructed = network.reconstruct(noisy)
        cases.append(
            {
                "noise_percent": noise_percent,
                "flipped_pixels": noise_percent * PIXELS_PER_PERCENT,
                "original": target_vector.tolist(),
                "noisy": noisy.tolist(),
                "reconstructed": reconstructed.tolist(),
                "match": exact_match(reconstructed, target_vector),
                "similarity_percent": compare_similarity(reconstructed, target_vector),
            }
        )

    return cases


def evaluate_overall(dataset_vectors: Dict[str, np.ndarray]) -> Dict[str, Dict[str, object]]:
    results: Dict[str, Dict[str, object]] = {}

    for size in TRAINING_SIZES:
        active_labels = PATTERN_ORDER[:size]
        patterns = np.vstack([dataset_vectors[label] for label in active_labels])
        network = HopfieldNetwork.from_patterns(patterns)
        per_pattern_rates: Dict[str, List[float]] = {}
        per_pattern_thresholds: Dict[str, int] = {}

        for label in active_labels:
            target_vector = dataset_vectors[label]
            success_rates: List[float] = []
            disturbance_orders = [
                disturbance_order(target_vector.size, GLOBAL_SEED + size * 100_000 + int(label[1:]) * 1_000 + trial)
                for trial in range(SUMMARY_TRIALS)
            ]

            for noise_percent in SUMMARY_NOISE_LEVELS:
                successes = 0
                for order in disturbance_orders:
                    noisy = disturb_pattern(target_vector, noise_percent, order)
                    reconstructed = network.reconstruct(noisy)
                    successes += int(exact_match(reconstructed, target_vector))
                success_rates.append(successes / SUMMARY_TRIALS)

            per_pattern_rates[label] = success_rates
            per_pattern_thresholds[label] = max(
                (noise for noise, rate in zip(SUMMARY_NOISE_LEVELS, success_rates) if rate >= 0.5),
                default=0,
            )

        rate_matrix = np.array(list(per_pattern_rates.values()), dtype=np.float64)
        mean_rates = np.mean(rate_matrix, axis=0)
        threshold_values = list(per_pattern_thresholds.values())
        zero_noise_index = SUMMARY_NOISE_LEVELS.index(0)
        zero_noise_rates = [rates[zero_noise_index] for rates in per_pattern_rates.values()]
        exact_fixed_points = sum(
            int(network.is_synchronous_fixed_point(dataset_vectors[label]))
            for label in active_labels
        )

        results[str(size)] = {
            "labels": active_labels,
            "mean_success_rates": mean_rates.tolist(),
            "per_pattern_rates": per_pattern_rates,
            "per_pattern_thresholds": per_pattern_thresholds,
            "mean_reliable_threshold": float(np.mean(threshold_values)),
            "min_reliable_threshold": int(np.min(threshold_values)),
            "max_reliable_threshold": int(np.max(threshold_values)),
            "zero_noise_mean_success": float(np.mean(zero_noise_rates)),
            "exact_fixed_points": int(exact_fixed_points),
        }

    return results


def write_csv_files(results: Dict[str, object], data_dir: Path) -> None:
    target_path = data_dir / "target_success_rates.csv"
    with target_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["training_size", "noise_percent", "success_rate"])
        for size, data in results["target_analysis"].items():
            for noise_percent, success_rate in zip(DETAILED_NOISE_LEVELS, data["success_rates"]):
                writer.writerow([size, noise_percent, f"{success_rate:.4f}"])

    overall_path = data_dir / "overall_success_rates.csv"
    with overall_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["training_size", "noise_percent", "mean_success_rate"])
        for size, data in results["overall_analysis"].items():
            for noise_percent, success_rate in zip(SUMMARY_NOISE_LEVELS, data["mean_success_rates"]):
                writer.writerow([size, noise_percent, f"{success_rate:.4f}"])

    threshold_path = data_dir / "threshold_summary.csv"
    with threshold_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "training_size",
                "target_reliable_threshold",
                "target_possible_threshold",
                "overall_mean_reliable_threshold",
                "overall_min_reliable_threshold",
                "overall_max_reliable_threshold",
                "exact_fixed_points",
                "overall_zero_noise_mean_success",
            ]
        )
        for size in map(str, TRAINING_SIZES):
            target_data = results["target_analysis"][size]
            overall_data = results["overall_analysis"][size]
            writer.writerow(
                [
                    size,
                    target_data["reliable_threshold"],
                    target_data["possible_threshold"],
                    f"{overall_data['mean_reliable_threshold']:.2f}",
                    overall_data["min_reliable_threshold"],
                    overall_data["max_reliable_threshold"],
                    overall_data["exact_fixed_points"],
                    f"{overall_data['zero_noise_mean_success']:.2f}",
                ]
            )


def derive_findings(results: Dict[str, object]) -> List[str]:
    target_analysis = results["target_analysis"]
    overall_analysis = results["overall_analysis"]

    first_size = str(TRAINING_SIZES[0])
    last_size = str(TRAINING_SIZES[-1])

    first_target = target_analysis[first_size]["reliable_threshold"]
    last_target = target_analysis[last_size]["reliable_threshold"]
    first_overall = overall_analysis[first_size]["mean_reliable_threshold"]
    last_overall = overall_analysis[last_size]["mean_reliable_threshold"]

    target_trend = "sank" if last_target < first_target else "stieg"
    overall_trend = "sank" if last_overall < first_overall else "stieg"

    best_size = max(TRAINING_SIZES, key=lambda size: overall_analysis[str(size)]["mean_reliable_threshold"])
    worst_size = min(TRAINING_SIZES, key=lambda size: overall_analysis[str(size)]["mean_reliable_threshold"])
    all_fixed_points = all(
        overall_analysis[str(size)]["exact_fixed_points"] == size
        for size in TRAINING_SIZES
    )

    findings = [
        (
            f"Das markante Muster {TARGET_SYMBOL} ließ sich im 10er-Netz zuverlässig bis "
            f"{target_analysis['10']['reliable_threshold']} % Störung rekonstruieren."
        ),
        (
            f"Von {first_size} auf {last_size} gespeicherte Muster {target_trend} die robuste Grenze "
            f"des Zielmusters von {first_target} % auf {last_target} %."
        ),
        (
            f"Im Mittel über alle gelernten Muster {overall_trend} die robuste Rekonstruktionsgrenze "
            f"von {first_overall:.1f} % auf {last_overall:.1f} %."
        ),
        (
            f"Die beste mittlere Robustheit zeigte das Netz mit {best_size} Trainingsmustern, "
            f"die schwachste das Netz mit {worst_size} Trainingsmustern."
        ),
    ]
    if all_fixed_points:
        findings.append(
            "In allen betrachteten Netzen blieben die gespeicherten Muster bei 0 % Störung exakte Fixpunkte."
        )
    else:
        findings.append(
            "Bei den größeren Netzen gingen einzelne gespeicherte Muster bereits bei 0 % Störung als exakte Fixpunkte verloren."
        )
    return findings


def run_experiment(root: Path) -> Dict[str, object]:
    paths = ensure_output_dirs(root)
    dataset = build_dataset()
    dataset_vectors = {label: pattern_to_vector(pattern) for label, pattern in dataset.items()}

    save_pattern_library(dataset, paths["patterns"])
    dataset_grid_path = paths["figures"] / "datensatz_uebersicht.png"
    save_dataset_grid(dataset, dataset_grid_path)

    target_analysis = evaluate_target(dataset_vectors)
    target_series = {f"{size} Trainingsmuster": target_analysis[str(size)]["success_rates"] for size in TRAINING_SIZES}
    target_chart_path = paths["figures"] / "zielsymbol_erfolgsquote.png"
    save_line_chart(
        target_series,
        DETAILED_NOISE_LEVELS,
        target_chart_path,
        f"Exakte Rekonstruktion des Zielmusters {TARGET_SYMBOL}",
        "25 Störversuche pro Störungsniveau; Erfolg = vollständige Wiederherstellung",
    )

    example_cases = build_target_example_cases(dataset_vectors)
    examples_path = paths["figures"] / f"rekonstruktionsbeispiele_{TARGET_SYMBOL.lower()}.png"
    save_reconstruction_grid(example_cases, examples_path)

    overall_analysis = evaluate_overall(dataset_vectors)
    overall_series = {f"{size} Trainingsmuster": overall_analysis[str(size)]["mean_success_rates"] for size in TRAINING_SIZES}
    overall_chart_path = paths["figures"] / "mittlere_erkennungsleistung.png"
    save_line_chart(
        overall_series,
        SUMMARY_NOISE_LEVELS,
        overall_chart_path,
        "Mittlere Erkennungsleistung über alle gespeicherten Muster",
        f"Je Netz {SUMMARY_TRIALS} Störversuche pro Symbol und Störungsniveau; Mittelwert über alle trainierten Muster",
    )

    threshold_chart_path = paths["figures"] / "stoerschwellen_vergleich.png"
    save_grouped_bar_chart(
        TRAINING_SIZES,
        [target_analysis[str(size)]["reliable_threshold"] for size in TRAINING_SIZES],
        [overall_analysis[str(size)]["mean_reliable_threshold"] for size in TRAINING_SIZES],
        threshold_chart_path,
        "Robuste Störschwelle in Abhängigkeit von der Zahl gespeicherter Muster",
        "Zielmuster",
        "Mittelwert",
    )

    results: Dict[str, object] = {
        "metadata": {
            "target_symbol": TARGET_SYMBOL,
            "pattern_side": PATTERN_SIDE,
            "num_patterns": len(PATTERN_ORDER),
            "training_sizes": TRAINING_SIZES,
            "detailed_noise_levels": DETAILED_NOISE_LEVELS,
            "summary_noise_levels": SUMMARY_NOISE_LEVELS,
            "target_trials": TARGET_TRIALS,
            "summary_trials": SUMMARY_TRIALS,
            "pattern_order": PATTERN_ORDER,
            "dataset_labels": DATASET_LABELS,
            "generation_method": "native_20x20_smoothed_random_fields",
            "seed": GLOBAL_SEED,
        },
        "target_analysis": target_analysis,
        "overall_analysis": overall_analysis,
        "example_cases": example_cases,
        "findings": [],
        "paths": {
            "dataset_grid": str(dataset_grid_path.relative_to(root)),
            "target_chart": str(target_chart_path.relative_to(root)),
            "overall_chart": str(overall_chart_path.relative_to(root)),
            "threshold_chart": str(threshold_chart_path.relative_to(root)),
            "reconstruction_examples": str(examples_path.relative_to(root)),
        },
    }
    results["findings"] = derive_findings(results)

    results_path = paths["data"] / "results.json"
    with results_path.open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)

    write_csv_files(results, paths["data"])
    return results
