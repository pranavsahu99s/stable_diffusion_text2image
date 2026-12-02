import React, { useState, useEffect } from 'react';
import { Toaster } from 'react-hot-toast';
import { Cloud, Monitor, Cpu, Settings, Image as ImageIcon, Sparkles } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

// Placeholder components - will be implemented next
import Generator from './views/Generator';
import ModelManager from './views/ModelManager';
import AppSettings from './views/Settings';

import './App.css'; // We will move layout styles here

export default function App() {
  const [activeTab, setActiveTab] = useState('generate');
  const [mode, setMode] = useState('cloud'); // 'cloud' | 'local'
  const [socket, setSocket] = useState(null);
  const [clientId, setClientId] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  // Initialize WebSocket
  useEffect(() => {
    const id = Date.now().toString();
    setClientId(id);

    // Construct WS URL relative to current host (handled by Vite proxy in dev)
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/${id}`;

    console.log("Connecting to WS:", wsUrl);
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log('Connected to WebSocket');
      setIsConnected(true);
    };

    ws.onclose = () => {
      console.log('Disconnected from WebSocket');
      setIsConnected(false);
    };

    // We can also listen for global messages here if needed
    ws.onmessage = (event) => {
      // console.log("WS Message:", event.data);
    };

    setSocket(ws);

    return () => {
      ws.close();
    };
  }, []);

  return (
    <div className="app-container">
      <Toaster position="bottom-right" toastOptions={{
        style: {
          background: 'var(--color-bg-card)',
          color: 'var(--color-text-main)',
          border: '1px solid var(--glass-border)',
        },
      }} />

      {/* Sidebar */}
      <nav className="sidebar glass-panel">
        <div className="logo">
          <Sparkles className="icon-logo" size={24} color="var(--color-primary)" />
          <span className="logo-text">DreamStream</span>
        </div>

        <div className="nav-items">
          <button
            className={`nav-btn ${activeTab === 'generate' ? 'active' : ''}`}
            onClick={() => setActiveTab('generate')}
          >
            <ImageIcon size={20} /> <span>Generator</span>
          </button>
          <button
            className={`nav-btn ${activeTab === 'models' ? 'active' : ''}`}
            onClick={() => setActiveTab('models')}
          >
            <Cpu size={20} /> <span>Model Lab</span>
          </button>
          <button
            className={`nav-btn ${activeTab === 'settings' ? 'active' : ''}`}
            onClick={() => setActiveTab('settings')}
          >
            <Settings size={20} /> <span>Settings</span>
          </button>
        </div>

        <div className="bottom-panel">
          <div className="mode-switch-wrapper">
            <p className="section-label">ENGINE MODE</p>
            <div className="switch-container glass-panel">
              <button
                className={`switch-btn ${mode === 'cloud' ? 'active' : ''}`}
                onClick={() => setMode('cloud')}
              >
                <Cloud size={16} /> Cloud
              </button>
              <button
                className={`switch-btn ${mode === 'local' ? 'active' : ''}`}
                onClick={() => setMode('local')}
              >
                <Monitor size={16} /> Local
              </button>
            </div>
          </div>

          <div className="status-indicator">
            <div className={`status-dot ${isConnected ? 'online' : 'offline'}`} />
            <span>{isConnected ? 'System Ready' : 'Reconnecting...'}</span>
          </div>
        </div>
      </nav>

      {/* Main Content Area */}
      <main className="main-content">
        <AnimatePresence mode="wait">
          {activeTab === 'generate' && (
            <motion.div
              key="gen"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
              style={{ height: '100%' }}
            >
              <Generator mode={mode} clientId={clientId} socket={socket} />
            </motion.div>
          )}
          {activeTab === 'models' && (
            <motion.div
              key="models"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.2 }}
              style={{ height: '100%' }}
            >
              <ModelManager />
            </motion.div>
          )}
          {activeTab === 'settings' && (
            <motion.div
              key="settings"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.2 }}
              style={{ height: '100%' }}
            >
              <AppSettings />
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
}
