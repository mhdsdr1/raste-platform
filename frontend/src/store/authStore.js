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
    localStorage.removeItem('impersonate_user_id');
    set({ user: null, isAuthenticated: false });
  },

  // ورود به داشبورد کاربر (فقط owner) — با JWT
  impersonate: async (userId) => {
    // اگه قبلاً impersonate بود، برگرد به owner
    if (sessionStorage.getItem('impersonate_token')) {
      await useAuthStore.getState().stopImpersonate();
    }
    const response = await api.post(`/users/impersonate/${userId}/`);
    const { access_token, user } = response.data;
    // توکن owner رو نگه دار
    const ownerToken = localStorage.getItem('access_token');
    if (ownerToken) sessionStorage.setItem('owner_access_token', ownerToken);
    // توکن impersonate رو توی sessionStorage ذخیره کن (نه localStorage)
    sessionStorage.setItem('impersonate_token', access_token);
    sessionStorage.setItem('impersonate_user_id', userId);
    set({ user, isAuthenticated: true });
    return response.data;
  },

  // برگشت به داشبورد owner
  stopImpersonate: async () => {
    sessionStorage.removeItem('impersonate_token');
    sessionStorage.removeItem('impersonate_user_id');
    const ownerToken = sessionStorage.getItem('owner_access_token');
    if (ownerToken) {
      localStorage.setItem('access_token', ownerToken);
      sessionStorage.removeItem('owner_access_token');
    }
    try {
      const response = await api.get('/users/me/');
      set({ user: response.data, isAuthenticated: true });
    } catch {
      set({ user: null, isAuthenticated: false });
    }
  },
}));

export default useAuthStore;
