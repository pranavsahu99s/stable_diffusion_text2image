import React, { useState, useEffect, useRef } from 'react';
import { toast } from 'react-hot-toast';
import {
    Wand2, Layers, Image as ImageIcon, Sliders,
    ChevronDown, ChevronUp, RefreshCw, Download
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export default function Generator({ mode, clientId, socket }) {
    const [prompt, setPrompt] = useState('');
    const [negPrompt, setNegPrompt] = useState('');
    const [params, setParams] = useState({
        cfg_scale: 7.0,
        seed: 0,
        steps: 30,
        aspect_ratio: '1:1',
        style_preset: 'none',
        output_format: 'jpeg',
        checkpoint: '',
        lora: 'none'
    });

    const [isRunning, setIsRunning] = useState(false);
    const [progress, setProgress] = useState(0);
    const [result, setResult] = useState(null); // { image_b64, seed }
    const [availableModels, setAvailableModels] = useState({ checkpoints: [], loras: [] });
    const [showAdvanced, setShowAdvanced] = useState(false);

    // Fetch local models if in local mode
    useEffect(() => {
        if (mode === 'local') {
            fetch('/api/get-local-models')
                .then(res => res.json())
                .then(data => {
                    setAvailableModels(data);
                    // Auto-select first checkpoint if none selected
                    if (data.checkpoints.length > 0 && !params.checkpoint) {
                        setParams(prev => ({ ...prev, checkpoint: data.checkpoints[0].filename }));
                    }
                })
                .catch(err => toast.error("Failed to load models"));
        }
    }, [mode]);

    // WebSocket Progress Listener
    useEffect(() => {
        if (!socket) return;

        const handleMessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.status === 'progress') {
                    setProgress(data.percentage);
                }
            } catch (e) {
                console.error("WS Parse error", e);
            }
        };

        socket.addEventListener('message', handleMessage);
        return () => socket.removeEventListener('message', handleMessage);
    }, [socket]);

    const handleGenerate = async () => {
        if (!prompt.trim()) {
            toast.error("Please enter a prompt");
            return;
        }

        if (mode === 'cloud') {
            const apiKey = localStorage.getItem('stability_api_key');
            if (!apiKey) {
                toast.error("Please set your Stability API Key in Settings first!");
                return;
            }
        }

        setIsRunning(true);
        setProgress(0);
        setResult(null);

        const payload = {
            mode,
            prompt,
            negative_prompt: negPrompt,
            client_id: clientId,
            api_key: localStorage.getItem('stability_api_key'), // Only used for Cloud
            ...params
        };

        // Clean up numeric inputs
        payload.seed = parseInt(payload.seed) || 0;
        payload.steps = parseInt(payload.steps) || 30;
        payload.cfg_scale = parseFloat(payload.cfg_scale);

        try {
            const res = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await res.json();

            if (!res.ok) {
                throw new Error(data.detail || "Generation failed");
            }

            setResult(data);
            setProgress(100);
            toast.success("Generation Complete!");

        } catch (error) {
            toast.error(error.message);
        } finally {
            setIsRunning(false);
        }
    };

    const updateParam = (key, value) => {
        setParams(prev => ({ ...prev, [key]: value }));
    };

    const downloadImage = () => {
        if (!result) return;
        const link = document.createElement('a');
        link.href = `data:image/png;base64,${result.image_b64}`;
        link.download = `generation-${result.seed}.png`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    };

    return (
        <div className="generator-layout">
            <div className="controls-panel custom-scrollbar">
                <h2 className="panel-title">{mode === 'cloud' ? 'Cloud' : 'Local'} Generation</h2>

                <div className="input-group">
                    <label>Prompt</label>
                    <textarea
                        value={prompt}
                        onChange={e => setPrompt(e.target.value)}
                        placeholder="Describe your imagination..."
                        rows={4}
                        className="prompt-area"
                    />
                </div>

                <div className="input-group">
                    <label>Negative Prompt</label>
                    <textarea
                        value={negPrompt}
                        onChange={e => setNegPrompt(e.target.value)}
                        placeholder="Things to avoid..."
                        rows={2}
                        className="negative-area"
                    />
                </div>

                {/* Mode Specific Settings */}
                <div className="settings-grid">
                    {mode === 'cloud' ? (
                        <>
                            <div className="setting-item">
                                <label>Aspect Ratio</label>
                                <select value={params.aspect_ratio} onChange={e => updateParam('aspect_ratio', e.target.value)}>
                                    <option value="1:1">1:1 Square</option>
                                    <option value="16:9">16:9 Widescreen</option>
                                    <option value="2:3">2:3 Portrait</option>
                                    <option value="3:2">3:2 Landscape</option>
                                </select>
                            </div>
                            <div className="setting-item">
                                <label>Style Preset</label>
                                <select value={params.style_preset} onChange={e => updateParam('style_preset', e.target.value)}>
                                    <option value="none">None</option>
                                    <option value="photographic">Photographic</option>
                                    <option value="fantasy-art">Fantasy Art</option>
                                    <option value="anime">Anime</option>
                                    <option value="digital-art">Digital Art</option>
                                    <option value="3d-model">3D Model</option>
                                </select>
                            </div>
                        </>
                    ) : (
                        <>
                            <div className="setting-item full-width">
                                <label>Checkpoint</label>
                                <select value={params.checkpoint} onChange={e => updateParam('checkpoint', e.target.value)}>
                                    {availableModels.checkpoints.length === 0 && <option disabled>No models found</option>}
                                    {availableModels.checkpoints.map((m, i) => (
                                        <option key={i} value={m.filename}>{m.filename}</option>
                                    ))}
                                </select>
                            </div>
                            <div className="setting-item full-width">
                                <label>LoRA</label>
                                <select value={params.lora} onChange={e => updateParam('lora', e.target.value)}>
                                    <option value="none">None</option>
                                    {availableModels.loras.map((m, i) => (
                                        <option key={i} value={m.filename}>{m.filename}</option>
                                    ))}
                                </select>
                            </div>
                            <div className="setting-item">
                                <label>Steps: {params.steps}</label>
                                <input
                                    type="range" min="10" max="100" step="1"
                                    value={params.steps}
                                    onChange={e => updateParam('steps', parseInt(e.target.value))}
                                />
                            </div>
                        </>
                    )}
                </div>

                {/* Common Settings */}
                <div className="input-group">
                    <button
                        className="accordion-btn"
                        onClick={() => setShowAdvanced(!showAdvanced)}
                    >
                        <span>Advanced Settings</span>
                        {showAdvanced ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                    </button>

                    <AnimatePresence>
                        {showAdvanced && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                className="advanced-content"
                            >
                                <div className="settings-grid">
                                    <div className="setting-item">
                                        <label>CFG Scale: {params.cfg_scale}</label>
                                        <input
                                            type="range" min="1" max="20" step="0.5"
                                            value={params.cfg_scale}
                                            onChange={e => updateParam('cfg_scale', e.target.value)}
                                        />
                                    </div>
                                    <div className="setting-item">
                                        <label>Seed (-1 for random)</label>
                                        <input
                                            type="number"
                                            value={params.seed}
                                            onChange={e => updateParam('seed', e.target.value)}
                                        />
                                    </div>
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>

                <button
                    className="generate-btn"
                    disabled={isRunning}
                    onClick={handleGenerate}
                >
                    {isRunning ? (
                        <><RefreshCw className="spin" size={20} /> Generating...</>
                    ) : (
                        <><Wand2 size={20} /> Generate</>
                    )}
                </button>
            </div>

            <div className="preview-panel">
                {result ? (
                    <div className="result-container">
                        <img src={`data:image/png;base64,${result.image_b64}`} alt="Result" className="result-image" />
                        <div className="result-actions">
                            <span className="seed-badge">Seed: {result.seed}</span>
                            <button className="icon-btn" onClick={downloadImage} title="Download">
                                <Download size={20} />
                            </button>
                        </div>
                    </div>
                ) : (
                    <div className="placeholder-container">
                        {isRunning ? (
                            <div className="progress-container">
                                <div className="loader ring"></div>
                                <p>Dreaming... {progress}%</p>
                                <div className="progress-bar-bg">
                                    <div className="progress-bar-fill" style={{ width: `${progress}%` }}></div>
                                </div>
                            </div>
                        ) : (
                            <div className="empty-state">
                                <ImageIcon size={48} opacity={0.3} />
                                <p>Ready to create.</p>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
