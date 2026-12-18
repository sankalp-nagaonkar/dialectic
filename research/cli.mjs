// A Pi tool, not a dashboard service. Run the installed binary with literal argv (no shell).
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';

const run = promisify(execFile);
const options = new Set(('-q --query --mode --max-results --include-domains --exclude-domains --after-date --location '+
  '--objective --full-content --full-content-max-chars --no-excerpts --excerpt-max-chars-total --excerpt-max-chars-per-result '+
  '--max-age-seconds --timeout-seconds --disable-cache-fallback --session-id --client-model --json --help').split(' '));

export default function register(pi) {
  pi.registerTool({
    name:'parallel_cli', label:'Parallel CLI',
    description:'Run parallel-cli directly. Pass search or extract and its arguments as separate strings (no shell quoting); --help and --version are also available. Return output to this session, not a file.',
    parameters:{type:'object',properties:{argv:{type:'array',minItems:1,maxItems:64,items:{type:'string',minLength:1,maxLength:5000}}},required:['argv'],additionalProperties:false},
    async execute(_id,{argv},signal,onUpdate,ctx) {
      const [command,...rest]=argv;
      const info=argv.length===1 && ['--help','--version'].includes(command);
      if (!info && (!['search','extract'].includes(command) || rest.some(a=>a.startsWith('-') && !options.has(a.split('=',1)[0]))))
        throw Error('Use search, extract, --help or --version, with separate CLI arguments. Shell, file output, and background jobs are not enabled.');
      const env={PATH:process.env.PATH, HOME:process.env.HOME, PYTHON_DOTENV_DISABLED:'1'};
      for (const key of ['PARALLEL_API_KEY','XDG_CONFIG_HOME','HTTPS_PROXY','NO_PROXY','SSL_CERT_FILE','LANG']) {
        if (process.env[key]) env[key]=process.env[key];
      }
      // Only this deliberate activity summary is public. Raw tool results stay in Pi.
      const activity=['parallel-cli',...argv].map(a=>/^[\w.:/=-]+$/.test(a)?a:JSON.stringify(a)).join(' ').slice(0,1600);
      onUpdate?.({content:[],details:{activity}});
      try {
        const {stdout}=await run('parallel-cli',argv,{env,cwd:ctx.cwd,signal,timeout:120000,maxBuffer:4*1024*1024});
        const text=stdout.length>32000 ? stdout.slice(0,32000)+'\n[Output clipped; narrow the query or excerpt budget.]' : stdout;
        return {content:[{type:'text',text:text || '(No output)'}],details:{}};
      } catch(e) {
        if(signal?.aborted) throw Error('CLI call interrupted.');
        if(e.code==='ENOENT') throw Error('parallel-cli is not installed on the Pi host.');
        // Never return the spawn error object (it may include environment or command data).
        const reason={2:'invalid arguments; consult subcommand --help',3:'authentication failed',4:'API error',5:'service timeout'}[e.code];
        throw Error('Parallel CLI failed: '+(reason || (e.killed?'timed out':'no usable response'))+'.');
      }
    }
  });
}
