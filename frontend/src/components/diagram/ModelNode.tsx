import { Handle, Position, useUpdateNodeInternals, type Node, type NodeProps } from '@xyflow/react';
import { useEffect } from 'react';
import type { Model } from '../../types/graph';
export type ModelNode = Node<{ model: Model }, 'model'>;
export function ModelNodeCard({ id, data, selected }: NodeProps<ModelNode>) {
    const { model } = data;
    const updateNodeInternals = useUpdateNodeInternals();
    useEffect(() => { updateNodeInternals(id); }, [id, model.fields, updateNodeInternals]);
    return <article className={`model-card${selected ? ' selected' : ''}`}>
        <Handle type="target" position={Position.Left} />
        <header title={`${model.module} · ${model.file}`}><span className="model-app">{model.app || model.module}</span><h3>{model.name}</h3>
            {(model.abstract || model.proxy) && <span className="model-kind">{model.abstract ? 'abstract' : 'proxy'}</span>}
        </header>
        <div className="model-fields">{model.fields.map((field) => <div className="field-row" key={field.id} title={`${field.inherited_from ? `Inherited from ${field.inherited_from}. ` : ''}${field.nullable ? 'Nullable. ' : ''}${field.unique ? 'Unique.' : ''}`}>
            <span className={`field-key${field.primary_key ? ' primary' : ''}`}>{field.primary_key ? '◆' : field.unique ? '◇' : '·'}</span>
            <span className="field-name">{field.name}{field.nullable && <small>?</small>}</span><span className="field-type">{field.type}</span>
            <Handle type="source" position={Position.Right} id={field.name} />
        </div>)}{!model.fields.length && <div className="no-fields">No declared fields</div>}</div>
        <Handle type="source" position={Position.Bottom} id="model" />
    </article>;
}
