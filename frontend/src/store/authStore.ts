import { create } from 'zustand';

export interface User {
  id: string;
  email: string;
  full_name?: string;
  role_id?: string;
  is_active?: boolean;
  is_email_verified?: boolean;
  token?: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  setAuth: (user: User, token: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()((set) => ({
  user: null,
  token: null,
  isAuthenticated: false,
  setAuth: (user, token) => set({ user, token, isAuthenticated: true }),
  logout: () => {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.removeItem('vireoniq-auth');
    }
    set({ user: null, token: null, isAuthenticated: false });
  },
}));
