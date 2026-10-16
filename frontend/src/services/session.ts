// Each project subscription owns a session. A reconnect starts a new revision
// sequence because the backend may have disposed and recreated its watcher.
export class GraphSession {
    active = true;
    private lastRevision = -1;
    reconnect() { if (this.active) this.lastRevision = -1; }
    close() { this.active = false; }
    accept(revision: number) {
        if (!this.active || !Number.isInteger(revision) || revision < 0 || revision < this.lastRevision) return false;
        this.lastRevision = revision;
        return true;
    }
}
