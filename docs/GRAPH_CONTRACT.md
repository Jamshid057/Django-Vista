# Graph contract

`django_vista.build_graph(root: Path)` returns a Pydantic `GraphSchema`. It never
imports or executes project source. Invalid directories raise `ValueError`; the
HTTP layer returns status 400 for an invalid selected root.

- `nodes`: stable `id` (`module.Class` relative to root), `name`, `module`, `app`,
  `file` (absolute source path), `abstract`, `proxy`, `fields`.
- Fields: `id` (`model-id.field-name`), `name`, `type`, `primary_key`, `nullable`,
  `unique`, `inherited_from` (source model ID or null), `options` (literal values
  or source expression strings).
- `edges`: stable `id`, `source`, `target`, `field`, `relation`, `related_name`,
  `on_delete`, `through`. Relations are `ForeignKey`, `OneToOneField`,
  `ManyToManyField`, or `Inheritance`. Target must be an emitted model ID.
- `diagnostics`: `severity` (`warning` or `error`), `code`, `message`, nullable
  `file` and `line`. A bad file does not discard valid files.

Abstract models remain visible. Their fields are copied into subclasses, with
subclass declarations taking precedence; setting an abstract field to `None`
removes it. Proxy models show their parent's fields. Concrete inheritance emits
an `Inheritance` edge and an implicit parent pointer. Concrete models receive an
implicit `AutoField` if no primary key exists; project DEFAULT_AUTO_FIELD settings
are not evaluated, and the field options explicitly indicate this limitation.

A relation target written as `settings.AUTH_USER_MODEL` resolves to the model named
by a top-level `AUTH_USER_MODEL = "app.Model"` assignment in any scanned source file.
If no scanned file sets it, or scanned files disagree, the relation stays unresolved
(`unresolved_relation`) rather than defaulting to `auth.User`. Classes extending
Django's `AbstractUser`, `AbstractBaseUser` or `PermissionsMixin` are models, but
the fields they inherit from those bases are not shown; `unresolved_base` reports it.

Imports and re-exports, aliases, local and cross-module bases, AppConfig labels,
Meta app_label, split models packages, common Django fields, static relation
strings, explicit through models and literal field options are supported.
Model names resolve within their app; ambiguous or missing targets produce
`unresolved_relation` diagnostics instead of guessed edges. Abstract self
relationships resolve against each concrete subclass. Proxy self relationships
retain their concrete model target. Primary keys are unique; an explicit non-key
id without another primary key produces invalid_primary_key rather than a
duplicate implicit field. Unresolved through models retain their source metadata
and emit unresolved_through diagnostics.

Dynamic model/field factories, wildcard imports, conditional definitions,
external package model definitions and custom field behavior are not evaluated.
Custom field names ending in Field produce `unsupported_field` warnings. Static
unresolved bases produce `unresolved_base`; invalid sources produce
`source_error`; cycles produce `inheritance_cycle`. No migrations, environments,
node_modules, caches, hidden directories or symlink targets are scanned.

Explicit OneToOneField parent_link declarations are reused as Inheritance edges,
with no extra synthetic pointer or duplicate relation. CompositePrimaryKey is
represented as a primary/unique field with options.component_fields. Field options
that cannot be represented in JSON, such as binary defaults, remain source strings.
GenericForeignKey and GenericRelation produce unsupported_field diagnostics.

GET /graph?project=path returns this graph. Invalid directories return HTTP 400.
WebSocket /ws?project=path sends {type: "snapshot", revision: integer, graph: ...}
and {type: "error", message: string}. Revisions increase within a watcher session
and may restart at zero after reconnect, so clients reset their revision guard on
each new connection. The first message includes the current snapshot. A project
observer is shared by its subscribers and stops after the final disconnect.
