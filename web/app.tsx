import {Outlook} from './outlook'
import {useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'

type Metric={value:number|string|null,status:string,sample_days:number,reason?:string}
type Group=Record<string,Metric>
type Match={day:string,distance_score:number,main_differences:string[],n_pilots:number|null,best_triangle_km:number|null,best_free_km:number|null,first_20km_utc:string|null}
type Report={day:string,site:string,source:string,issue_utc:string,warnings:string[],xc_percentile:Metric,preferred_route:Metric,routes:Record<string,Group>,analogs:Record<string,Match[]>,launch_bins:{time_utc:string,p_success:Metric,p_onset_by:Metric,n_days:number,n_launches:number,extrapolated:boolean}[],window:Group}
const clock=(t:string|null)=>t?new Date(t).toLocaleTimeString('en-US',{timeZone:'America/Los_Angeles',hour:'numeric',minute:'2-digit'}):'—'
const date=(d:string)=>new Date(d+'T12:00:00Z').toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric',year:'numeric'})
const km=(n:number|null)=>n==null?'—':n.toFixed(1)+' km'
function show(m:Metric,unit=''){
 if(m.value==null)return '—'
 if(typeof m.value==='string')return unit==='clock'?clock(m.value):m.value
 return unit==='%'?(100*m.value).toFixed(1)+'%':m.value.toFixed(1)+unit
}
function Archive({initial}:{initial:string}){
 const [days,setDays]=useState<string[]>([]),[day,select]=useState(''),[report,set]=useState<Report>(),[error,fail]=useState(false)
 useEffect(()=>{fetch('dates.json').then(r=>r.json()).then((dates:string[])=>{
 if(!dates.length)throw Error()
 const hash=initial
 setDays(dates);select(dates.includes(hash)?hash:dates[0])
 }).catch(()=>fail(true))},[])
 useEffect(()=>{if(!day)return
 const controller=new AbortController()
 set(undefined);fail(false)
 if(location.hash!=='#'+day)history.replaceState(null,'','#'+day)
 fetch(day+'.json',{signal:controller.signal}).then(r=>r.json()).then(r=>{
 if(r.day!==day)throw Error()
 if(!controller.signal.aborted)set(r)
 }).catch(()=>{if(!controller.signal.aborted)fail(true)})
 return ()=>controller.abort()
 },[day])
 return <>
 <section className="hero"><small>SANTA YNEZ MOUNTAINS　 /　 PACIFIC TIME</small>
 <h1>Flight archive</h1><label>Compare a historical day<br/><select value={day} onChange={e=>select(e.target.value)}>{days.map(d=><option key={d} value={d}>{date(d)}</option>)}</select></label></section>
 {error?<p role="alert">Archive unavailable. Try another date or reload.</p>:report?.day===day?<View r={report}/>:<p role="status">Loading day…</p>}
 </>
}
function App(){
 const [hash,change]=useState(()=>location.hash.slice(1))
 useEffect(()=>{
  function navigate(){change(location.hash.slice(1));window.scrollTo(0,0)}
  window.addEventListener('hashchange',navigate)
  return ()=>window.removeEventListener('hashchange',navigate)
 },[])
 const archive=!!hash&&hash!=='forecast'
 return <><header><div><b>◢　XC Forecaster</b><nav>
 <a aria-current={!archive?'page':undefined} href="#forecast">Forecast</a>
 <a aria-current={archive?'page':undefined} href="#archive">Archive</a>
 </nav></div></header><main>{archive?<Archive key={hash} initial={hash}/>:<Outlook/>}</main></>
}
function View({r}:{r:Report}){
 const w=r.window
 return <>
 <p>{r.source} · {date(r.issue_utc.slice(0,10))} UTC · {r.source==='mock'?'Synthetic example':r.source.includes('HRRR')?'Historical analysis':Date.now()-Date.parse(r.issue_utc)>86400000?'Stale forecast':'Forecast'}</p>
 {r.warnings.map(x=><p key={x}>{x}</p>)}
 <div className="grid">{[['XC potential',r.xc_percentile],['Preferred route',r.preferred_route]].map(([k,m])=>{
 const metric=m as Metric
 return <article key={String(k)}>{String(k)}<strong>{show(metric)}</strong>
 {k==='XC potential'&&<div>Percentile for predicted triangle distance</div>}<small>{metric.reason||metric.status} · {metric.sample_days} days</small></article>})}</div>
 {['all','exceptional'].map(key=><section key={key}><h2>{key==='all'?'Closest weather matches':'Similar days with 100+ km triangles'}</h2>
 <p>Lower scores mean closer weather. Missing distances appear as —.</p>
 {!r.analogs[key].length&&<p>No matching days available.</p>}
 {r.analogs[key].map(a=><details key={a.day}><summary>{date(a.day)} · {a.distance_score.toFixed(2)} <b>△ {km(a.best_triangle_km)}</b></summary>
 <p>{a.n_pilots??'Unknown'} pilots · Free {km(a.best_free_km)} · First 20+ km launch {clock(a.first_20km_utc)}</p>
 <p>{a.main_differences.join(' · ')}</p></details>)}</section>)}
 <h2>Exceptional pilot potential</h2><div className="grid">{Object.entries(r.routes).map(([route,v])=><article key={route}><b>{route==='free'?'Free distance':'Triangle'}</b><strong>{show(v.median_km,' km')}</strong>
 <p>80% interval {show(v.p10_km)} – {show(v.p90_km,' km')}</p>
 <p>Above 100 km {show(v.p_gt100,'%')} · Above 130 km {show(v.p_gt130,'%')}</p>
 <p>Percentile {show(v.route_percentile)}</p><small>{v.median_km.reason||v.median_km.status}</small></article>)}</div>
 <h2>Launch timing</h2><article>Atmospheric window {show(w.start_utc,'clock')} – {show(w.end_utc,'clock')} · {show(w.duration_min,' min')}
 <p>{w.end_utc.reason}</p>{!r.launch_bins.length&&<p>No supported launch bins.</p>}
 {r.launch_bins.map(b=><p key={b.time_utc}>{clock(b.time_utc)} · 20+ km {show(b.p_success,'%')} · Onset {show(b.p_onset_by,'%')} · {b.n_launches} launches on {b.n_days} days {b.extrapolated?'(extrapolated)':''}</p>)}</article>
 <footer>Recorded flights only. These estimates cannot establish launch safety.</footer></>
}
createRoot(document.getElementById('root')!).render(<App/>)
