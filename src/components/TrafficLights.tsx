import React from 'react'
import './TrafficLights.css'

declare global {
  interface Window {
    electronAPI: {
      windowClose: () => Promise<void>
      windowMinimize: () => Promise<void>
      windowMaximize: () => Promise<void>
    }
  }
}

export const TrafficLights: React.FC = () => {
  const handleClose = () => {
    window.electronAPI?.windowClose()
  }

  const handleMinimize = () => {
    window.electronAPI?.windowMinimize()
  }

  const handleMaximize = () => {
    window.electronAPI?.windowMaximize()
  }

  return (
    <div className="traffic-lights">
      <button className="traffic-light close" onClick={handleClose} title="Close">
        <div className="traffic-light-dot"></div>
      </button>
      <button className="traffic-light minimize" onClick={handleMinimize} title="Minimize">
        <div className="traffic-light-dot"></div>
      </button>
      <button className="traffic-light maximize" onClick={handleMaximize} title="Maximize">
        <div className="traffic-light-dot"></div>
      </button>
    </div>
  )
}
