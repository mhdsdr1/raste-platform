import { create } from 'zustand';
import api from '../services/api';
import { authService } from '../services/authService';

const useAuthStore = create((set) => ({
  user: null,
  isAuthenticated: false,
  isLoading: false,

  setUser: (user) => set({ user, isAuthenticated: !!user }),

  // ورود با OTP — اگه کاربر جدید بود، signupToken برمی‌گردونه
  login: async (phone, code) => {
    const response = await authService.verifyOTP(phone, code);
    const data = response.data;

    if (data.is_new_user) {
      // کاربر جدید → signup_token برگردون (بدون set auth)
      return { is_new_user: true, signup_token: data.signup_token };
    }

    // کاربر موجود
    localStorage.setItem('access_token', data.access_token);
    set({ user: data.user, isAuthenticated: true });
    return { is_new_user: false, user: data.user };
  },

  // تکمیل پروفایل (کاربر جدید)
  completeProfile: async (profileData, signupToken) => {
    const response = await authService.completeProfile(profileData, signupToken);
    const data = response.data;
    localStorage.setItem('access_token', data.access_token);
    set({ user: data.user, isAuthenticated: true });
    return data;
  },

  fetchUser: async () => {
    try {
      const response = await authService.getMe();
      set({ user: response.data, isAuthenticated: true });
    } catch {
      set({ user: null, isAuthenticated: false });
      localStorage.removeItem('access_token');
    }
  },

  logout: async () => {
    try {
      await authService.logout();
    } catch { /* ignore */ }
    localStorage.removeItem('access_token');
    set({ user: null, isAuthenticated: false });
  },
}));

export default useAuthStore;
