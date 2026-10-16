import { Background, Controls, MiniMap, ReactFlow, MarkerType, applyNodeChanges, type Edge, type ReactFlowInstance } from '@xyflow/react';
import type { ELK } from 'elkjs/lib/elk.bundled.js';
import { useEffect, useRef, useState } from 'react';
import { ModelNodeCard, type ModelNode } from './ModelNode';
import { FieldEditor } from './FieldEditor';
import type { Model } from '../../types/graph';
import type { Graph } from '../../types/graph';
let elkPromise: Promise<ELK> | undefined;
function getLayoutEngine() {
    return elkPromise ||= import('elkjs/lib/elk.bundled.js').then(({ default: Engine }) => new Engine());
}
const nodeTypes = { model: ModelNodeCard };

export function Diagram({ graph, project, search, app }: { graph: Graph; project: string; search: string; app: string }) {
    const [editing, setEditing] = useState<Model | null>(null);
    const [nodes, setNodes] = useState<ModelNode[]>([]);
    const [edges, setEdges] = useState<Edge[]>([]);
    const [layoutError, setLayoutError] = useState('');
    const nodesRef = useRef<ModelNode[]>([]);
    const projectRef = useRef(project);
    const flow = useRef<ReactFlowInstance<ModelNode, Edge> | null>(null);
    const generation = useRef(0);
    const [layoutVersion, setLayoutVersion] = useState(0);
    const forceLayout = useRef(false);
    useEffect(() => {
        const run = ++generation.current;
        const newProject = projectRef.current !== project;
        projectRef.current = project;
        const previous = new Map((newProject ? [] : nodesRef.current).map((node) => [node.id, node]));
        const relayout = forceLayout.current;
        forceLayout.current = false;
        const mapped: ModelNode[] = graph.nodes.map((model) => ({
            id: model.id, type: 'model', data: { model },
            position: previous.get(model.id)?.position || { x: 0, y: 0 },
            selected: previous.get(model.id)?.selected || false,
        }));
        const mappedEdges: Edge[] = graph.edges.map((edge) => ({
            id: edge.id, source: edge.source, target: edge.target,
            sourceHandle: graph.nodes.find((node) => node.id === edge.source)?.fields.some((field) => field.name === edge.field) ? edge.field : 'model',
            label: `${edge.field} · ${edge.relation}`, type: 'smoothstep',
            markerEnd: { type: MarkerType.ArrowClosed, color: '#8497b0' },
            style: { stroke: '#8497b0', strokeWidth: 1.5 },
            labelStyle: { fill: '#526179', fontSize: 10 }, labelBgStyle: { fill: '#f7f9fc' },
            data: { relationship: edge },
        }));
        const commit = (result: ModelNode[], fit: boolean) => {
            if (run !== generation.current) return;
            const latest = new Map(nodesRef.current.map((node) => [node.id, node]));
            const placed: ModelNode[] = [];
            const merged = result.map((node) => {
                const current = latest.get(node.id);
                const before = previous.get(node.id);
                const dragged = current && before && (current.position.x !== before.position.x || current.position.y !== before.position.y);
                return { ...node, position: !newProject && current && (!relayout || dragged) ? current.position : node.position, selected: !newProject && current ? current.selected : node.selected };
            });
            // Place preserved models first. New cards must not overlap manually
            // positioned cards, even if ELK chose that old location.
            for (const node of merged.filter((item) => previous.has(item.id))) placed.push(node);
            for (const node of merged.filter((item) => !previous.has(item.id))) {
                const position = { ...node.position };
                const height = 83 + Math.max(1, node.data.model.fields.length) * 29;
                while (placed.some((other) => position.x < other.position.x + 325 && position.x + 325 > other.position.x && position.y < other.position.y + 118 + Math.max(1, other.data.model.fields.length) * 29 && position.y + height + 35 > other.position.y)) position.y += height + 65;
                node.position = position;
                placed.push(node);
            }
            nodesRef.current = merged;
            setNodes(merged); setEdges(mappedEdges);
            if (fit) requestAnimationFrame(() => { if (run === generation.current) void flow.current?.fitView({ padding: 0.15, duration: 300 }); });
        };
        if (!relayout && mapped.every((node) => previous.has(node.id))) { commit(mapped, false); return; }
        setLayoutError('');
        getLayoutEngine().then((elk) => elk.layout({ id: 'root', layoutOptions: {
            'elk.algorithm': 'layered', 'elk.direction': 'RIGHT',
            'elk.spacing.nodeNode': '65', 'elk.layered.spacing.nodeNodeBetweenLayers': '120',
        }, children: mapped.map((node) => ({ id: node.id, width: 290, height: 83 + Math.max(1, node.data.model.fields.length) * 29 })),
        edges: mappedEdges.map((edge) => ({ id: edge.id, sources: [edge.source], targets: [edge.target] })),
        })).then((layout) => {
            const positions = new Map(layout.children?.map((node) => [node.id, { x: node.x || 0, y: node.y || 0 }]));
            commit(mapped.map((node) => ({ ...node, position: !relayout && previous.has(node.id) ? node.position : positions.get(node.id) || node.position })), !previous.size || relayout);
        }).catch(() => {
            if (run !== generation.current) return;
            setLayoutError('Automatic layout failed. Models are arranged in a grid.');
            commit(mapped.map((node, index) => ({ ...node, position: previous.get(node.id)?.position || { x: index % 4 * 380, y: Math.floor(index / 4) * 500 } })), true);
        });
        const generationCounter = generation;
        return () => { generationCounter.current++; };
    }, [graph, project, layoutVersion]);
    const query = search.trim().toLowerCase();
    const visible = new Set(nodes.filter((node) => (!app || node.data.model.app === app) && (!query || `${node.data.model.name} ${node.data.model.module} ${node.data.model.fields.map((field) => field.name).join(' ')}`.toLowerCase().includes(query))).map((node) => node.id));
    return <div className="diagram-canvas">
        <div className="canvas-toolbar"><span>{visible.size} of {nodes.length} models</span><button onClick={() => { forceLayout.current = true; setLayoutVersion((value) => value + 1); }}>Arrange models</button></div>
        {layoutError && <div className="layout-error" role="status">{layoutError}</div>}
        {nodes.length > 0 && !visible.size && <div className="canvas-empty">No models match your filters.</div>}
        {editing && <FieldEditor key={`${project}:${editing.id}`} model={editing} project={project} close={() => setEditing(null)} />}
        <ReactFlow<ModelNode, Edge> nodes={nodes.map((node) => ({ ...node, hidden: !visible.has(node.id) }))} edges={edges.map((edge) => ({ ...edge, hidden: !visible.has(edge.source) || !visible.has(edge.target) }))} nodeTypes={nodeTypes}
            onNodeDoubleClick={(_, node) => setEditing(node.data.model)}
            onInit={(instance) => { flow.current = instance; }}
            onNodesChange={(changes) => { setNodes((current) => { const next = applyNodeChanges(changes, current); nodesRef.current = next; return next; }); }}
            minZoom={0.08} maxZoom={1.8} fitView proOptions={{ hideAttribution: true }}>
            <Background gap={24} color="#dbe2ec" /><MiniMap pannable zoomable nodeColor="#a7bcd8" maskColor="rgba(241,245,250,.7)" /><Controls />
        </ReactFlow>
    </div>;
}
