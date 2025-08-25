module.exports = {
  appId: 'com.applyai.app',
  productName: 'ApplyAI',
  directories: {
    output: 'release'
  },
  files: [
    'dist/**/*',
    'dist-electron/**/*'
  ],
  mac: {
    category: 'public.app-category.productivity',
    target: 'dmg'
  },
  win: {
    target: 'nsis'
  },
  linux: {
    target: 'AppImage'
  }
}
