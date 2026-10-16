from typing import Any, Literal
from pydantic import BaseModel, Field


class FieldSchema(BaseModel):
    id: str
    name: str
    type: str
    primary_key: bool = False
    nullable: bool = False
    unique: bool = False
    inherited_from: str | None = None
    options: dict[str, Any] = Field(default_factory=dict)


class EdgeSchema(BaseModel):
    id: str
    source: str
    target: str
    field: str
    relation: Literal['ForeignKey', 'OneToOneField', 'ManyToManyField', 'Inheritance']
    related_name: str | None = None
    on_delete: str | None = None
    through: str | None = None


class NodeSchema(BaseModel):
    id: str
    name: str
    module: str
    app: str
    file: str
    abstract: bool = False
    proxy: bool = False
    fields: list[FieldSchema] = Field(default_factory=list)


class DiagnosticSchema(BaseModel):
    severity: Literal['warning', 'error']
    code: str
    message: str
    file: str | None = None
    line: int | None = None


class GraphSchema(BaseModel):
    nodes: list[NodeSchema] = Field(default_factory=list)
    edges: list[EdgeSchema] = Field(default_factory=list)
    diagnostics: list[DiagnosticSchema] = Field(default_factory=list)
