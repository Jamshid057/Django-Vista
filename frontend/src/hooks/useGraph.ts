import { useEffect, useState } from 'react';
import axios from 'axios';
import ReconnectingWebSocket from 'reconnecting-websocket';
import { getGraph } from '../services/graph';
import { websocketUrl } from '../services/api';
import { GraphSession } from '../services/session';
import type { Graph } from '../types/graph';

type Connection = 'idle' | 'connecting' | 'live' | 'reconnecting';
export function useGraph(project: string, attempt = 0) {
    const [graph, setGraph] = useState<Graph | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [connection, setConnection] = useState<Connection>('idle');
    const [revision, setRevision] = useState(0);
    useEffect(() => {
        setGraph(null);
        setError('');
        setRevision(0);
        if (!project) { setConnection('idle'); return; }
        const session = new GraphSession();
        let socket: ReconnectingWebSocket | undefined;
        const controller = new AbortController();
        setLoading(true);
        setConnection('connecting');
        getGraph(project, controller.signal).then((snapshot) => {
            if (!session.active) return;
            setGraph(snapshot);
            setLoading(false);
            socket = new ReconnectingWebSocket(websocketUrl(project), [], {
                minReconnectionDelay: 1000, maxReconnectionDelay: 10000,
            });
            socket.addEventListener('open', () => { session.reconnect(); if (session.active) setConnection('live'); });
            socket.addEventListener('close', () => { if (session.active) setConnection('reconnecting'); });
            socket.addEventListener('error', () => { if (session.active) setConnection('reconnecting'); });
            socket.addEventListener('message', (event) => {
                if (!session.active) return;
                try {
                    const message = JSON.parse(String(event.data));
                    if (message.type === 'snapshot' && session.accept(message.revision)) {
                        setGraph(message.graph);
                        setRevision(message.revision);
                        setError('');
                    } else if (message.type === 'error') setError(message.message);
                } catch { setError('The server sent an unreadable update.'); }
            });
        }).catch((failure: unknown) => {
            if (!session.active || axios.isCancel(failure)) return;
            const detail = axios.isAxiosError(failure) ? failure.response?.data?.detail : undefined;
            setError(typeof detail === 'string' ? detail : 'Could not open this project. Check the path and that the backend is running.');
            setLoading(false);
            setConnection('idle');
        });
        return () => { session.close(); controller.abort(); socket?.close(); };
    }, [project, attempt]);
    return { graph, loading, error, connection, revision };
}
