import React, { useRef, useEffect } from 'react'
import './DraggableArea.css'

export const DraggableArea: React.FC = () => {
  const dragRef = useRef<HTMLDivElement>(null)
  const isDragging = useRef(false)
  const startPos = useRef({ x: 0, y: 0 })

  useEffect(() => {
    const element = dragRef.current
    if (!element) return

    const handleMouseDown = (e: MouseEvent) => {
      isDragging.current = true
      startPos.current = { x: e.clientX, y: e.clientY }
      element.style.cursor = 'grabbing'
    }

    const handleMouseMove = (e: MouseEvent) => {
      if (!isDragging.current) return
      
      const deltaX = e.clientX - startPos.current.x
      const deltaY = e.clientY - startPos.current.y
      
      // Use Electron's window API to move the window
      if (window.electronAPI?.windowMove) {
        window.electronAPI.windowMove(deltaX, deltaY)
        // Update start position to avoid cumulative movement
        startPos.current = { x: e.clientX, y: e.clientY }
      }
    }

    const handleMouseUp = () => {
      isDragging.current = false
      element.style.cursor = 'grab'
    }

    element.addEventListener('mousedown', handleMouseDown)
    document.addEventListener('mousemove', handleMouseMove)
    document.addEventListener('mouseup', handleMouseUp)

    return () => {
      element.removeEventListener('mousedown', handleMouseDown)
      document.removeEventListener('mousemove', handleMouseMove)
      document.removeEventListener('mouseup', handleMouseUp)
    }
  }, [])

  return (
    <div 
      ref={dragRef}
      className="draggable-area"
      style={{ cursor: 'grab' }}
    />
  )
}
