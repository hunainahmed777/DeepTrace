import {useEffect,useRef,useState} from 'react'
import {Upload,Film,Play,Pause,Volume2,VolumeX,Maximize,Download} from 'lucide-react'
import {Area,AreaChart,ReferenceLine,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts'
import {Analysis,Job,Video,stamp} from './types'

export function Workspace({video,result,job,select,drop}:{video?:Video,result?:Analysis,job?:Job,select:()=>void,drop:(files:File[])=>void}){
 const player=useRef<HTMLVideoElement>(null), screen=useRef<HTMLDivElement>(null)
 const [time,setTime]=useState(0),[playing,play]=useState(false),[volume,vol]=useState(1),[bad,setBad]=useState(false)
 const duration=video?.duration||0,scores=result?.scores||[]
 useEffect(()=>{setTime(0);play(false);setBad(false)},[video?.id])
 function seek(t:number){if(player.current){player.current.currentTime=Math.max(0,Math.min(duration,t));setTime(player.current.currentTime)}}
 function toggle(){if(player.current?.paused)player.current.play().catch(()=>setBad(true));else player.current?.pause()}
 const data=scores.map((s,i)=>({time:result!.timestamps[i],score:s}))
 return <><div className="fileline"><Film size={25}/><strong>{video?.name||'Video analysis'}</strong><span>{video?stamp(duration):'—'}</span></div>
 <section className="analysis-grid"><div className="left">
 <div className={'screen '+(!video?'empty':'')} ref={screen} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();drop(Array.from(e.dataTransfer.files))}} tabIndex={video?0:-1} onKeyDown={e=>{if(e.target!==screen.current)return;if(e.key===' '){e.preventDefault();toggle()}if(e.key==='ArrowRight')seek(time+5);if(e.key==='ArrowLeft')seek(time-5)}}>
 {video?<><video ref={player} src={'/api/videos/'+video.id} onError={()=>setBad(true)} onClick={toggle} onPlay={()=>play(true)} onPause={()=>play(false)} onVolumeChange={()=>vol(player.current?.volume??1)} onTimeUpdate={e=>setTime(e.currentTarget.currentTime)}/>
 {bad&&<div className="play-error">This browser cannot play this video codec.</div>}
 <div className="controls"><button aria-label={playing?'Pause':'Play'} onClick={toggle}>{playing?<Pause/>:<Play fill="currentColor"/>}</button><span>{stamp(time)} / {stamp(duration)}</span><input aria-label="Playback position" type="range" min={0} max={duration} step=".01" value={time} onChange={e=>seek(+e.target.value)}/><button aria-label="Mute or restore volume" onClick={()=>{if(player.current)player.current.volume=volume?0:1}}>{volume?<Volume2/>:<VolumeX/>}</button><input className="volume" aria-label="Volume" type="range" min={0} max={1} step=".05" value={volume} onChange={e=>{if(player.current)player.current.volume=+e.target.value}}/><button aria-label="Fullscreen" onClick={()=>document.fullscreenElement?document.exitFullscreen():screen.current?.requestFullscreen()}><Maximize/></button></div></>:
 <div className="dropzone"><div className="upload-icon"><Upload size={31} strokeWidth={1.4}/></div><h2>Drop a video here</h2><p>MP4, MOV, WebM, MKV or AVI</p><button className="primary" onClick={select}>Select video</button></div>}</div>
 <div className="chart-title"><h2>Frame scores</h2><span>{scores.length} samples</span></div>
 <div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={data} margin={{left:0,top:8,bottom:2,right:10}} onClick={e=>{if(e?.activeLabel!=null)seek(Number(e.activeLabel))}}>
 <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#9af5d0" stopOpacity={.27}/><stop offset="100%" stopColor="#9af5d0" stopOpacity={0}/></linearGradient></defs>
 <XAxis dataKey="time" type="number" domain={[0,duration||1]} ticks={duration?undefined:[0]} tickFormatter={stamp} tickLine={false}/>
 <YAxis width={45} domain={[0,1]} ticks={[0,.25,.5,.75,1]} tickFormatter={v=>v.toFixed(2)} axisLine={false} tickLine={false}/>
 <Tooltip labelFormatter={t=>stamp(+t)} formatter={s=>[Number(s).toFixed(4),'GenD score']} contentStyle={{background:'#17231f',border:'1px solid #40514a',borderRadius:8}}/>
 <Area dataKey="score" type="linear" stroke="#9af5d0" strokeWidth={2} fill="url(#fill)" dot={{r:3,fill:'#9af5d0'}} isAnimationActive={false}/>{video&&<ReferenceLine x={time} stroke="#edf3ef"/>}</AreaChart></ResponsiveContainer>{!scores.length&&<div className="chart-placeholder">Frame scores appear after analysis</div>}</div></div>
 <aside><div className="aside-top"><h1>Analysis</h1><span>{job?'Processing':result?.error?'Failed':scores.length?'Complete':'Ready'}</span></div>
 <div className="score-label">Video score</div><div className="score" title="Mean GenD fake-class score across 16 samples">{result?.score?.toFixed(2)??'—'}</div><div className="meter"><i style={{width:((result?.score??0)*100)+'%'}}/></div>
 <dl>{Object.entries({Detector:'GenD',Mode:result?.mode??'—',Frames:scores.length||'—',Runtime:result?.runtime==null?'—':result.runtime.toFixed(2)+' s'}).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
 {result?.error&&<p role="alert">{result.error}</p>}
 <a className={'button export '+(!scores.length?'disabled':'')} aria-disabled={!scores.length} href={scores.length?'/api/results/'+result?.id+'/export/json':undefined}><Download size={20}/>Export results</a></aside></section></>
}
