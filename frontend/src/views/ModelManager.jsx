import React, { useState, useEffect } from 'react';
import { toast } from 'react-hot-toast';
import { Upload, HardDrive, Cpu, AlertTriangle } from 'lucide-react';

export default function ModelManager() {
    const [models, setModels] = useState({ checkpoints: [], loras: [] });
    const [loading, setLoading] = useState(true);

    const fetchModels = async () => {
        try {
            const res = await fetch('/api/get-local-models');
            if (!res.ok) throw new Error("Failed to fetch models");
            const data = await res.json();
            setModels(data);
        } catch (err) {
            toast.error("Could not load models: " + err.message);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchModels();
    }, []);

    if (loading) return <div className="p-8">Loading Model Library...</div>;

    return (
        <div className="view-container">
            <header className="view-header">
                <h1>Model Laboratory</h1>
                <p>Manage your local checkpoints and LoRAs</p>
            </header>

            <div className="models-grid">
                <section>
                    <h2>Checkpoints ({models.checkpoints.length})</h2>
                    <div className="grid-list">
                        {models.checkpoints.map((model, i) => (
                            <div key={i} className="model-card glass-panel">
                                <div className="model-icon">
                                    <HardDrive size={24} />
                                </div>
                                <div className="model-info">
                                    <h3>{model.filename}</h3>
                                    <div className="tags">
                                        <span className="tag size">{model.size_formatted}</span>
                                        <span className="tag type">{model.model_type}</span>
                                    </div>
                                    <div className="ram-usage">
                                        <Cpu size={12} /> <span>Est. VRAM: {model.ram_estimation}</span>
                                    </div>
                                </div>
                            </div>
                        ))}
                        {models.checkpoints.length === 0 && (
                            <div className="empty-state">
                                No checkpoints found in /models/checkpoints
                            </div>
                        )}
                    </div>
                </section>

                <section className="mt-8">
                    <h2>LoRAs ({models.loras.length})</h2>
                    <div className="grid-list">
                        {models.loras.map((model, i) => (
                            <div key={i} className="model-card glass-panel lora">
                                <div className="model-info">
                                    <h3>{model.filename}</h3>
                                    <span className="tag size">{model.size_formatted}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </section>
            </div>
        </div>
    );
}
