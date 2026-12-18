import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';

export default function RunControls() {
  const [brief,setBrief]=useState(''), [rounds,setRounds]=useState('3'), [checkpoint,setCheckpoint]=useState(false);
  const [source,setSource]=useState(''), [endAt,setEndAt]=useState(null), [showSaved,setShowSaved]=useState(false);
  const storage='debate-note-'+(props.id||'setup');
  const [note,setNote]=useState(()=>sessionStorage.getItem(storage)||''), [target,setTarget]=useState(()=>sessionStorage.getItem(storage+'-to')||'Both');
  const [busy,setBusy]=useState(false), [err,setErr]=useState('');
  useEffect(()=>{
    const last=(props.notes||[]).at(-1);
    if(last && last.target===target && last.text===note.trim()) {setNote('');sessionStorage.removeItem(storage);}
  },[(props.notes||[]).length]);
  async function act(op,fields={}) {
    if(busy)return; setBusy(true); setErr('');
    try { const r=await callAction({name:'debate_control',payload:{op,...fields}}); if(!r.success)throw Error('Request failed.'); }
    catch(e){setErr('Could not send this action. Check the connection.');} finally {setBusy(false);}
  }
  const selectStyle={border:'1px solid currentColor',borderRadius:5,padding:'3px 8px',background:'var(--background)',color:'inherit'};
  const max=props.maxRounds||1000;
  const saved=props.id?{id:props.id,completed:props.rounds}:((props.archives||[]).find(x=>x.id===source)||(props.archives||[])[0]);
  const total=endAt??String((saved?.completed||0)+1);
  function valid(v,min){return v!==''&&Number.isInteger(Number(v))&&Number(v)>=min&&Number(v)<=max;}
  const extend=saved&&saved.completed<max&&<div className="flex flex-col gap-3">
    {!props.id&&<label>Saved debate <select aria-label="Saved debate" style={{...selectStyle,maxWidth:'100%'}} value={saved.id} onChange={e=>{setSource(e.target.value);setEndAt(null);}}>{(props.archives||[]).map(x=><option key={x.id} value={x.id}>{x.completed} rounds · {x.title} ({x.id.slice(0,6)})</option>)}</select></label>}
    <p>{saved.completed} rounds complete. The next round is {saved.completed+1}.</p>
    <label>Continue through round <input aria-label="Continue through round" type="number" min={saved.completed+1} max={max} step="1" style={{...selectStyle,width:90}} value={total} onChange={e=>setEndAt(e.target.value)} /></label>
    <label><input type="checkbox" checked={checkpoint} onChange={e=>setCheckpoint(e.target.checked)} /> Pause after each round</label>
    <Button size="sm" disabled={busy||!valid(total,saved.completed+1)} onClick={()=>act('restore',{id:saved.id,rounds:Number(total),checkpoint})}>Prepare continuation</Button>
    <small>Up to {max.toLocaleString()} total rounds. Opens paused so you can add a founder note before resuming.</small>
  </div>;
  if(!props.id && showSaved) return <section className="flex flex-col gap-3"><strong>Continue a saved debate</strong>{extend}<Button variant="outline" size="sm" onClick={()=>setShowSaved(false)}>Back to new debate</Button>{err&&<p role="alert">{err}</p>}</section>;
  if(!props.id) return <section className="flex flex-col gap-3" aria-label="Debate setup">
    <p>Watch two perspectives challenge each other, then get a recommendation.</p>
    <div className="flex gap-2 flex-wrap"><Button variant="outline" size="sm" onClick={()=>setBrief(props.preset)}>Try an example</Button>{saved&&<Button variant="outline" size="sm" onClick={()=>setShowSaved(true)}>Continue a saved debate</Button>}</div>
    <label>Founder brief<Textarea aria-label="Founder brief" rows={9} value={brief} maxLength={20000} onChange={e=>setBrief(e.target.value)} placeholder="Describe the opportunity and what you are unsure about…" /></label>
    <div className="flex gap-4 items-center flex-wrap"><label>Rounds <input aria-label="Rounds" type="number" min="1" max={max} step="1" style={{...selectStyle,width:90}} value={rounds} onChange={e=>setRounds(e.target.value)} /></label>
    <label><input type="checkbox" checked={checkpoint} onChange={e=>setCheckpoint(e.target.checked)} /> Pause after each round</label></div>
    <div><Button disabled={busy||!brief.trim()||!valid(rounds,1)} onClick={()=>act('start',{brief,rounds:Number(rounds),checkpoint})}>Start debate</Button></div>
    <small>{props.research?'Web research on. Parallel receives search queries and links.':'Web research off. No live sources will be checked.'} Starting sends your brief to your AI provider and may incur charges.</small>{err&&<p role="alert">{err}</p>}
  </section>;
  const live=props.status==='Running', paused=props.status==='Paused';
  return <section className="flex flex-col gap-4" aria-label="Debate controls">
    <div aria-live="polite"><strong>{props.cancel?'Interrupting…':live&&props.hold?'Pausing after this turn':props.status}</strong><p>Round {props.round} of {props.rounds} · {props.role}</p></div>
    <div className="flex gap-2 flex-wrap">{live&&<Button size="sm" variant="outline" disabled={busy||props.hold||!!props.cancel} onClick={()=>act('pause')}>Pause after turn</Button>}
    {live&&<Button size="sm" variant="outline" disabled={busy||!!props.cancel} onClick={()=>act('interrupt')}>Interrupt now</Button>}
    {paused&&<Button size="sm" disabled={busy} onClick={()=>act('resume')}>Resume debate</Button>}
    {(live||paused)&&<Button size="sm" variant="outline" disabled={busy} onClick={()=>act('stop')}>Stop debate</Button>}</div>
    {(live||paused)&&<><label>Send founder note to <select aria-label="Send founder note to" style={selectStyle} value={target} onChange={e=>{setTarget(e.target.value);sessionStorage.setItem(storage+'-to',e.target.value);}}>{['Both','Explorer','Researcher'].map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Founder note<Textarea aria-label="Founder note" rows={4} value={note} maxLength={8000} placeholder="What should change on their next turn?" onChange={e=>{setNote(e.target.value);sessionStorage.setItem(storage,e.target.value);}} /></label>
    <div><Button size="sm" variant="outline" disabled={busy||!note.trim()} onClick={async()=>{await act('note',{target,text:note});}}>Queue note</Button></div>
    <small>Notes reach each recipient on their next turn. Only shared notes go directly to the decision writer.</small></>}
    {(props.notes||[]).map((n,i)=><div key={i}><strong>Note {i+1} · {n.target}</strong><p>{n.text}</p><small>{(n.target==='Both'?['Explorer','Researcher','Decision Writer']:[n.target]).map(r=>r+': '+(n.delivered[r]?'delivered R'+n.delivered[r]:live||paused?'queued':'not delivered')).join(' · ')}</small></div>)}
    {props.status==='Finished'&&extend}
    {!live&&!paused&&props.status!=='Ready'&&<Button variant="outline" size="sm" onClick={()=>act('export')}>Download run record</Button>}
    {err&&<p role="alert">{err}</p>}
  </section>;
}
