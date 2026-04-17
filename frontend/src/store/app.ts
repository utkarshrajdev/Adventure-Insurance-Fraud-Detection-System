import { create } from 'zustand'
import type { Claim, User } from '@types'

interface AppStore {
  user: User | null;
  claims: Claim[];
  loading: boolean;
  error: string | null;

  setUser: (user: User | null) => void;
  addClaim: (claim: Claim) => void;
  updateClaim: (id: string, claim: Partial<Claim>) => void;
  setClaims: (claims: Claim[]) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearError: () => void;
}

export const useAppStore = create<AppStore>((set) => ({
  user: null,
  claims: [],
  loading: false,
  error: null,

  setUser: (user) => set({ user }),
  addClaim: (claim) => set((state) => ({ claims: [...state.claims, claim] })),
  updateClaim: (id, updates) =>
    set((state) => ({
      claims: state.claims.map((claim) =>
        claim.id === id ? { ...claim, ...updates } : claim
      ),
    })),
  setClaims: (claims) => set({ claims }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  clearError: () => set({ error: null }),
}))
