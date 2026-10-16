export interface Field {
    id: string;
    name: string;
    type: string;
    primary_key: boolean;
    nullable: boolean;
    unique: boolean;
    inherited_from?: string | null;
    options: Record<string, unknown>;
}
export interface Model {
    id: string;
    name: string;
    module: string;
    app: string;
    file: string;
    abstract: boolean;
    proxy: boolean;
    fields: Field[];
}
export interface Relationship {
    id: string;
    source: string;
    target: string;
    field: string;
    relation: string;
    related_name?: string | null;
    on_delete?: string | null;
    through?: string | null;
}
export interface Diagnostic {
    severity: 'warning' | 'error';
    code: string;
    message: string;
    file?: string | null;
    line?: number | null;
}
export interface Graph {
    nodes: Model[];
    edges: Relationship[];
    diagnostics: Diagnostic[];
}
