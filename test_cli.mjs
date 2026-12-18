import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,delimiter} from 'node:path';
import register from './research/cli.mjs';

test('Pi launches the CLI directly, without a shell, and only publishes the activity summary',async t=>{
  let tool; register({registerTool:x=>tool=x});
  const dir=await mkdtemp(join(tmpdir(),'debate-cli-'));t.after(()=>rm(dir,{recursive:true,force:true}));
  const orig=process.env.PATH,key=process.env.PARALLEL_API_KEY;
  process.env.PATH=dir+delimiter+orig;process.env.PARALLEL_API_KEY='fixture_only';
  t.after(()=>{process.env.PATH=orig;if(key===undefined) delete process.env.PARALLEL_API_KEY;else process.env.PARALLEL_API_KEY=key;});
  await writeFile(join(dir,'parallel-cli'),`#!/usr/bin/env node\nif(process.argv.includes('FAIL'))process.exit(4);console.log(JSON.stringify({argv:process.argv.slice(2),auth:process.env.PARALLEL_API_KEY==='fixture_only'}));`,{mode:0o700});
  const updates=[];const invoke=argv=>tool.execute('id',{argv},undefined,u=>updates.push(u.details.activity),{cwd:dir});
  const argv=['search','Compare $(echo literal) prices','--mode','fast','--json'];
  assert.deepEqual(JSON.parse((await invoke(argv)).content[0].text),{argv,auth:true});
  assert.match(updates[0],/^parallel-cli search/);assert.ok(!updates[0].includes('fixture_only'));
  assert.deepEqual(JSON.parse((await invoke(['extract','https://example.org'])).content[0].text).argv,['extract','https://example.org']);
  for(const args of [['bash'],['monitor','create'],['search','x','-ofile'],['extract','x','--output=file']]) await assert.rejects(invoke(args),/not enabled/);
  assert.equal(updates.length,2);await assert.rejects(invoke(['search','FAIL']),/API error/);
});
