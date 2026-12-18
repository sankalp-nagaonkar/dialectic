const {test}=require('node:test');
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {save,search}=require('./notebook_store.cjs');

test('private scoped notebooks with bounded recall and duplicate suppression',t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'zk-book-'));t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const f=path.join(dir,'a'.repeat(32));
 assert.deepEqual(search(f,'Researcher','budgets'),[]);assert.deepEqual(fs.readdirSync(dir),[]);
 assert.equal(save(f,'Researcher',4,{text:'Ask about budgets for souvenirs.'}),'Private note saved.');
 assert.equal(save(f,'Researcher',5,{text:'Ask about budgets for souvenirs.'}),'Already saved.');
 let r=search(f,'Researcher','budget');assert.equal(r.length,1);assert.equal(r[0].round,4);
 assert.equal(search(f,'Explorer','souvenir').length,0);assert.throws(()=>search(f,'Decision Writer','budget'));
 assert.throws(()=>save(f,'Explorer',2,{text:'X'.repeat(401)}));
 for(let i=0;i<5;i++)save(f,'Explorer',i+1,{text:`Rafting observation ${i}`});
 assert.equal(search(f,'Explorer','rafting').length,3);assert.equal(search(f,'Researcher','rafting').length,0);
 assert.equal(search(path.join(dir,'b'.repeat(32)),'Researcher','budget').length,0);
 assert.equal(fs.statSync(path.join(dir,'a'.repeat(32)+'.researcher.notebook.sqlite')).mode&0o777,0o600);
});
