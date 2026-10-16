import { useState } from 'react';
import axios from 'axios';
import { api } from '../../services/api';
import type { Model } from '../../types/graph';
const types = ['CharField', 'TextField', 'IntegerField', 'BigIntegerField', 'SmallIntegerField', 'PositiveIntegerField', 'BooleanField', 'DecimalField', 'FloatField', 'DateField', 'DateTimeField', 'TimeField', 'EmailField', 'URLField', 'UUIDField', 'JSONField', 'SlugField', 'BinaryField'];
interface Preview { file: string; revision: string; diff: string }
export function FieldEditor({ model, project, close }: { model: Model; project: string; close: () => void }) {
    const editable = model.fields.filter(field => !field.inherited_from && !field.options.auto_created && types.includes(field.type));
    const [existing, setExisting] = useState('');
    const [name, setName] = useState('');
    const [type, setType] = useState('CharField');
    const [options, setOptions] = useState<Record<string, boolean | number>>({ max_length: 255 });
    const [preview, setPreview] = useState<Preview | null>(null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const [saved, setSaved] = useState(false);
    function invalidate() { setPreview(null); setSaved(false); setError(''); }
    function select(value: string) {
        invalidate(); setExisting(value);
        const field = editable.find(item => item.name === value);
        setName(field?.name || ''); setType(field?.type || 'CharField');
        setOptions(field ? Object.fromEntries(Object.entries(field.options).filter(([key, val]) => ['null', 'blank', 'unique', 'max_length', 'max_digits', 'decimal_places'].includes(key) && (typeof val === 'number' || typeof val === 'boolean'))) as Record<string, boolean | number> : { max_length: 255 });
    }
    async function submit(apply: boolean) {
        setBusy(true); setError('');
        try {
            const result = await api.post<Preview>(apply ? '/edits/apply' : '/edits/preview', { project, model: model.id, existing: existing || null, name, type, options, revision: apply ? preview?.revision : null });
            if (apply) { setSaved(true); setPreview(null); } else setPreview(result.data);
        } catch (err) { setPreview(null); setError(axios.isAxiosError(err) ? (typeof err.response?.data?.detail === 'string' ? err.response.data.detail : err.message) : String(err)); }
        finally { setBusy(false); }
    }
    return <aside className="field-editor nodrag nowheel" aria-label="Field editor">
        <div className="editor-heading"><h2>{model.name}</h2><button onClick={close} aria-label="Close field editor">×</button></div>
        <label>Field<select disabled={busy} value={existing} onChange={event => select(event.target.value)}><option value="">Add a field</option>{editable.map(field => <option key={field.id} value={field.name}>{field.name}</option>)}</select></label>
        <label>Name<input disabled={busy || !!existing} value={name} onChange={event => { invalidate(); setName(event.target.value); }} placeholder="price" /></label>
        <label>Type<select value={type} disabled={busy || !!existing} onChange={event => { invalidate(); setType(event.target.value); setOptions(event.target.value === 'CharField' ? { max_length: 255 } : event.target.value === 'DecimalField' ? { max_digits: 10, decimal_places: 2 } : {}); }}>{types.map(item => <option key={item}>{item}</option>)}</select></label>
        {['null', 'blank', 'unique'].map(key => <label className="editor-check" key={key}><input type="checkbox" disabled={busy} checked={options[key] === true} onChange={event => { invalidate(); setOptions(current => ({ ...current, [key]: event.target.checked })); }} />{key}</label>)}
        {(type === 'DecimalField' ? ['max_digits', 'decimal_places'] : ['CharField', 'EmailField', 'URLField', 'SlugField'].includes(type) ? ['max_length'] : []).map(key => <label key={key}>{key}<input type="number" disabled={busy} min={key === 'decimal_places' ? 0 : 1} value={typeof options[key] === 'number' ? options[key] : ''} onChange={event => { invalidate(); setOptions(current => { const next = { ...current }; if (event.target.value === '') delete next[key]; else next[key] = Number(event.target.value); return next; }); }} /></label>)}
        <button disabled={busy || !name || saved} onClick={() => void submit(false)}>{busy ? 'Working…' : 'Preview code change'}</button>
        {error && <p role="alert" className="editor-error">{error}</p>}
        {preview && <><pre className="editor-diff">{preview.diff || 'No changes.'}</pre><button disabled={busy || !preview.diff} onClick={() => void submit(true)}>Apply to models.py</button></>}
        {saved && <p role="status">Saved. The diagram will refresh automatically. Run Django makemigrations and migrate to update your database.</p>}
        <p className="editor-note">Edit declared scalar fields or add a new field. Existing methods and other field options are preserved.</p>
    </aside>;
}
