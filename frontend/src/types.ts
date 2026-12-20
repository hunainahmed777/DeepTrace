export const modes=['Sequential','Multiprocessing','MPI Static','MPI Dynamic','CUDA GPU']
export type Video={id:string,name:string,duration:number}
export type Analysis={id:string,name:string,video:string,duration:number,mode:string,scores:number[],timestamps:number[],score?:number,runtime?:number,error?:string}
export type Hardware={cuda:boolean,mpi:boolean,model:boolean,dataset:number}
export type Config={mode:string,workers:number,batch:number,repeats:number,subset:number}
export type Job={stage:string,done:number,total:number,elapsed:number,result?:string[]|number,error?:string}
export type Run={mode:string,workers:number,batch:number,seconds:number,sd:number,throughput:number,speedup:number,efficiency:number|null,amdahl:number|null,auroc:number,roc:number[][],trials:{activity:{worker:number,busy:number}[]}[]}
export type Benchmark={id:string,runs:Run[],selection:string[],parallel_fraction:number}
export const defaults:Config={mode:'Sequential',workers:2,batch:8,repeats:3,subset:200}
export async function api<T>(path:string,options?:RequestInit):Promise<T>{
 const r=await fetch('/api/'+path,options)
 if(!r.ok){const data=await r.json().catch(()=>({}));throw new Error(typeof data.detail==='string'?data.detail:'Request failed ('+r.status+')')}
 return r.json()
}
export const stamp=(t:number)=>[Math.floor(t/60),Math.floor(t%60)].map(x=>String(x).padStart(2,'0')).join(':')
export const post=(value:unknown)=>({method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)})
