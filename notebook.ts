import { Type } from 'typebox';
import type { ExtensionAPI } from '@earendil-works/pi-coding-agent';
import store from './notebook_store.cjs';

export default function notebook(pi: ExtensionAPI) {
  const archive=process.env.DEBATE_NOTEBOOK_ARCHIVE, role=process.env.DEBATE_NOTEBOOK_ROLE;
  if (!archive || !role || !['Explorer','Researcher'].includes(role)) return;
  let round=0;
  pi.on('before_agent_start', e=>{
    round=0;
    if(e.prompt.startsWith('Debate turn:\n')) {
      try {const data=JSON.parse(e.prompt.slice('Debate turn:\n'.length)); if(Number.isInteger(data.round)) round=data.round;} catch { /* non-debate prompt */ }
    }
  });
  pi.registerTool({name:'notebook_save',label:'Save notebook note',
    description:'Optionally jot a short observation, lead, or source in your own private notebook. This does not message your counterpart. No need to save something every round. Do not store credentials or copy private founder messages.',
    parameters:Type.Object({text:Type.String({minLength:1,maxLength:400})}),
    async execute(_id, args){if(!round) throw Error('No active debate turn.'); const text=await store.save(archive,role,round,args);return {content:[{type:'text',text}],details:{}};}
  });
  pi.registerTool({name:'notebook_search',label:'Recall notebook notes',description:'Optional local keyword search of your own private notes. Returns at most 3 short notes with round numbers. A saved hunch is not evidence. Try alternate words if needed.',
    parameters:Type.Object({query:Type.String({minLength:1,maxLength:160})}),
    async execute(_id,{query}){const hits=store.search(archive,role,query);return {content:[{type:'text',text:hits.length?JSON.stringify(hits):'No matching notes.'}],details:{}};}
  });
}
