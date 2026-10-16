import axios from 'axios';
export const apiUrl = (import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : window.location.origin)).replace(/\/$/, '');
export const api = axios.create({ baseURL: apiUrl, timeout: 30000 });
export function websocketUrl(project: string) {
    const url = new URL(`${apiUrl}/ws`);
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
    url.searchParams.set('project', project);
    return url.toString();
}
