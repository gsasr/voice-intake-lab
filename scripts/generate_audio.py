"""Synthesize only the versioned fictional demo scripts with a local Piper voice."""
import argparse
import json
import wave
from pathlib import Path

from piper_tts import PiperVoice

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Local pt_BR-faber-medium.onnx and companion config")
    args = parser.parse_args()
    scenarios = json.loads((ROOT / "demo/cenarios.json").read_text(encoding="utf-8"))
    voice = PiperVoice.load(args.model)
    destination = ROOT / "demo/audio"
    destination.mkdir(exist_ok=True)
    for case in scenarios:
        target = destination / (case["id"] + ".wav")
        with wave.open(str(target), "wb") as output:
            voice.synthesize_wav(case["transcript"], output)
        with wave.open(str(target), "rb") as audio:
            print(f"{target.name}: {audio.getnframes() / audio.getframerate():.2f} s")


if __name__ == "__main__":
    main()
