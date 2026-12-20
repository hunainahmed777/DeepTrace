import {useEffect,useState} from 'react'
import {Area,AreaChart,Bar,BarChart,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts'
import {Database,Search,Download} from 'lucide-react'
import {api,Config,Hardware,modes,Benchmark} from './types'

export function Configuration({cfg,set,hw}:{cfg:Config,set:(v:Config)=>void,hw?:Hardware}){
 const mpi=cfg.mode.startsWith('MPI')
 return <><label>Execution mode<select value={cfg.mode} onChange={e=>set({...cfg,mode:e.target.value})}>{modes.map(m=><option key={m} disabled={m==='CUDA GPU'&&!hw?.cuda||m.startsWith('MPI')&&!hw?.mpi}>{m}</option>)}</select></label>
 {(mpi||cfg.mode==='Multiprocessing')&&<label>{mpi?'Worker ranks (plus one coordinator)':'CPU processes'}<select value={cfg.workers} onChange={e=>set({...cfg,workers:+e.target.value})}>{[1,2,4,6,12].map(n=><option key={n}>{n}</option>)}</select></label>}
 {cfg.mode==='CUDA GPU'&&<label>Frames per batch<select value={cfg.batch} onChange={e=>set({...cfg,batch:+e.target.value})}>{[1,8,16,32].map(n=><option key={n}>{n}</option>)}</select></label>}
 {!hw?.cuda&&<small>CUDA requires an available NVIDIA GPU.</small>}</>
}
export function Exports({id}:{id:string}){
 return <div className="actions">{['csv','json','docx'].map(x=><a className="button" key={x} href={'/api/results/'+id+'/export/'+x}><Download size={15}/>{x==='docx'?'Word report':x.toUpperCase()}</a>)}</div>
}
export function Measurements({b}:{b:Benchmark}){
 const [metric,setMetric]=useState('seconds')
 const data=b.runs.map(r=>({...r,label:r.mode+(r.mode==='CUDA GPU'?' B'+r.batch:r.workers>1?' ×'+r.workers:'')}))
 return <section className="panel"><h2>Benchmark results</h2><div className="toolbar"><span>{b.selection.length} videos</span><Exports id={b.id}/></div><label>Comparison<select value={metric} onChange={e=>setMetric(e.target.value)}>{Object.entries({seconds:'Mean runtime (s)',sd:'Runtime standard deviation (s)',throughput:'Throughput (videos/s)',speedup:'Speedup',efficiency:'Parallel efficiency',amdahl:'Amdahl estimate',auroc:'Video AUROC'}).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 <div className="plot"><ResponsiveContainer><BarChart data={data}><XAxis dataKey="label"/><YAxis/><Tooltip cursor={false}/><Bar dataKey={metric} fill="#9af5d0" maxBarSize={64}/></BarChart></ResponsiveContainer></div>
 <details><summary>ROC curve and worker activity</summary><div className="plot"><ResponsiveContainer><AreaChart data={b.runs[0].roc.map(([fpr,tpr])=>({fpr,tpr}))}><XAxis dataKey="fpr" type="number" domain={[0,1]}/><YAxis domain={[0,1]}/><Tooltip/><Area type="stepAfter" dataKey="tpr" stroke="#9af5d0" fill="#24473a"/></AreaChart></ResponsiveContainer></div><p>Estimated parallel fraction {b.parallel_fraction.toFixed(3)}</p>
 {b.runs.flatMap((r,i)=>r.trials[0].activity.length?[<div key={i}><h3>{r.mode} · first repetition</h3>{Object.entries(r.trials[0].activity.reduce<Record<string,number>>((a,x)=>{a[x.worker]=(a[x.worker]||0)+x.busy;return a},{})).map(([w,s])=><p key={w}>Rank {w} · {s.toFixed(2)} s active</p>)}</div>]:[])}</details></section>
}
type Row={index:number,name:string,label:string,source:string,path:string}
export function Dataset({tick,job,start,fail}:{tick:number,job:boolean,start:(s:string)=>void,fail:(e:unknown)=>void}){
 const [rows,rowsSet]=useState<Row[]>([]),[q,query]=useState(''),[label,filter]=useState('all'),[selected,preview]=useState<Row>()
 useEffect(()=>{api<Row[]>('dataset').then(rowsSet).catch(fail)},[tick])
 return <><div className="pagetitle"><Database/><h1>Dataset</h1></div><section className="panel"><div className="toolbar"><div><h2>DF26 evaluation subset</h2><p>{rows.length?rows.filter(r=>r.label==='real').length+' real · '+rows.filter(r=>r.label==='fake').length+' open-weight generated':'Dataset awaiting preparation'}</p></div><div className="actions"><button disabled={job} onClick={()=>start('prepare')}>{rows.length?'Resume download':'Prepare dataset'}</button><button disabled={!rows.length||job} onClick={()=>start('validate')}>Validate files</button></div></div>
 <div className="filters"><label className="search"><Search size={17}/><input aria-label="Search dataset" placeholder="Search videos or source" value={q} onChange={e=>query(e.target.value)}/></label><select aria-label="Ground truth" value={label} onChange={e=>filter(e.target.value)}><option value="all">All labels</option><option value="real">Real</option><option value="fake">AI-generated</option></select></div>
 {selected&&<div className="preview"><video src={'/api/dataset/'+selected.index+'/video'} controls/><button onClick={()=>preview(undefined)}>Close preview</button></div>}
 <div className="scroll"><table><thead><tr><th>Video</th><th>Ground truth</th><th>Source</th></tr></thead><tbody>{rows.filter(r=>(label==='all'||r.label===label)&&(r.path+' '+r.source).toLowerCase().includes(q.toLowerCase())).map(r=><tr key={r.index}><td><button className="link" onClick={()=>preview(r)}>{r.name}</button></td><td>{r.label==='real'?'Real':'AI-generated'}</td><td>{r.source}</td></tr>)}</tbody></table></div></section></>
}
type Entry={id:string,kind:string,name:string,mode:string,score:number|null,runtime:number|null,created:number}
export function History({tick,open,fail,imported}:{tick:number,open:(key:string,kind:string)=>void,fail:(e:unknown)=>void,imported:()=>void}){
 const [rows,set]=useState<Entry[]>([])
 useEffect(()=>{api<Entry[]>('results').then(set).catch(fail)},[tick])
 return <><div className="pagetitle"><h1>Results</h1></div><section className="panel"><div className="toolbar"><h2>Saved runs</h2><label className="button">Import benchmark<input className="visually-hidden" type="file" accept=".json" onChange={async e=>{const f=e.target.files?.[0];if(!f)return;const data=new FormData();data.append('file',f);try{await api('import',{method:'POST',body:data});imported()}catch(e){fail(e)}}}/></label></div>
 {rows.length?<div className="scroll"><table><thead><tr>{['Video or benchmark','Mode','Score','Runtime','Saved','Export'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{rows.map(r=><tr key={r.id}><td><button className="link" onClick={()=>open(r.id,r.kind)}>{r.name}</button></td><td>{r.mode}</td><td>{r.score?.toFixed(3)??'—'}</td><td>{r.runtime?.toFixed(2)??'—'}</td><td>{new Date(r.created*1000).toLocaleString()}</td><td><Exports id={r.id}/></td></tr>)}</tbody></table></div>:<p>No saved runs yet.</p>}</section></>
}
