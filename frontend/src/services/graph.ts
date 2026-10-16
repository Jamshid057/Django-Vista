import { api } from './api';
import type { Graph } from '../types/graph';
export async function getGraph(project: string, signal?: AbortSignal): Promise<Graph> {
    const { data } = await api.get<Graph>('/graph', { params: { project }, signal });
    return data;
}
