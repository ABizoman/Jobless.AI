import React from 'react'
import { OnboardingSection } from './components/OnboardingSection'
import { TrafficLights } from './components/TrafficLights'
import { DraggableArea } from './components/DraggableArea'
import './App.css'

function App() {
  return (
    <div className="app">
      <DraggableArea />
      <TrafficLights />
      <OnboardingSection />
    </div>
  )
}

export default App
