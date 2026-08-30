from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    try:
        from src.hopfield_experiment import run_experiment
        from src.report_builder import build_report
    except ModuleNotFoundError as exc:
        print(f"Fehlende Python-Abhaengigkeit: {exc.name}")
        print("Installiere zuerst die benoetigten Pakete mit:")
        print("python -m pip install -r requirements.txt")
        raise SystemExit(1)

    results = run_experiment(root)
    report_paths = build_report(root, results)

    summary_path = root / "output" / "data" / "run_summary.json"
    relative_report_paths = {
        key: (str(Path(value).relative_to(root)) if value else None)
        for key, value in report_paths.items()
    }
    summary = {
        "report": relative_report_paths,
        "results_json": "output/data/results.json",
        "figures_dir": "output/figures",
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Experiment abgeschlossen.")
    print(f"DOCX: {report_paths['docx']}")
    if report_paths["pdf"]:
        print(f"PDF: {report_paths['pdf']}")
        print(f"PDF (Projektstamm): {report_paths['root_pdf']}")
    else:
        print("PDF: keine Konvertierung moeglich")


if __name__ == "__main__":
    main()
