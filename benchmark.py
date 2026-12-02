"""
Latency benchmark for the local Stable Diffusion engine.

Measures the same pipeline the API uses (StableDiffusionPipeline.from_single_file)
in three configurations, so the effect of each optimisation is visible:

  A. baseline   - FP16, the checkpoint's stock PNDM scheduler, 50 steps
                  (diffusers defaults; FP32 runs out of memory on a 6 GB GPU)
  B. served     - FP16, DPM-Solver++ multistep scheduler, 30 steps
                  (the API's default settings)
  C. fast       - FP16, DPM-Solver++ multistep scheduler, 20 steps

Usage:
    python benchmark.py --checkpoint models/checkpoints/<model>.safetensors

Writes docs/benchmark/results.json, docs/benchmark/results.md and sample images
from the served configuration to docs/benchmark/samples/.
"""
import argparse
import gc
import json
import os
import statistics
import time
from datetime import datetime

import torch
from diffusers import DPMSolverMultistepScheduler, StableDiffusionPipeline

OUT_DIR = os.path.join("docs", "benchmark")
SAMPLES_DIR = os.path.join(OUT_DIR, "samples")

PROMPTS = [
    "a small autonomous robot on a wooden desk, warm cinematic lighting, highly detailed",
    "futuristic city skyline at dusk, neon reflections on wet streets, wide angle",
    "a cozy cabin in a snowy pine forest at night, aurora in the sky",
    "macro photo of a circuit board with glowing blue traces, shallow depth of field",
]
NEGATIVE = "blurry, low quality, watermark, text"


def sync():
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def load(checkpoint, dtype):
    t0 = time.perf_counter()
    pipe = StableDiffusionPipeline.from_single_file(checkpoint, torch_dtype=dtype, load_safety_checker=False)
    pipe = pipe.to("cuda")
    pipe.set_progress_bar_config(disable=True)
    sync()
    return pipe, time.perf_counter() - t0


def timed_runs(pipe, steps, runs, seed, save_prefix=None):
    times = []
    # Warm-up run: excluded, it pays one-off CUDA kernel compilation costs.
    pipe(PROMPTS[0], negative_prompt=NEGATIVE, num_inference_steps=steps, guidance_scale=7.0,
         generator=torch.Generator("cuda").manual_seed(seed))
    for i in range(runs):
        prompt = PROMPTS[i % len(PROMPTS)]
        sync()
        t0 = time.perf_counter()
        image = pipe(prompt, negative_prompt=NEGATIVE, num_inference_steps=steps, guidance_scale=7.0,
                     generator=torch.Generator("cuda").manual_seed(seed + i)).images[0]
        sync()
        times.append(time.perf_counter() - t0)
        if save_prefix:
            image.save(os.path.join(SAMPLES_DIR, f"{save_prefix}_{i + 1}.png"))
    return times


def free(pipe):
    del pipe
    gc.collect()
    torch.cuda.empty_cache()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--runs", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    os.makedirs(SAMPLES_DIR, exist_ok=True)
    configs = [
        ("A. baseline (PNDM, 50 steps)", torch.float16, None, 50, None),
        ("B. served (DPM-Solver++, 30 steps)", torch.float16, "dpm", 30, "sample"),
        ("C. fast (DPM-Solver++, 20 steps)", torch.float16, "dpm", 20, None),
    ]

    results = []
    for name, dtype, scheduler, steps, prefix in configs:
        print(f"\n== {name}")
        pipe, load_s = load(args.checkpoint, dtype)
        if scheduler == "dpm":
            pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
        times = timed_runs(pipe, steps, args.runs, args.seed, prefix)
        peak_gb = torch.cuda.max_memory_allocated() / 1024**3
        torch.cuda.reset_peak_memory_stats()
        row = {
            "config": name,
            "steps": steps,
            "load_s": round(load_s, 2),
            "mean_s": round(statistics.mean(times), 2),
            "min_s": round(min(times), 2),
            "max_s": round(max(times), 2),
            "peak_vram_gb": round(peak_gb, 2),
        }
        print(row)
        results.append(row)
        free(pipe)

    base = results[0]["mean_s"]
    for r in results:
        r["latency_cut_vs_baseline_pct"] = round((1 - r["mean_s"] / base) * 100, 1)

    meta = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "resolution": "512x512",
        "runs_per_config": args.runs,
        "checkpoint": os.path.basename(args.checkpoint),
    }
    with open(os.path.join(OUT_DIR, "results.json"), "w") as f:
        json.dump({"meta": meta, "results": results}, f, indent=2)

    lines = [
        f"GPU: {meta['gpu']} | PyTorch {meta['torch']} | {meta['resolution']} | "
        f"{args.runs} timed runs per config after 1 warm-up",
        "",
        "| Configuration | Steps | Mean (s) | Min-Max (s) | Peak VRAM (GB) | Latency cut vs baseline |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(f"| {r['config']} | {r['steps']} | {r['mean_s']} | {r['min_s']}-{r['max_s']} | "
                     f"{r['peak_vram_gb']} | {r['latency_cut_vs_baseline_pct']}% |")
    with open(os.path.join(OUT_DIR, "results.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()
