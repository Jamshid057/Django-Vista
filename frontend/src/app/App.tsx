import { useState, type FormEvent } from 'react';
import { MigrationPanel } from '../components/diagram/MigrationPanel';
import { Diagram } from '../components/diagram/Diagram';
import { useGraph } from '../hooks/useGraph';
import '../index.css';

export function App() {
    const [path, setPath] = useState(() => new URLSearchParams(window.location.search).get('project') || '');
    const [project, setProject] = useState(() => new URLSearchParams(window.location.search).get('project') || '');
    const [search, setSearch] = useState('');
    const [app, setApp] = useState('');
    const [attempt, setAttempt] = useState(0);
    const { graph, loading, error, connection, revision } = useGraph(project, attempt);
    const apps = [...new Set(graph?.nodes.map((node) => node.app).filter(Boolean))].sort();
    function openProject(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!path.trim()) return;
        setSearch(''); setApp(''); setProject(path.trim()); setAttempt((value) => value + 1);
    }
    return <main className="workspace">
        <header className="topbar"><div className="brand"><span className="brand-icon">D</span><div><strong>DjangoVista</strong><span>MODEL EXPLORER</span></div></div><div className={`connection ${connection}`}><i />{loading ? 'Scanning project' : connection === 'live' ? 'Live updates' : connection === 'reconnecting' ? 'Reconnecting…' : 'Local workspace'}</div></header>
        <div className="workspace-body"><aside className="sidebar">
            <div className="section-label">WORKSPACE</div><h1>Your models.<br />Connected.</h1><p className="intro">Explore the structure of your Django project as a living diagram.</p>
            <form onSubmit={openProject}><label htmlFor="project-path">Project directory</label><input id="project-path" value={path} onChange={(event) => setPath(event.target.value)} placeholder="/path/to/your/django-project" required autoComplete="off" spellCheck={false} /><button className="open-button" type="submit" disabled={loading}>{loading ? 'Scanning…' : 'Open project'}<span>↗</span></button></form>
            {project && <div className="active-project" title={project}><span>OPEN PROJECT</span><div>{project}</div></div>}
            {graph && <><div className="stats"><div><strong>{graph.nodes.length}</strong><span>Models</span></div><div><strong>{graph.edges.length}</strong><span>Relations</span></div></div>
                <div className="section-label filter-label">EXPLORE</div><label htmlFor="model-search">Find a model or field</label><input id="model-search" type="search" placeholder="Search models…" value={search} onChange={(event) => setSearch(event.target.value)} /><label htmlFor="app-filter">Django app</label><select id="app-filter" value={app} onChange={(event) => setApp(event.target.value)}><option value="">All apps</option>{apps.map((item) => <option key={item}>{item}</option>)}</select>
            </>}
            {graph && <MigrationPanel key={project} project={project} revision={revision} />}
            <div className="sidebar-foot"><span>◆ Primary key · ◇ Unique field</span><span>Double-click a model to edit fields</span>{revision > 0 && <span>Snapshot {revision}</span>}</div>
        </aside><section className="diagram-area" aria-label="Model diagram">
            {error && <div className="error-banner" role="alert"><strong>Project needs attention</strong><span>{error}</span></div>}
            {loading ? <div className="welcome"><div className="spinner" /><h2>Reading your models</h2><p>Discovering fields and connections…</p></div> : graph?.nodes.length ? <Diagram graph={graph} project={project} search={search} app={app} /> : <div className="welcome"><div className="welcome-symbol">{graph ? '∅' : '⌘'}</div><span className="section-label">{graph ? 'SCAN COMPLETE' : 'A CLEARER VIEW OF YOUR DATA'}</span><h2>{graph ? 'No models found' : 'See how it all connects.'}</h2><p>{graph ? 'Check that this directory contains Django models.py files or models packages.' : 'Open a local Django project to explore its models, fields, and relationships.'}</p>{!graph && <div className="welcome-chips"><span>Model discovery</span><span>Relationship graph</span><span>Live updates</span></div>}</div>}
            {!!graph?.diagnostics.length && <details className="diagnostics"><summary>{graph.diagnostics.length} scan {graph.diagnostics.length === 1 ? 'diagnostic' : 'diagnostics'} <span>Some constructs need attention</span></summary><ul>{graph.diagnostics.map((diagnostic, index) => <li key={`${diagnostic.code}-${index}`}><span className={`severity ${diagnostic.severity}`}>{diagnostic.severity}</span><div><strong>{diagnostic.message}</strong><small>{diagnostic.code}{diagnostic.file && ` · ${diagnostic.file}${diagnostic.line ? `:${diagnostic.line}` : ''}`}</small></div></li>)}</ul></details>}
        </section></div>
    </main>;
}
