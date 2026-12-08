"""Measure ASR and extraction on the five fictional recordings in the repo."""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from copy import deepcopy
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voice_intake.config import Settings  # noqa: E402
from voice_intake.extraction import OllamaLLMClient, StructuredExtractor  # noqa: E402
from voice_intake.transcription import WhisperLocalBackend  # noqa: E402


def tokens(value: str) -> list[str]:
    plain = "".join(char for char in unicodedata.normalize("NFD", value.lower())
                    if unicodedata.category(char) != "Mn")
    return re.findall(r"[a-z0-9]+", plain)


def word_errors(reference: list[str], observed: list[str]) -> int:
    previous = list(range(len(observed) + 1))
    for i, expected in enumerate(reference, start=1):
        row = [i]
        for j, word in enumerate(observed, start=1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j - 1] + (word != expected)))
        previous = row
    return previous[-1]


def expected_fields(scenario: dict) -> dict:
    expected = {key: value for key, value in scenario["draft"].items() if value is not None}
    if scenario["id"] == "schema":
        expected["quantidade"] = 3
    return expected


def assess_fields(output: dict, expected: dict, uncertain: set[str]) -> dict:
    candidate = {key: value for key, value in output.items() if key != "campos_incertos" and value is not None}
    correct = 0
    for key, value in candidate.items():
        target = expected.get(key)
        if isinstance(value, str) and isinstance(target, str):
            correct += tokens(value) == tokens(target)
        else:
            correct += value == target
    marked = set(output.get("campos_incertos", []))
    return {
        "correct_fields": correct, "expected_fields": len(expected), "predicted_fields": len(candidate),
        "uncertainty_expected": len(uncertain), "uncertainty_recalled": len(uncertain & marked),
        "uncertainty_predicted": len(marked),
        "unknowns_left_empty": len(uncertain - candidate.keys()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whisper", default="tiny")
    parser.add_argument("--ollama", default="qwen2.5:0.5b")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--transcribe-only", action="store_true")
    args = parser.parse_args()
    scenarios = json.loads((ROOT / "demo/cenarios.json").read_text(encoding="utf-8"))
    final = json.loads((ROOT / "schemas/registro_acao.json").read_text(encoding="utf-8"))
    draft = deepcopy(final)
    draft["title"] = "Rascunho de ação. Marque responsáveis e prazos duvidosos em campos_incertos e deixe esses valores nulos."
    draft["required"] = ["tipo", "acao", "campos_incertos"]
    for key in ("responsavel", "prazo"):
        draft["properties"][key]["type"] = ["string", "null"]
    draft["properties"]["campos_incertos"] = {
        "description": "Marque cada campo ausente ou ambíguo. Não escolha por conta própria.",
        "type": "array", "uniqueItems": True, "items": {"enum": ["responsavel", "prazo", "quantidade"]},
    }
    settings = Settings(ollama_model=args.ollama, ollama_port=args.port, max_extraction_attempts=2)
    whisper = WhisperLocalBackend(args.whisper, settings=settings)
    start = perf_counter()
    whisper._obter_modelo()
    print(json.dumps({"whisper": args.whisper, "device": "cpu", "compute_type": "int8",
                      "ollama": None if args.transcribe_only else args.ollama,
                      "model_load_seconds": round(perf_counter() - start, 3)}), flush=True)
    engine = StructuredExtractor(OllamaLLMClient(settings, schema=draft), settings=settings)
    results = []
    for scenario in scenarios:
        sample = ROOT / "demo/audio" / (scenario["id"] + ".wav")
        start = perf_counter()
        transcript = whisper.transcribe(sample, language="pt")
        known = tokens(scenario["transcript"])
        row = {"id": scenario["id"], "transcript": transcript, "words": len(known),
               "word_errors": word_errors(known, tokens(transcript)),
               "transcription_seconds": round(perf_counter() - start, 3)}
        if not args.transcribe_only:
            start = perf_counter()
            try:
                output = engine.extract(transcript, draft)
                row.update(extraction_valid=True, extraction=output,
                           **assess_fields(output, expected_fields(scenario),
                                           {item["field"] for item in scenario["issues"]}))
            except Exception as exc:
                row.update(extraction_valid=False, failure=type(exc).__name__,
                           **assess_fields({}, expected_fields(scenario),
                                           {item["field"] for item in scenario["issues"]}))
            row.update(extraction_seconds=round(perf_counter() - start, 3), attempts=engine.last_attempts)
        results.append(row)
        print(json.dumps(row, ensure_ascii=True), flush=True)
    summary = {"rows": len(results), "words": sum(row["words"] for row in results),
               "word_errors": sum(row["word_errors"] for row in results)}
    if not args.transcribe_only:
        for field in ("correct_fields", "expected_fields", "predicted_fields",
                      "uncertainty_expected", "uncertainty_recalled", "uncertainty_predicted",
                      "unknowns_left_empty", "extraction_valid"):
            summary[field] = sum(row[field] for row in results)
    print(json.dumps({"summary": summary}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
