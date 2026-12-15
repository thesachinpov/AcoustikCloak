#!/usr/bin/env python3
"""AcoustiCloak CLI: virtual microphone engine, monitor mode, and no-hardware demo."""
import argparse
import sys
import time

from acousticloak import audio_io
from acousticloak.engine import AcoustiCloakEngine, EngineError


def main() -> int:
    parser = argparse.ArgumentParser(description="AcoustiCloak real-time virtual microphone engine")
    parser.add_argument("--list", action="store_true", help="List audio devices and exit")
    parser.add_argument("--in-dev", type=int, default=None, help="Input microphone device index")
    parser.add_argument("--out-dev", type=int, default=None, help="Output device index (CABLE Input)")
    parser.add_argument("--monitor", action="store_true", help="Default mic -> default speakers (wear headphones)")
    parser.add_argument("--demo", action="store_true", help="Run on built-in synthetic audio (no mic needed)")
    parser.add_argument("--demo-clone", action="store_true", help="Demo the synthetic-voice defense")
    parser.add_argument("--voice-defense", action="store_true", help="Enable voice-clone defense (remote stream)")
    parser.add_argument("--threshold", type=float, default=None, help="CNN confidence threshold (default 0.80)")
    parser.add_argument("--weights", default=None, help="Path to a custom acoustic_cnn.pt")
    parser.add_argument("--seconds", type=float, default=None, help="Stop automatically after N seconds")
    args = parser.parse_args()

    if args.list:
        try:
            print(audio_io.format_devices())
        except audio_io.AudioError as exc:
            print(exc)
            return 1
        return 0

    kwargs = {"weights": args.weights} if args.weights else {}
    engine = AcoustiCloakEngine(**kwargs)
    if args.threshold is not None:
        engine.params.update(confidence_threshold=args.threshold)
    if args.voice_defense:
        engine.params.update(voice_defense=True)

    try:
        if args.demo or args.demo_clone:
            engine.start_demo("clone" if args.demo_clone else "typing")
        else:
            engine.start_live(args.in_dev, args.out_dev, monitor=args.monitor)
    except EngineError as exc:
        print(f"ERROR: {exc}")
        return 1

    print("=== AcoustiCloak Engine Active ===")
    for key, value in engine.devices.items():
        print(f"{key.capitalize():8s}: {value}")
    if engine.mode == "virtual_mic":
        print("Next: choose 'CABLE Output (VB-Audio Virtual Cable)' as the microphone in Zoom/Discord/Meet.")
    print("Press Ctrl+C to stop.\n")

    start = time.time()
    last_jam = 0
    last_voice = 0
    try:
        while True:
            time.sleep(0.1)
            snap = engine.snapshot()
            if engine.interventions != last_jam:
                new = engine.interventions - last_jam
                last_jam = engine.interventions
                print(f"\n[AI JAMMING] +{new} keystroke frame(s), total {last_jam} | peak conf "
                      f"{snap['key_conf'] * 100:.1f}% | latency {engine.avg_latency_ms:.2f} ms")
            if engine.voice_interventions != last_voice:
                last_voice = engine.voice_interventions
                print(f"\n[VOICE DEFENSE] synthetic voice score {snap['synth_score']:.2f} | frames filtered {last_voice}")
            print(f"Live | peak rms {snap['peak_rms']:.5f} | key conf {snap['key_conf'] * 100:5.1f}% | "
                  f"synth {snap['synth_score']:.2f} | latency {snap['latency_mean_ms']:.2f} ms   ", end="\r", flush=True)
            if args.seconds and time.time() - start >= args.seconds:
                break
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop()
    print(f"\nStopped. Frames: {engine.frames}  keystroke interventions: {engine.interventions}  "
          f"voice interventions: {engine.voice_interventions}  xruns: {engine.xruns}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
