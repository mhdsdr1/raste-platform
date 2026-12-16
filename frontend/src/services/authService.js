import api from './api';

export const authService = {
  requestOTP: (phone) =>
    api.post('/users/auth/request-otp/', { phone, purpose: 'login' }),

  verifyOTP: (phone, code) =>
    api.post('/users/auth/verify-otp/', {
      phone, code, purpose: 'login', user_type: 'buyer',
    }),

  completeProfile: (data, signupToken) =>
    api.post('/users/auth/complete-profile/', data, {
      headers: { Authorization: `Bearer ${signupToken}` },
    }),

  refresh: () => api.post('/users/auth/refresh/'),

  logout: () => api.post('/users/auth/logout/'),

  getMe: () => api.get('/users/me/'),

  checkReferral: (nationalId) =>
    api.post('/users/auth/check-referral/', { national_id: nationalId }),
};
