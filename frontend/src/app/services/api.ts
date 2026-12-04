import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL?.trim().replace(/\/+$/, '') || 'http://localhost:8000/api';

const api = axios.create({
    baseURL: API_URL,
    headers: {
        Accept: 'application/json',
    },
});

export default api;
