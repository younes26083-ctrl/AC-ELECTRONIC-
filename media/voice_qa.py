"""Smoke test / local generator for bilingual AC GlobalShop voiceovers.
No paid API, credentials, publishing or product claims.
"""
import hashlib, json, wave, argparse
from pathlib import Path
from huggingface_hub import hf_hub_download
from piper import PiperVoice

VOICES = {
 "de": ("Thorsten-Voice/Piper-Thorsten-CC0", "onnx/de_DE-thorsten_cc0-medium.onnx",
        "CC0; https://huggingface.co/Thorsten-Voice/Piper-Thorsten-CC0",
        "Online einkaufen beginnt mit dem richtigen Vergleich. AC GlobalShop ist in Vorbereitung. Unser Ziel: Angebote und Gesamtpreise inklusive Versand auf einen Blick. Entdecke die Idee hinter AC GlobalShop."),
 "en": ("rhasspy/piper-voices", "en/en_US/ljspeech/high/en_US-ljspeech-high.onnx",
        "LJ Speech public-domain dataset; https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/high/MODEL_CARD",
        "Smarter shopping starts with the right comparison. AC GlobalShop is coming soon. Our goal: compare merchant offers and total prices, including delivery, in one place. Discover the idea behind AC GlobalShop.")
}
def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
def render(language, folder):
    repo, model, license_note, script = VOICES[language]
    model_path = hf_hub_download(repo, model)
    config_path = hf_hub_download(repo, model + ".json")
    # HF snapshot commit is captured for reproducibility. No different model is used as fallback.
    assert Path(model_path).parent == Path(config_path).parent, "Mismatched model and configuration"
    voice = PiperVoice.load(model_path, config_path=config_path)
    output = folder / ("voice-" + language + ".wav")
    with wave.open(str(output), "wb") as file:
        voice.synthesize_wav(script, file)
    with wave.open(str(output), "rb") as file:
        seconds = file.getnframes() / file.getframerate()
        rate = file.getframerate()
        assert 8 <= seconds <= 29, f"Unexpected narration length: {seconds}"
        assert rate >= 16000, f"Unexpected sample rate: {rate}"
        assert file.getsampwidth() == 2, "Expected 16-bit PCM"
    return {"language": language, "seconds": round(seconds, 2), "sample_rate": rate,
            "model_source": repo + "/" + model, "model_sha256": digest(model_path),
            "config_sha256": digest(config_path), "audio_sha256": digest(output),
            "license_reference": license_note, "creative_review": "required"}
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="voice-output")
    p.add_argument("--language", choices=["de", "en", "both"], default="both")
    a = p.parse_args()
    folder = Path(a.out)
    folder.mkdir(parents=True, exist_ok=True)
    reports = [render(lang, folder) for lang in (VOICES if a.language == "both" else [a.language])]
    (folder / "voice-report.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    print(json.dumps(reports, indent=2))
