import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User, MasterResume } from '../types'

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  setAuth: (user: User, access: string, refresh: string) => void
  clearAuth: () => void
  isAuthenticated: () => boolean
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,

      setAuth: (user, access, refresh) => {
        localStorage.setItem('access_token', access)
        localStorage.setItem('refresh_token', refresh)
        set({ user, accessToken: access, refreshToken: refresh })
      },

      clearAuth: () => {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        set({ user: null, accessToken: null, refreshToken: null })
      },

      isAuthenticated: () => !!get().accessToken,
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
      }),
    }
  )
)

interface ResumeState {
  masterResume: MasterResume | null
  setMasterResume: (resume: MasterResume | null) => void
  lastJdId: number | null
  setLastJdId: (id: number) => void
  lastGeneratedId: number | null
  setLastGeneratedId: (id: number) => void
}

export const useResumeStore = create<ResumeState>()((set) => ({
  masterResume: null,
  setMasterResume: (resume) => set({ masterResume: resume }),
  lastJdId: null,
  setLastJdId: (id) => set({ lastJdId: id }),
  lastGeneratedId: null,
  setLastGeneratedId: (id) => set({ lastGeneratedId: id }),
}))
