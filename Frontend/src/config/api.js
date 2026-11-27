// Centralized API Base URL configuration
// In production (Vercel), VITE_API_URL can be set in environment variables
// In local development, it defaults to http://127.0.0.1:8000
const rawUrl = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
export const API_BASE_URL = rawUrl.replace(/\/+$/, "");
