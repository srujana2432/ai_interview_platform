const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = 'GET', body, token, isFormData = false } = {}) {
  const headers = {};
  if (!isFormData) headers['Content-Type'] = 'application/json';
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: isFormData ? body : body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try {
    data = await res.json();
  } catch {
    // no body
  }

  if (!res.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join(', ')
      : detail || 'Something went wrong. Please try again.';
    throw new ApiError(message, res.status);
  }

  return data;
}

export const api = {
  // Auth
  register: (payload) => request('/auth/register', { method: 'POST', body: payload }),
  verifyOtp: (payload) => request('/auth/verify-otp', { method: 'POST', body: payload }),
  resendOtp: (payload) => request('/auth/resend-otp', { method: 'POST', body: payload }),
  login: (payload) => request('/auth/login', { method: 'POST', body: payload }),
  requestLoginOtp: (payload) => request('/auth/login/otp/request', { method: 'POST', body: payload }),
  verifyLoginOtp: (payload) => request('/auth/login/otp/verify', { method: 'POST', body: payload }),
  me: (token) => request('/me', { token }),

  // Profile / Onboarding
  listCategories: () => request('/profile/categories'),
  setProfile: (payload, token) => request('/profile/category-experience', { method: 'POST', body: payload, token }),
  getProfile: (token) => request('/profile/me', { token }),

  // Skills
  getTaxonomy: (token) => request('/skills/taxonomy', { token }),
  saveManualSkills: (payload, token) => request('/skills/manual', { method: 'POST', body: payload, token }),
  uploadResume: (file, token) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/skills/resume', { method: 'POST', body: formData, token, isFormData: true });
  },
  getMySkills: (token) => request('/skills/me', { token }),

  // Interview
  createInterview: (payload, token) => request('/interview/create', { method: 'POST', body: payload, token }),
  submitAnswer: (interviewId, payload, token) =>
    request(`/interview/${interviewId}/answer`, { method: 'POST', body: payload, token }),
  submitCode: (interviewId, payload, token) =>
    request(`/interview/${interviewId}/code`, { method: 'POST', body: payload, token }),
  endInterview: (interviewId, token) => request(`/interview/${interviewId}/end`, { method: 'POST', token }),
  getInterviewState: (interviewId, token) => request(`/interview/${interviewId}`, { token }),
  getInterviewSummary: (interviewId, token) => request(`/interview/${interviewId}/summary`, { token }),
  getFeedback: (interviewId, token) => request(`/interview/${interviewId}/feedback`, { token }),
  getHistory: (token) => request('/interview/history/all', { token }),
};

export { ApiError, API_BASE_URL };
