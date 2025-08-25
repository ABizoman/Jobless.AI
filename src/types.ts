export interface Experience {
  company: string
  position: string
  duration: string
  description: string
}

export interface Education {
  degree: string
  institution: string
  year: string
}

export interface CVProfile {
  id: number
  name: string
  email: string
  phone: string
  skills: string[]
  experience: Experience[]
  education: Education[]
  fileName: string
  uploadDate: string
}

export interface UploadResult {
  success: boolean
  message: string
  profile?: CVProfile
}
