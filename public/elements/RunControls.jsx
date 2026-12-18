import { useEffect, useState } from 'react';

import { Textarea } from '@/components/ui/textarea';

const ROUND_CHOICES=[1,2,3,4,5,6,8,10,12,15,20,30,50,100];

function speak(){
  try{const u=new SpeechSynthesisUtterance('dialectic');u.rate=0.85;u.lang='en-US';window.speechSynthesis.cancel();window.speechSynthesis.speak(u);}catch(e){}
}

function Speaker(){
  return <button type="button" className="dx-speak" aria-label="Pronounce dialectic" onClick={speak}>
    <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16 8.5a5 5 0 010 7M18.5 6a8.5 8.5 0 010 12" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round"/></svg>
  </button>;
}

function Entry(){
  return <div className="dx-entry">
    <Speaker />
    <h1 className="dx-word">dialectic</h1>
    <div className="dx-pron"><span className="dx-ipa">/ˌdaɪ.əˈlek.tɪk/</span><span>·</span><i>noun</i></div>
    <p className="dx-def">A <b>dialectic</b> is <mark>the pursuit of truth through the exchange of opposing ideas.</mark></p>
  </div>;
}

export default function RunControls() {
  const [brief,setBrief]=useState(''), [rounds,setRounds]=useState('10'), [checkpoint,setCheckpoint]=useState(false);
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
  const max=props.maxRounds||1000;
  const saved=props.id?{id:props.id,completed:props.rounds}:((props.archives||[]).find(x=>x.id===source)||(props.archives||[])[0]);
  const total=endAt??String((saved?.completed||0)+1);
  function valid(v,min){return v!==''&&Number.isInteger(Number(v))&&Number(v)>=min&&Number(v)<=max;}
  const extend=saved&&saved.completed<max&&<div className="dx-stack">
    {!props.id&&<label className="dx-field"><span>Debate</span><select aria-label="Saved debate" className="dx-select" value={saved.id} onChange={e=>{setSource(e.target.value);setEndAt(null);}}>{(props.archives||[]).map(x=><option key={x.id} value={x.id}>{x.title} · {x.completed} rounds</option>)}</select></label>}
    <p className="dx-muted">{saved.completed} {saved.completed===1?'round':'rounds'} complete. Want to keep going?</p>
    <label className="dx-field"><span>Continue through round</span><input aria-label="Continue through round" type="number" min={saved.completed+1} max={max} step="1" className="dx-select" style={{width:96}} value={total} onChange={e=>setEndAt(e.target.value)} /></label>
    <label className="dx-check"><input type="checkbox" checked={checkpoint} onChange={e=>setCheckpoint(e.target.checked)} /> Pause between rounds</label>
    <div><button className="dx-primary" disabled={busy||!valid(total,saved.completed+1)} onClick={()=>act('restore',{id:saved.id,rounds:Number(total),checkpoint})}>Prepare continuation →</button></div>
    <small className="dx-muted">Opens paused, so you can add a note before resuming.</small>
  </div>;

  if(!props.id && showSaved) return <section className="dx-home" aria-label="Past debates">
    <Entry />
    <h2 className="dx-ask">Past debates</h2>
    {extend||<p className="dx-muted">No finished debates yet.</p>}
    <div className="dx-links"><button className="dx-link" onClick={()=>setShowSaved(false)}>← New debate</button></div>
    {err&&<p role="alert" className="dx-err">{err}</p>}
  </section>;

  if(!props.id) {
    const choices=ROUND_CHOICES.includes(Number(rounds))?ROUND_CHOICES:[...ROUND_CHOICES,Number(rounds)].sort((a,b)=>a-b);
    const ready=!busy&&brief.trim()&&valid(rounds,1);
    return <section className="dx-home" aria-label="Debate setup">
      <Entry />
      <h2 className="dx-ask">What are you thinking about?</h2>
      <div className="dx-box">
        <textarea aria-label="Your idea" className="dx-input" rows={4} value={brief} maxLength={20000} onChange={e=>setBrief(e.target.value)}
          onKeyDown={e=>{if(e.key==='Enter'&&(e.metaKey||e.ctrlKey)&&ready)act('start',{brief,rounds:Number(rounds),checkpoint});}}
          placeholder="I’m thinking of building an app that turns vacation footage into cinematic films." />
        <div className="dx-row">
          <label className="dx-rounds"><select aria-label="Rounds" value={rounds} onChange={e=>setRounds(e.target.value)}>{choices.map(n=><option key={n} value={String(n)}>{n} {n===1?'round':'rounds'}</option>)}</select><span aria-hidden="true">▾</span></label>
          <label className="dx-check"><input type="checkbox" checked={checkpoint} onChange={e=>setCheckpoint(e.target.checked)} /> Pause between rounds</label>
          <button className="dx-primary" disabled={!ready} onClick={()=>act('start',{brief,rounds:Number(rounds),checkpoint})}>Start debate →</button>
        </div>
      </div>
      <div className="dx-links">
        <button className="dx-link" onClick={()=>setBrief(props.preset)}>Try an example</button>
        {saved&&<button className="dx-link" onClick={()=>setShowSaved(true)}>Past debates</button>}
      </div>
      <p className="dx-fine">{props.research?'Web research is on: search queries and links go to Parallel.':'Web research is off: no live sources will be checked.'} Starting sends your idea to your AI provider and may incur charges.</p>
      {err&&<p role="alert" className="dx-err">{err}</p>}
    </section>;
  }

  const live=props.status==='Running', paused=props.status==='Paused';
  const state=props.cancel?'Interrupting…':live&&props.hold?'Pausing after this turn':live?'In progress':props.status==='Finished'?'Finished':props.status;
  return <section className="dx-panel" aria-label="Debate controls">
    <div aria-live="polite" className="dx-status"><span className={'dx-dot'+(live?' on':'')} /> <strong>{state}</strong><p>{props.status==='Finished'?`${props.rounds} ${props.rounds===1?'round':'rounds'} · Decision ready`:`Round ${props.round} of ${props.rounds} · ${props.role==='Decision Writer'?'Writing the decision':props.role}`}</p></div>
    <div className="dx-btns">{live&&<button className="dx-ghost" disabled={busy||props.hold||!!props.cancel} onClick={()=>act('pause')}>Pause after turn</button>}
    {live&&<button className="dx-ghost" disabled={busy||!!props.cancel} onClick={()=>act('interrupt')}>Interrupt now</button>}
    {paused&&<button className="dx-primary" disabled={busy} onClick={()=>act('resume')}>Resume debate →</button>}
    {(live||paused)&&<button className="dx-ghost" disabled={busy} onClick={()=>act('stop')}>Stop</button>}</div>
    {(live||paused)&&<div className="dx-stack">
      <h3 className="dx-h3">Jump in</h3>
      <label className="dx-field"><span>To</span><select aria-label="Send founder note to" className="dx-select" value={target} onChange={e=>{setTarget(e.target.value);sessionStorage.setItem(storage+'-to',e.target.value);}}>{['Both','Explorer','Researcher'].map(x=><option key={x}>{x}</option>)}</select></label>
      <Textarea aria-label="Founder note" rows={4} value={note} maxLength={8000} placeholder="What should change on their next turn?" onChange={e=>{setNote(e.target.value);sessionStorage.setItem(storage,e.target.value);}} />
      <div><button className="dx-ghost" disabled={busy||!note.trim()} onClick={async()=>{await act('note',{target,text:note});}}>Queue note</button></div>
      <small className="dx-muted">Notes reach each recipient on their next turn. Only shared notes go to the decision writer.</small></div>}
    {(props.notes||[]).map((n,i)=><div key={i} className="dx-note"><strong>Note {i+1} · {n.target}</strong><p>{n.text}</p><small className="dx-muted">{(n.target==='Both'?['Explorer','Researcher','Decision Writer']:[n.target]).map(r=>r+': '+(n.delivered[r]?'delivered R'+n.delivered[r]:live||paused?'queued':'not delivered')).join(' · ')}</small></div>)}
    {props.status==='Finished'&&extend}
    <div className="dx-btns dx-quiet">
      <button className="dx-link" onClick={()=>act('logs')}>{props.logs?'Hide technical log':'Show technical log'}</button>
      {!live&&!paused&&props.status!=='Ready'&&<button className="dx-link" onClick={()=>act('export')}>Download run record</button>}
    </div>
    {err&&<p role="alert" className="dx-err">{err}</p>}
  </section>;
}
