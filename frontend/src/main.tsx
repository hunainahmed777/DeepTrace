import {useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Plus,X,FileVideo,Upload} from 'lucide-react'
import {Workspace} from './Analysis'
import {Configuration,Dataset,History,Measurements,Exports} from './Pages'
import {api,post,defaults,Analysis,Benchmark,Config,Hardware,Job,Video} from './types'
import './style.css'

function App(){
 const [page,tab]=useState('Analysis'),[hw,hardware]=useState<Hardware>(),[files,pick]=useState<File[]>([]),[cfg,config]=useState<Config>(defaults)
 const [video,select]=useState<Video>(),[result,record]=useState<Analysis>(),[bench,measurement]=useState<Benchmark>(),[tick,refresh]=useState(0)
 const [evaluation,setEvaluation]=useState<{id:string,completed:number,expected:number,auroc:number|null,seconds:number,device:string}>()
 const [task,setTask]=useState<{id:string,kind:string}|undefined>(()=>JSON.parse(sessionStorage.getItem('task')||'null')),[job,state]=useState<Job>(),[err,error]=useState(''),[busy,uploading]=useState(false),[notice,note]=useState('')
 const dialog=useRef<HTMLDialogElement>(null)
 const fail=(e:unknown)=>error(e instanceof Error?e.message:String(e))
 useEffect(()=>{api<Hardware>('status').then(hardware).catch(fail)},[tick])
 async function open(id:string,kind:string){
  if(kind==='evaluation'){setEvaluation({...await api<NonNullable<typeof evaluation>>('results/'+id),id});tab('Results')}
  else if(kind==='benchmark'){measurement({...await api<Benchmark>('results/'+id),id});tab('Benchmarks')}
  else{const r=await api<Analysis>('results/'+id);record({...r,id});select({id:r.video,name:r.name,duration:r.duration});tab('Analysis')}
 }
 useEffect(()=>{
  if(!task)return
  let stopped=false,timer:ReturnType<typeof setTimeout>
  async function poll(){try{
   const j=await api<Job>('jobs/status/'+task!.id);if(stopped)return;state(j)
   if(j.error||j.result!==undefined){
    sessionStorage.removeItem('task');setTask(undefined);state(undefined);refresh(n=>n+1)
    if(j.error)error(j.error)
    else if(Array.isArray(j.result)&&j.result[0])await open(j.result[0],task!.kind)
    else note(task!.kind==='validate'?j.result+' videos validated':j.result+' videos prepared')
   }else timer=setTimeout(poll,800)
  }catch(e){if(!stopped){fail(e);timer=setTimeout(poll,2500)}}}
  poll();return()=>{stopped=true;clearTimeout(timer)}
 },[task])
 async function start(kind:string,ids:string[]=[]){
  const {id}=await api<{id:string}>('jobs/'+kind,post({...cfg,videos:ids}))
  const t={id,kind};sessionStorage.setItem('task',JSON.stringify(t));setTask(t);error('');note('')
 }
 function modal(selected:File[]=[]){pick(selected);error('');dialog.current?.showModal()}
 async function submit(){
  uploading(true)
  try{
   const videos:Video[]=[]
   for(const f of files){const data=new FormData();data.append('file',f);videos.push(await api<Video>('videos',{method:'POST',body:data}))}
   await start('analysis',videos.map(v=>v.id));select(videos[0]);record(undefined);tab('Analysis');dialog.current?.close()
  }catch(e){fail(e)}finally{uploading(false)}
 }
 return <><header><div className="brand"><svg viewBox="0 0 32 32" width="33" height="33" aria-hidden="true"><path fill="#f4f8f5" d="M6 2h9c8 0 14 6 14 14s-6 14-14 14H2v-5l5-4h8a5 5 0 000-10H6z"/><path fill="#a1aba6" d="M6 2l6 3v16H6z"/></svg>DeepTrace</div><nav>{['Analysis','Benchmarks','Dataset','Results'].map(p=><button key={p} aria-current={page===p?'page':undefined} onClick={()=>tab(p)}>{p}</button>)}</nav><button className="primary new" disabled={!!task||busy} onClick={()=>modal()}><Plus/>New analysis</button></header>
 <main>{err&&!dialog.current?.open&&<div className="message" role="alert">{err}<button aria-label="Dismiss error" onClick={()=>error('')}><X size={17}/></button></div>}
 {notice&&<div className="message">{notice}<button aria-label="Dismiss" onClick={()=>note('')}><X size={17}/></button></div>}
 {task&&<div className="statusline" role="status"><strong>{job?.stage||'Starting'}</strong><progress value={job?.done||0} max={job?.total||1}/><span>{job?.done||0}/{job?.total||'—'} · {Math.floor(job?.elapsed||0)} s</span><button onClick={()=>api('jobs/'+task.id,{method:'DELETE'}).catch(fail)}>Cancel</button></div>}
 {page==='Analysis'&&<Workspace video={video} result={result} job={task?.kind==='analysis'?job:undefined} select={()=>modal()} drop={f=>modal(f)}/>}
 {page==='Dataset'&&<Dataset tick={tick} job={!!task} start={k=>start(k).catch(fail)} fail={fail}/>}
 {page==='Results'&&<History tick={tick} open={(id,k)=>open(id,k).catch(fail)} fail={fail} imported={()=>refresh(n=>n+1)}/>}
 {page==='Results'&&evaluation&&<section className="panel"><h2>DF26 evaluation</h2><p>{evaluation.device} · {evaluation.completed}/{evaluation.expected} videos · {evaluation.seconds.toFixed(2)} s</p><p>Video AUROC {evaluation.auroc?.toFixed(4)??'Unavailable'}</p><Exports id={evaluation.id}/></section>}
 {page==='Benchmarks'&&<><div className="pagetitle"><h1>Benchmarks</h1></div><section className="panel"><h2>Performance experiment</h2><div className="formgrid"><Configuration cfg={cfg} set={config} hw={hw}/><label>Balanced DF26 subset<select value={cfg.subset} onChange={e=>config({...cfg,subset:+e.target.value})}>{[2,10,20,50,200].map(n=><option value={n} key={n}>{n} videos</option>)}</select></label><label>Repetitions<input type="number" min="3" max="20" value={cfg.repeats} onChange={e=>config({...cfg,repeats:+e.target.value})}/></label></div><button className="primary" disabled={!!task||!hw?.dataset} onClick={()=>start('benchmark').catch(fail)}>Run benchmark</button>{!hw?.dataset&&<p>Prepare DF26 on the Dataset page to run a benchmark.</p>}</section>{bench&&<Measurements b={bench}/>}</>}
 </main><dialog ref={dialog} onClick={e=>{if(e.target===dialog.current&&!busy)dialog.current.close()}}><div className="toolbar"><h2>New analysis</h2><button aria-label="Close dialog" disabled={busy} onClick={()=>dialog.current?.close()}><X size={19}/></button></div>
 <label className="filepick"><Upload size={24}/>{files.length?files.length+' selected · '+files[0].name:'Choose video files'}<input type="file" multiple accept="video/*,.mkv,.avi" onChange={e=>pick(Array.from(e.target.files||[]))}/></label>
 <Configuration cfg={cfg} set={config} hw={hw}/>{err&&<p role="alert">{err}</p>}<button className="primary start" disabled={!files.length||busy||!!task} onClick={submit}><FileVideo size={17}/>{busy?'Uploading…':'Start analysis'}</button></dialog></>
}
createRoot(document.getElementById('root')!).render(<App/>)
