// The one place the backend address is set (see .env.example).
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1').replace(/\/+$/, '');
export const INSTITUTE = import.meta.env.VITE_INSTITUTE_SLUG || 'demo-coaching';
