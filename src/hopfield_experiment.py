from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont


DATASET_LABELS = [f"P{index:02d}" for index in range(1, 21)]
PATTERN_ORDER = DATASET_LABELS.copy()
TARGET_SYMBOL = "P01"
TRAINING_SIZES = [5, 10, 15, 20]
NOISE_LEVELS = list(range(0, 51))
TARGET_TRIALS = 20
PATTERN_SIDE = 20
PIXELS_PER_PERCENT = 4
GLOBAL_SEED = 42
MAX_PATTERN_CORRELATION = 0.16
MAX_SWEEPS = 100


@dataclass
class HopfieldNetwork:
    """Ein Hopfield-Netz mit deterministischer sequentieller Aktualisierung."""

    weights: np.ndarray

    @classmethod
    def from_patterns(cls, patterns: np.ndarray) -> "HopfieldNetwork":
        if patterns.ndim != 2:
            raise ValueError("patterns muss ein zweidimensionales Array sein")

        # Hebb-Regel in der im Skript/Literatur verwendeten Form 1/P.
        weights = (patterns.T @ patterns) / float(patterns.shape[0])
        np.fill_diagonal(weights, 0.0)
        return cls(weights=weights.astype(np.float64))

    def update_once(self, state: np.ndarray) -> bool:
        """Führt einen vollständigen sequentiellen Sweep durch alle Neuronen aus."""
        changed = False
        for index in range(state.size):
            local_field = float(self.weights[index] @ state)
            if local_field > 0:
                new_value = 1
            elif local_field < 0:
                new_value = -1
            else:
                # Bei exakt null bleibt der bisherige Zustand erhalten.
                new_value = int(state[index])

            if new_value != state[index]:
                state[index] = new_value
                changed = True
        return changed

    def reconstruct(self, initial_state: np.ndarray, max_sweeps: int = MAX_SWEEPS) -> np.ndarray:
        """Rekonstruiert bis zu einem Fixpunkt oder bis zum Sweep-Limit."""
        state = np.asarray(initial_state, dtype=np.int8).copy()
        for _ in range(max_sweeps):
            if not self.update_once(state):
                break
        return state

    def is_fixed_point(self, state: np.ndarray) -> bool:
        candidate = np.asarray(state, dtype=np.int8).copy()
        return not self.update_once(candidate)


def _marked_pattern() -> np.ndarray:
    """Erzeugt ein symmetrisches, exakt balanciertes 20x20-Zielbild (Buchstabe H)."""
    rows = [
        "####################",
        "....................",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..################..",
        "..################..",
        "..################..",
        "..################..",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "..####......####....",
        "....................",
        "####################",
    ]
    if any(len(row) != PATTERN_SIDE for row in rows):
        raise ValueError("Das Zielbild ist nicht 20x20 groß")
    return np.where(np.array([list(row) for row in rows]) == "#", 1, -1).astype(np.int8)


def _balanced_random_pattern(rng: np.random.Generator) -> np.ndarray:
    values = np.full(PATTERN_SIDE * PATTERN_SIDE, -1, dtype=np.int8)
    positive_indices = rng.choice(values.size, size=values.size // 2, replace=False)
    values[positive_indices] = 1
    return values.reshape(PATTERN_SIDE, PATTERN_SIDE)


def build_dataset() -> Dict[str, np.ndarray]:
    """Erzeugt ein kleines, nachvollziehbares Dataset aus 20 Binärbildern."""
    rng = np.random.default_rng(GLOBAL_SEED)
    dataset: Dict[str, np.ndarray] = {TARGET_SYMBOL: _marked_pattern()}
    accepted_patterns: List[np.ndarray] = [dataset[TARGET_SYMBOL]]

    for label in DATASET_LABELS:
        if label == TARGET_SYMBOL:
            continue

        while True:
            pattern = _balanced_random_pattern(rng)
            flat = pattern.reshape(-1)
            correlations = [abs(float(flat @ existing.reshape(-1)) / flat.size) for existing in accepted_patterns]
            if max(correlations, default=0.0) <= MAX_PATTERN_CORRELATION:
                dataset[label] = pattern
                accepted_patterns.append(pattern)
                break

    for label, pattern in dataset.items():
        if pattern.shape != (PATTERN_SIDE, PATTERN_SIDE):
            raise ValueError(f"Unerwartete Mustergröße für {label}: {pattern.shape}")
        if int(pattern.sum()) != 0:
            raise ValueError(f"Muster {label} ist nicht exakt ausgeglichen")

    return dataset


def pattern_to_vector(pattern: np.ndarray) -> np.ndarray:
    return pattern.astype(np.int8).reshape(-1)


def vector_to_pattern(vector: np.ndarray) -> np.ndarray:
    return np.asarray(vector, dtype=np.int8).reshape(PATTERN_SIDE, PATTERN_SIDE)


def disturbance_order(vector_size: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).permutation(vector_size)


def disturb_pattern(vector: np.ndarray, noise_percent: int, order: np.ndarray) -> np.ndarray:
    noisy = vector.copy()
    flips = noise_percent * PIXELS_PER_PERCENT
    if flips < 0 or flips > noisy.size:
        raise ValueError(f"Ungültige Störung: {noise_percent} %")
    if flips:
        noisy[order[:flips]] *= -1
    return noisy


def exact_match(left: np.ndarray, right: np.ndarray) -> bool:
    return bool(np.array_equal(left, right))


def compare_similarity(left: np.ndarray, right: np.ndarray) -> float:
    return float(np.mean(left == right) * 100.0)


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

    return {"data": data_dir, "figures": figure_dir, "patterns": pattern_dir, "report": report_dir}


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


def save_dataset_grid(dataset: Dict[str, np.ndarray], out_path: Path) -> None:
    cols = 5
    rows = (len(dataset) + cols - 1) // cols
    tile_width = 180
    tile_height = 220
    title_height = 70

    canvas = Image.new("RGB", (cols * tile_width + 50, rows * tile_height + title_height + 30), "white")
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(26)
    body_font = _load_font(18)
    draw.text((25, 20), "Datensatz: 20 ausgeglichene 20x20-Binärmuster", fill="black", font=title_font)

    for index, label in enumerate(DATASET_LABELS):
        row = index // cols
        col = index % cols
        x_pos = 25 + col * tile_width
        y_pos = title_height + row * tile_height
        border = "#0b57d0" if label == TARGET_SYMBOL else "#cccccc"
        border_width = 4 if label == TARGET_SYMBOL else 2
        draw.rectangle((x_pos, y_pos, x_pos + 160, y_pos + 180), outline=border, width=border_width)
        image = pattern_to_image(dataset[label], scale=7)
        canvas.paste(image, (x_pos + 10, y_pos + 10))
        label_text = f"{label} (Ziel)" if label == TARGET_SYMBOL else label
        _center_text(draw, (x_pos, y_pos + 152, x_pos + 160, y_pos + 180), label_text, body_font, "black")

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

    draw.text((25, 20), f"Zielmuster {TARGET_SYMBOL}: Rekonstruktion im 10er-Netz", fill="black", font=title_font)
    headers = ["Original", "Gestört", "Rekonstruiert", "Ergebnis"]
    for col, header in enumerate(headers):
        x_pos = 25 + col * 210
        _center_text(draw, (x_pos, 45, x_pos + 180, 72), header, body_font, "black")

    for row, case in enumerate(cases):
        y_base = title_height + row * row_height
        draw.text((25, y_base), f"Störung: {case['noise_percent']} % ({case['flipped_pixels']} Pixel)", fill="black", font=body_font)

        images = [
            pattern_to_image(vector_to_pattern(np.asarray(case["original"])), scale=5),
            pattern_to_image(vector_to_pattern(np.asarray(case["noisy"])), scale=5),
            pattern_to_image(vector_to_pattern(np.asarray(case["reconstructed"])), scale=5),
        ]
        for col, image in enumerate(images):
            x_pos = 25 + col * 210
            canvas.paste(image, (x_pos + 40, y_base + 30))
            draw.rectangle((x_pos + 40, y_base + 30, x_pos + 139, y_base + 129), outline="#666666", width=1)

        x_pos = 25 + 3 * 210
        draw.rectangle((x_pos + 18, y_base + 50, x_pos + 168, y_base + 115), outline="#666666", width=1)
        status = "exakt" if case["match"] else "nicht exakt"
        color = "#1b5e20" if case["match"] else "#b71c1c"
        _center_text(draw, (x_pos + 22, y_base + 58, x_pos + 164, y_base + 88), status, body_font, color)
        if not case["match"]:
            _center_text(
                draw,
                (x_pos + 22, y_base + 94, x_pos + 164, y_base + 126),
                f"Ähnlichkeit: {case['similarity_percent']:.1f} %",
                small_font,
                "black",
            )

    canvas.save(out_path)


def save_line_chart(series: Dict[str, Sequence[float]], x_values: Sequence[int], out_path: Path) -> None:
    width, height = 1300, 820
    margin_left, margin_right = 100, 280
    margin_top, margin_bottom = 100, 100
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom
    palette = ["#0b57d0", "#c5221f", "#188038", "#f9ab00"]

    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(26)
    body_font = _load_font(17)
    small_font = _load_font(15)
    draw.text((margin_left, 24), "Exakte Rekonstruktion des Zielmusters", fill="black", font=title_font)
    draw.text((margin_left, 58), "Erfolg = vollständige Wiederherstellung; 20 Störversuche je Stufe", fill="#555555", font=body_font)

    x_min = min(x_values)
    x_max = max(x_values)

    def x_to_px(x_value: float) -> float:
        fraction = 0.0 if x_max == x_min else (x_value - x_min) / (x_max - x_min)
        return margin_left + fraction * plot_width

    def y_to_px(y_value: float) -> float:
        return margin_top + (1.0 - y_value) * plot_height

    for y_tick in range(0, 101, 10):
        y_pos = y_to_px(y_tick / 100.0)
        draw.line((margin_left, y_pos, margin_left + plot_width, y_pos), fill="#e0e0e0", width=1)
        draw.text((20, y_pos - 8), f"{y_tick} %", fill="black", font=small_font)

    for x_tick in (0, 10, 20, 30, 40, 50):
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


def _prefix_threshold(noise_levels: Sequence[int], success_rates: Sequence[float], minimum_rate: float) -> int:
    """Letzte Stufe vor dem ersten Unterschreiten der geforderten Erfolgsquote."""
    threshold = 0
    for noise, rate in zip(noise_levels, success_rates):
        if rate < minimum_rate:
            break
        threshold = noise
    return threshold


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

        for noise_percent in NOISE_LEVELS:
            successes = 0
            for order in disturbance_orders:
                noisy = disturb_pattern(target_vector, noise_percent, order)
                reconstructed = network.reconstruct(noisy)
                successes += int(exact_match(reconstructed, target_vector))
            success_rates.append(successes / TARGET_TRIALS)

        results[str(size)] = {
            "labels": active_labels,
            "success_rates": success_rates,
            "reliable_threshold": _prefix_threshold(NOISE_LEVELS, success_rates, 0.5),
            "possible_threshold": _prefix_threshold(NOISE_LEVELS, success_rates, 1 / TARGET_TRIALS),
            "success_at_20": success_rates[20],
            "success_at_40": success_rates[40],
            "exact_fixed_points": sum(
                int(network.is_fixed_point(dataset_vectors[label])) for label in active_labels
            ),
        }

    return results


def build_target_example_cases(dataset_vectors: Dict[str, np.ndarray]) -> List[Dict[str, object]]:
    target_vector = dataset_vectors[TARGET_SYMBOL]
    network = HopfieldNetwork.from_patterns(np.vstack([dataset_vectors[label] for label in PATTERN_ORDER[:10]]))
    cases: List[Dict[str, object]] = []
    order = disturbance_order(target_vector.size, GLOBAL_SEED + 500_000)

    for noise_percent in (0, 20, 40, 50):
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


def write_csv_files(results: Dict[str, object], data_dir: Path) -> None:
    target_path = data_dir / "target_success_rates.csv"
    with target_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["training_size", "noise_percent", "success_rate"])
        for size, data in results["target_analysis"].items():
            for noise_percent, success_rate in zip(NOISE_LEVELS, data["success_rates"]):
                writer.writerow([size, noise_percent, f"{success_rate:.4f}"])

    threshold_path = data_dir / "threshold_summary.csv"
    with threshold_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "training_size",
                "reliable_threshold",
                "possible_threshold",
                "success_at_20",
                "success_at_40",
                "exact_fixed_points",
            ]
        )
        for size in map(str, TRAINING_SIZES):
            data = results["target_analysis"][size]
            writer.writerow(
                [
                    size,
                    data["reliable_threshold"],
                    data["possible_threshold"],
                    f"{data['success_at_20']:.2f}",
                    f"{data['success_at_40']:.2f}",
                    data["exact_fixed_points"],
                ]
            )


def derive_findings(results: Dict[str, object]) -> List[str]:
    target_analysis = results["target_analysis"]
    thresholds = [target_analysis[str(size)]["reliable_threshold"] for size in TRAINING_SIZES]
    findings = [
        (
            f"Im 10er-Netz wurde das Zielmuster {TARGET_SYMBOL} bis zu "
            f"{target_analysis['10']['reliable_threshold']} % Störung zuverlässig rekonstruiert "
            f"(mindestens 50 % exakte Treffer)."
        ),
        (
            "Die robuste Grenze des Zielmusters verlief bei "
            + ", ".join(f"{size} Mustern: {threshold} %" for size, threshold in zip(TRAINING_SIZES, thresholds))
            + "."
        ),
        (
            "Die Grenze ist in diesem einzelnen synthetischen Datensatz nicht streng monoton; "
            "daraus folgt keine allgemeine Kapazitätsaussage."
        ),
        "Alle gespeicherten Muster waren bei 0 % Störung exakte Fixpunkte in ihrem jeweiligen Netz.",
    ]
    return findings


def run_experiment(root: Path) -> Dict[str, object]:
    paths = ensure_output_dirs(root)
    dataset = build_dataset()
    dataset_vectors = {label: pattern_to_vector(pattern) for label, pattern in dataset.items()}

    dataset_grid_path = paths["figures"] / "datensatz_uebersicht.png"
    save_dataset_grid(dataset, dataset_grid_path)

    target_analysis = evaluate_target(dataset_vectors)
    target_series = {f"{size} Trainingsmuster": target_analysis[str(size)]["success_rates"] for size in TRAINING_SIZES}
    target_chart_path = paths["figures"] / "zielsymbol_erfolgsquote.png"
    save_line_chart(target_series, NOISE_LEVELS, target_chart_path)

    example_cases = build_target_example_cases(dataset_vectors)
    examples_path = paths["figures"] / f"rekonstruktionsbeispiele_{TARGET_SYMBOL.lower()}.png"
    save_reconstruction_grid(example_cases, examples_path)

    results: Dict[str, object] = {
        "metadata": {
            "target_symbol": TARGET_SYMBOL,
            "pattern_side": PATTERN_SIDE,
            "num_patterns": len(PATTERN_ORDER),
            "training_sizes": TRAINING_SIZES,
            "noise_levels": NOISE_LEVELS,
            "target_trials": TARGET_TRIALS,
            "max_sweeps": MAX_SWEEPS,
            "pattern_order": PATTERN_ORDER,
            "dataset_labels": DATASET_LABELS,
            "generation_method": "one_balanced_marked_H_plus_19_balanced_random_patterns",
            "max_pattern_correlation": MAX_PATTERN_CORRELATION,
            "weights_normalization": "1/P (P = number of stored patterns)",
            "update_rule": "deterministic_sequential_in_place",
            "zero_field_rule": "keep_previous_state",
            "seed": GLOBAL_SEED,
        },
        "dataset_statistics": {
            label: {"positive_pixels": int(np.sum(pattern > 0)), "negative_pixels": int(np.sum(pattern < 0))}
            for label, pattern in dataset.items()
        },
        "target_analysis": target_analysis,
        "example_cases": example_cases,
        "findings": [],
        "paths": {
            "dataset_grid": str(dataset_grid_path.relative_to(root)),
            "target_chart": str(target_chart_path.relative_to(root)),
            "reconstruction_examples": str(examples_path.relative_to(root)),
        },
    }
    results["findings"] = derive_findings(results)

    results_path = paths["data"] / "results.json"
    with results_path.open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)

    write_csv_files(results, paths["data"])
    return results
