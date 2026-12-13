// Minimal Cloudflare D1 binding backed by node:sqlite, so Worker API tests run real SQL.
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';

function plain(row) {
  return row ? { ...row } : null;
}

class BoundStatement {
  constructor(db, sql, params) {
    this.db = db;
    this.sql = sql;
    this.params = params;
  }

  bind(...params) {
    return new BoundStatement(this.db, this.sql, params);
  }

  async all() {
    const rows = this.db.prepare(this.sql).all(...this.params).map(plain);
    return { results: rows, success: true, meta: { rows_read: rows.length } };
  }

  async first(column) {
    const row = plain(this.db.prepare(this.sql).get(...this.params));
    if (!row) return null;
    return column === undefined ? row : row[column];
  }

  async run() {
    const info = this.db.prepare(this.sql).run(...this.params);
    return { success: true, meta: { changes: info.changes } };
  }
}

export function createD1(path = ':memory:') {
  const db = new DatabaseSync(path);
  return {
    raw: db,
    prepare(sql) {
      return new BoundStatement(db, sql, []);
    },
    async batch(statements) {
      return Promise.all(statements.map((s) => s.all()));
    },
    exec(sql) {
      db.exec(sql);
    },
  };
}

export function applyMigrations(d1) {
  for (const file of ['0001_init.sql', '0002_aspect_index.sql', '0003_artist_index.sql', '0004_media_type.sql']) {
    const sql = readFileSync(new URL(`../migrations/${file}`, import.meta.url), 'utf8');
    d1.exec(sql);
  }
}
