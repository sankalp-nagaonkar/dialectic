// One local SQLite file per debate and role. No embeddings or automatic prompt injection.
const { DatabaseSync } = require('node:sqlite');
const fs = require('node:fs');

function openBook(archive, role, write) {
  if (!['Explorer','Researcher'].includes(role) || !/^[a-f0-9]{32}$/.test(require('node:path').basename(archive))) throw Error('Unknown notebook.');
  const path=archive+'.'+role.toLowerCase()+'.notebook.sqlite';
  if (!write && !fs.existsSync(path)) return null;
  if (write) fs.closeSync(fs.openSync(path,'a',0o600));
  const db=new DatabaseSync(path,{readOnly:!write});
  if(write) db.exec(`CREATE VIRTUAL TABLE IF NOT EXISTS notes USING fts5(text, round UNINDEXED, tokenize='porter unicode61')`);
  return db;
}

function save(archive,role,round,{text}) {
  text=text.trim();
  if (!text || text.length>400) throw Error('Use 1–400 characters.');
  const db=openBook(archive,role,true);
  try {
    db.exec('BEGIN IMMEDIATE');
    if(db.prepare('SELECT rowid FROM notes WHERE text=?').get(text)) return 'Already saved.';
    db.prepare('INSERT INTO notes(text,round) VALUES(?,?)').run(text,round);
    db.exec('COMMIT'); return 'Private note saved.';
  } finally {db.close();}
}

function search(archive,role,query) {
  const terms=[...new Set((query.slice(0,160).match(/[\p{L}\p{N}]+/gu)||[]).slice(0,10))];
  if(!terms.length) return [];
  const db=openBook(archive,role,false); if(!db) return [];
  try {return db.prepare('SELECT text,round FROM notes WHERE notes MATCH ? ORDER BY bm25(notes),rowid DESC LIMIT 3').all(terms.map(t=>'"'+t+'"').join(' OR '));}
  finally {db.close();}
}
module.exports={save,search};
