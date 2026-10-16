import assert from 'node:assert/strict';
import { test } from 'node:test';
import { GraphSession } from '../src/services/session.ts';

test('a restarted watcher can replace revision 50 with revision zero after reconnect', () => {
    const session = new GraphSession();
    assert.equal(session.accept(50), true);
    assert.equal(session.accept(49), false);
    session.reconnect();
    assert.equal(session.accept(0), true);
    assert.equal(session.accept(1), true);
    assert.equal(session.accept(0), false);
});

test('queued updates from a closed project cannot affect the new project', () => {
    const previous = new GraphSession();
    previous.accept(12);
    previous.close();
    const current = new GraphSession();
    assert.equal(current.accept(0), true);
    previous.reconnect();
    assert.equal(previous.active, false);
    assert.equal(previous.accept(13), false);
    assert.equal(previous.accept(0), false);
    assert.equal(current.accept(1), true);
});

test('invalid revisions do not poison the connection sequence', () => {
    const session = new GraphSession();
    for (const revision of [NaN, Infinity, -1, 1.5]) assert.equal(session.accept(revision), false);
    assert.equal(session.accept(0), true);
});
