<div align="center">

# ✨ DreamStream

### A local + cloud Stable Diffusion inference engine that runs on a 6 GB laptop GPU

**FastAPI · PyTorch · Hugging Face Diffusers · CUDA · React · WebSockets**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-CUDA_FP16-EE4C2C?logo=pytorch&logoColor=white)
![Diffusers](https://img.shields.io/badge/🤗_Diffusers-SD_1.5-FFD21E)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_+_WebSocket-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React_19-Vite-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-history-003B57?logo=sqlite&logoColor=white)

<!-- DEMO VIDEO: add a link or GIF here -->

<img src="docs/screenshots/ui_local_result.png" width="900" alt="DreamStream generating an image locally on the GPU"/>

</div>

---

## 🎯 What it does

DreamStream turns a consumer GPU into a private text-to-image studio, and falls back to the cloud when no GPU is available.

| | |
|---|---|
| 🖥️ **Local mode** | Runs any Stable Diffusion 1.5 `.safetensors` checkpoint on your own GPU in **FP16** with the **DPM-Solver++** scheduler |
| ☁️ **Cloud mode** | Calls the Stability AI SD3 API, with style presets and 9 validated aspect ratios |
| 🧩 **Hot-swappable LoRA** | Load or remove LoRA adapters per request without restarting the server |
| 📡 **Live progress** | Every denoising step streams to the browser over a **WebSocket** |
| ⚡ **Pipeline cache** | The loaded model stays in VRAM between requests; it only reloads when the checkpoint or LoRA changes |
| 🗂️ **History** | Every generation (prompt, seed, steps, CFG, model) is logged to **SQLite** and saved to disk |

---

## ⚡ Benchmarks: measured, not estimated

Measured with [`benchmark.py`](benchmark.py) on an **NVIDIA RTX 3050 6 GB Laptop GPU**, PyTorch 2.13 (CUDA 13), 512×512, 4 timed runs per configuration after a warm-up run.

| Configuration | Steps | Mean latency | Range | Faster than baseline |
|---|---|---|---|---|
| Baseline: diffusers defaults (PNDM scheduler) | 50 | 11.41 s | 11.20 – 11.65 s | — |
| **Served default: DPM-Solver++** | **30** | **7.10 s** | 7.04 – 7.15 s | **37.8 %** |
| **Fast preset: DPM-Solver++** | **20** | **4.93 s** | 4.88 – 4.98 s | **56.8 %** |

**What the profiling showed**
- The UNet denoising loop is almost the whole cost, so latency scales linearly with step count. A multistep solver that converges in 20–30 steps instead of 50 is the biggest single win.
- **FP32 does not fit in 6 GB.** It runs out of memory even with attention and VAE slicing, so FP16 weights are what make local inference possible on this class of GPU at all.
- Model load from disk is about 2.5 s. Caching the pipeline between requests removes that cost from every request after the first.

Re-run it on your hardware:

```bash
python benchmark.py --checkpoint models/checkpoints/<your-model>.safetensors
```

Results are written to [`docs/benchmark/results.md`](docs/benchmark/results.md) and `results.json`.

### Samples from the benchmark run (served configuration)

<p align="center">
  <img src="docs/benchmark/samples/sample_1.png" width="200"/>
  <img src="docs/benchmark/samples/sample_2.png" width="200"/>
  <img src="docs/benchmark/samples/sample_3.png" width="200"/>
  <img src="docs/benchmark/samples/sample_4.png" width="200"/>
</p>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Browser["🌐 React UI (Vite)"]
        UI["Generator · Model Lab · Settings"]
    end

    subgraph Server["⚙️ FastAPI server"]
        R1["POST /api/generate"]
        R2["GET /api/get-local-models"]
        WS["WS /ws/{client_id}"]
        L["local.py<br/>diffusers pipeline"]
        C["cloud.py<br/>Stability AI client"]
        CACHE[("Pipeline cache<br/>model + LoRA in VRAM")]
        DB[("SQLite<br/>generation history")]
    end

    GPU["🟩 NVIDIA GPU<br/>CUDA · FP16"]
    API["☁️ Stability AI<br/>SD3 API"]
    DISK[("models/<br/>checkpoints · loras")]

    UI -- "prompt + params" --> R1
    UI <-- "step progress" --> WS
    UI --> R2
    R1 -- "mode = local" --> L
    R1 -- "mode = cloud" --> C
    L <--> CACHE
    CACHE --> GPU
    DISK --> CACHE
    C --> API
    R1 --> DB
```

### What happens during a local generation

```mermaid
sequenceDiagram
    participant U as React UI
    participant A as FastAPI
    participant P as Pipeline cache
    participant G as GPU (diffusers)
    participant D as SQLite

    U->>A: WebSocket connect /ws/{client_id}
    U->>A: POST /api/generate {mode: local, prompt, steps, lora}
    A->>P: load_local_model(checkpoint, lora)
    alt same model + LoRA already loaded
        P-->>A: reuse cached pipeline
    else changed
        P->>P: free old pipeline, empty CUDA cache
        P->>G: from_single_file(FP16) + DPM-Solver++ + LoRA
    end
    A->>G: run pipeline in a worker thread
    loop every denoising step
        G-->>A: callback_on_step_end
        A-->>U: {"step": n, "percentage": p}
    end
    G-->>A: PIL image
    A->>D: log prompt, seed, steps, CFG, model
    A-->>U: base64 image + seed
```

**Key engineering decisions**
- **The blocking GPU call runs in a thread executor**, so the asyncio event loop stays free to push WebSocket progress while the GPU works.
- **Progress bridges sync to async** with `asyncio.run_coroutine_threadsafe`. The diffusers step callback is synchronous; the WebSocket send is async.
- **VRAM is cleaned up on failure.** Any generation error drops the cached pipeline and calls `torch.cuda.empty_cache()`, so one bad request can't leave the GPU in a broken state.
- **One process in production.** When `frontend/dist` exists, FastAPI serves the React build, the REST API and the WebSocket from a single port.

---

## 📸 Screens

| Live step-by-step progress over WebSocket | Cloud mode (Stability AI) |
|---|---|
| <img src="docs/screenshots/ui_local_progress.png" alt="Progress bar streaming over WebSocket"/> | <img src="docs/screenshots/ui_cloud_mode.png" alt="Cloud mode"/> |

---

## 🚀 Getting started

### 1. Backend

```bash
git clone https://github.com/pranavsahu99s/stable_diffusion_text2image.git
cd stable_diffusion_text2image
python -m venv .venv && source .venv/bin/activate

# PyTorch with CUDA first (pick your CUDA version at pytorch.org)
pip install torch --index-url https://download.pytorch.org/whl/cu130
pip install -r requirements.txt

cp .env.example .env     # add a Stability AI key to use Cloud mode
```

### 2. Models

Put any Stable Diffusion 1.5 checkpoint (`.safetensors`) in `models/checkpoints/`, and optional LoRA adapters in `models/loras/`. Weights are not in the repo.

### 3. Frontend

```bash
cd frontend && npm install && npm run build && cd ..
```

### 4. Run

```bash
./run_backend.sh          # http://localhost:7860  (UI + API + WebSocket)
```

For frontend development with hot reload, run `npm run dev` in `frontend/`. Vite proxies `/api` and `/ws` to port 7860.

Interactive API docs are at `http://localhost:7860/docs`.

---

## 🔌 API

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/generate` | Generate an image. Body: `mode` (`local`/`cloud`), `prompt`, `negative_prompt`, `cfg_scale`, `seed` (0 = random), `steps`, `checkpoint`, `lora`, `style_preset`, `aspect_ratio`, `client_id` |
| `GET` | `/api/get-local-models` | List local checkpoints and LoRAs, with file size, detected type and VRAM estimate |
| `WS` | `/ws/{client_id}` | Per-client progress stream: `{"status": "progress", "step", "total_steps", "percentage"}` |

---

## 🗂️ Project structure

```
├── backend/app/
│   ├── main.py                 # FastAPI app, lifespan, static serving
│   ├── schemas.py              # GenerationRequest (Pydantic)
│   ├── database.py             # SQLModel history table
│   ├── routers/                # generation · models · websockets
│   └── services/
│       ├── local.py            # GPU generation, progress callback bridge
│       ├── store.py            # pipeline cache, FP16 load, scheduler, VRAM cleanup
│       ├── cloud.py            # Stability AI client
│       ├── model_scanner.py    # checkpoint/LoRA discovery + VRAM estimate
│       └── websockets.py       # connection manager
├── frontend/src/               # React 19: Generator, Model Lab, Settings
├── benchmark.py                # reproducible latency benchmark
└── docs/                       # benchmark results, samples, screenshots
```

---

## 🛣️ Roadmap

- [ ] Docker image with CUDA runtime
- [ ] Request queue for multiple concurrent users
- [ ] SDXL support and `torch.compile` / attention optimisations
- [ ] Image-to-image and inpainting

<sub>v1 of this project (a Flask UI over the Stability AI API only) is kept at tag [`v1-cloud-flask`](../../tree/v1-cloud-flask).</sub>

---

<div align="center">

Built by **[Pranav Sahu](https://github.com/pranavsahu99s)** · 🥇 1st of 15+ entries, RAIoT Project Arena 2025

</div>
