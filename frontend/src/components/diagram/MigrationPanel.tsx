import { useEffect, useState } from 'react';
import axios from 'axios';
import { api } from '../../services/api';
interface Result { python: string; model_changes: boolean | null; changes: { exit_code: number; output: string }; check: { exit_code: number; output: string }; applied: { exit_code: number; output: string }; pending: string[] | null; commands: string[] }
export function MigrationPanel({ project, revision }: { project: string; revision: number }) {
    const [python, setPython] = useState('');
    const [result, setResult] = useState<Result | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [checked, setChecked] = useState(-1);
    useEffect(() => { setResult(null); setError(''); }, [python]);
    async function check() {
        setBusy(true); setError(''); setResult(null);
        try { const response = await api.post<Result>('/migrations/check', { project, python }, { timeout: 70000 }); setResult(response.data); setChecked(revision); }
        catch (err) { setError(axios.isAxiosError(err) && typeof err.response?.data?.detail === 'string' ? err.response.data.detail : String(err)); }
        finally { setBusy(false); }
    }
    return <details className="migration-panel"><summary>Migration status</summary>
        <label>Project Python<input value={python} disabled={busy} onChange={event => setPython(event.target.value)} placeholder="Auto-detect .venv/bin/python" /></label>
        <p>Check runs Django in your project environment and reads migration history from the default database.</p>
        <button disabled={busy} onClick={() => void check()}>{busy ? 'Checking…' : 'Check migrations'}</button>
        {error && <p role="alert">{error}</p>}
        {result && <div role="status">{checked !== revision && <p>Models changed since this check. Check again.</p>}
            <p>{result.model_changes === null ? 'Model check failed.' : result.model_changes ? 'Model changes need migration files.' : 'Models match migration files.'}</p>
            <p>{result.pending === null ? 'Database migration check failed.' : `${result.pending.length} unapplied migrations.`}</p>
            <details><summary>Model changes / generated migration preview</summary><pre>{result.changes.output}{result.model_changes === null && result.check.output}</pre></details>
            <details><summary>Applied [X] / pending [ ] migrations</summary><pre>{result.applied.output}</pre></details>
            <p>Run in your project console, then check again:</p><pre>{result.commands.join('\n')}</pre>
        </div>}
    </details>;
}
