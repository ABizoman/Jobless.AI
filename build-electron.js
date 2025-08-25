const { execSync } = require('child_process')
const fs = require('fs')
const path = require('path')

// Ensure dist-electron directory exists
const distElectronDir = path.join(__dirname, 'dist-electron')
if (!fs.existsSync(distElectronDir)) {
  fs.mkdirSync(distElectronDir, { recursive: true })
}

// Compile TypeScript files
console.log('Compiling Electron TypeScript files...')
try {
  execSync('npx tsc --project tsconfig.node.json', { stdio: 'inherit' })
  console.log('Electron TypeScript compilation completed!')
} catch (error) {
  console.error('Error compiling Electron TypeScript:', error)
  process.exit(1)
}

// Copy preload script (now it should be compiled from .ts to .js)
console.log('Copying preload script...')
const preloadSource = path.join(__dirname, 'dist-electron', 'preload.js')
const preloadDest = path.join(distElectronDir, 'preload.js')

if (fs.existsSync(preloadSource)) {
  fs.copyFileSync(preloadSource, preloadDest)
  console.log('Preload script copied!')
} else {
  console.error('Preload script not found at:', preloadSource)
  process.exit(1)
}
