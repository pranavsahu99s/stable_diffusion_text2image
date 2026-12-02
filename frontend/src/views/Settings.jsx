import React, { useState, useEffect } from 'react';
import { toast } from 'react-hot-toast';

export default function AppSettings() {
    const [apiKey, setApiKey] = useState('');

    useEffect(() => {
        const stored = localStorage.getItem('stability_api_key');
        if (stored) setApiKey(stored);
    }, []);

    const saveKey = () => {
        localStorage.setItem('stability_api_key', apiKey);
        toast.success("API Key saved to browser storage");
    };

    return (
        <div className="view-container">
            <header className="view-header">
                <h1>Settings</h1>
                <p>Configuration preferences</p>
            </header>

            <div className="settings-panel glass-panel">
                <div className="setting-group">
                    <label>Stability Cloud API Key</label>
                    <p className="desc">Required for Cloud Generation mode.</p>
                    <div className="input-group">
                        <input
                            type="password"
                            placeholder="sk-..."
                            value={apiKey}
                            onChange={(e) => setApiKey(e.target.value)}
                        />
                        <button onClick={saveKey}>Save</button>
                    </div>
                </div>
            </div>
        </div>
    );
}
