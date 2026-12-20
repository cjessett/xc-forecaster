import {useEffect,useState} from 'react'

type Match={day:string,km:number,distance:number}
type Model='HRRR'|'GFS'
type Card={source:Model,day:string,offset:number}&({status:'unavailable'}|{
 status:'experimental',issue:string,valid:string,available:string,rank:number,below:number,
 days:number,wind:number,temperature:number,closest:Match[],exceptional:Match[]
})
type Feed={as_of:string,generated:string,cards:Card[]}
const zone='America/Los_Angeles'
const dayName=(day:string)=>new Date(day+'T12:00:00Z').toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric',weekday:'short'})
const clock=(iso:string)=>new Date(iso).toLocaleTimeString('en-US',{timeZone:zone,hour:'numeric',minute:'2-digit'})
const localDay=()=>new Date().toLocaleDateString('sv-SE',{timeZone:zone})

function Matches({items}:{items:Match[]}){
 return <>{items.map(m=><a className="match" key={m.day} href={'#'+m.day}>
 <span>{dayName(m.day)}, {m.day.slice(0,4)}</span><b>△ {m.km.toFixed(1)} km　↗</b></a>)}</>
}

function Panel({card}:{card:Card}){
 const morning=card.source==='HRRR'
 return <article className="panel">
 <div className="horizon"><b>{card.offset===0?'Today':card.offset===1?'Tomorrow':card.offset+' days ahead'}</b><small>{card.source}</small></div>
 <h2>{dayName(card.day)}</h2>
 {card.status==='unavailable'?<p role="status">No verified forecast for this issue. Check the archive for past dates.</p>:<>
 {card.offset!==(morning?0:3)&&<p className="transfer">Uses the {morning?'same-day':'three-day'} model outside its tested forecast range.</p>}
 <div className="rank"><span>Relative XC potential</span><strong>{card.rank}<small> / 100</small></strong></div>
 <div className="meter" aria-hidden="true"><div style={{width:card.rank+'%'}}/></div>
 <p>Ranks above {card.below} of {card.days} past triangle days.</p>
 <div className="reading"><span>{morning?'5,000 ft wind':'850 mb wind'}</span><b>{card.wind.toFixed(1)} mph</b></div>
 <div className="reading"><span>{morning?'4,000–5,000 ft lapse rate':card.temperature<0?'500 mb warming · 3 h':'500 mb cooling · 3 h'}</span>
 <b>{(morning?card.temperature:Math.abs(card.temperature)).toFixed(1)} {morning?'°C/km':'°C'}</b></div>
 <p className="cycle">{card.source} · {card.issue.slice(11,13)}Z run on {card.issue.slice(5,10)} UTC · Valid {clock(card.valid)} PT</p>
 <h3>Closest forecast matches</h3>
 {card.closest[0]?.distance>1&&<p>Weak match. Even the nearest day differs by more than one standard deviation on average (RMS).</p>}
 <Matches items={card.closest}/>
 <details><summary>Closest days over 100 km</summary><Matches items={card.exceptional}/></details>
 </>}
 </article>
}

function Timeline({cards}:{cards:Card[]}){
 const days=[...new Set(cards.map(c=>c.day))]
 const [selected,choose]=useState(days[0])
 const active=days.includes(selected)?selected:days[0]
 return <>
 <section className="timeline" id="daily-list" aria-label="Daily XC potential">
 <h2>Daily XC potential <small>out of 100</small></h2>
 <p>Choose a date for details. Today and tomorrow show both models.</p>
 <div className="dates">{days.map(day=>{
  const items=cards.filter(c=>c.day===day)
  const weekday=dayName(day).split(',')[0]
  const stamp=new Date(day+'T12:00Z').toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric'})
  return <button key={day} type="button" aria-pressed={active===day} onClick={()=>{
    choose(day)
    if(window.matchMedia('(max-width: 780px)').matches)
     requestAnimationFrame(()=>document.getElementById('daily-detail')?.scrollIntoView({block:'start'}))
   }}>
   <span>{weekday}</span><b>{stamp}</b>
   {items.map(c=><span className="value" key={c.source}><small>{c.source}</small><b>{c.status==='experimental'?c.rank:'—'}</b></span>)}
  </button>
 })}</div>
 <p>Only today’s HRRR and day 3 GFS have been backtested at these lead times. Treat longer leads as tentative.</p>
 </section>
 <div id="daily-detail" className="grid forecasts" aria-live="polite">{cards.filter(c=>c.day===active).map(c=><Panel key={c.source+c.day} card={c}/>)}</div>
 </>
}

export function Outlook(){
 const [data,set]=useState<Feed|null>(),[today,update]=useState(localDay)
 useEffect(()=>{
  const load=()=>fetch('outlook.json',{cache:'no-store'}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then((v:Feed)=>{
   if(!Array.isArray(v.cards)||!v.cards.length||v.cards.some(c=>c.status==='experimental'&&
    (!Number.isFinite(c.rank)||c.rank<0||c.rank>100||!Array.isArray(c.closest)||!Array.isArray(c.exceptional))))throw Error()
   set(v)
  }).catch(()=>set(null))
  load()
  const refresh=window.setInterval(load,900000)
  const tick=window.setInterval(()=>update(localDay()),30000)
  return ()=>{clearInterval(refresh);clearInterval(tick)}
 },[])
 return <>
 <section className="hero outlook"><small>SANTA YNEZ MOUNTAINS　 /　 EXPERIMENTAL</small>
 <h1>Triangle outlook</h1>
 <div>Santa Barbara · Pacific time</div></section>
 {data===undefined?<p role="status">Checking forecast issues…</p>:!data?<p role="alert">Forecast unavailable. <a href="#archive">Browse the archive</a></p>:
 data.as_of!==today?<section role="alert">Forecast out of date. Last update {data.as_of} Pacific. <a href="#archive">Browse the archive</a></section>:<>
 <p className="intro">Updated {clock(data.generated)} PT · The score ranks forecast conditions against recorded triangle days. It isn’t a probability or a distance estimate.</p>
 <Timeline key={data.as_of} cards={data.cards}/>
 <a className="backdays" href="#daily-list" onClick={e=>{e.preventDefault();document.querySelector<HTMLButtonElement>('.dates [aria-pressed=true]')?.focus();document.getElementById('daily-list')?.scrollIntoView()}}>↑ All forecast dates</a>
 <section className="guide"><h2>Reading the outlook</h2>
 <p>Each model compares its forecast with earlier seasons from the same model. Higher scores indicate a stronger signal for recorded triangles over 100 km. HRRR uses ridge conditions. GFS also considers cooling at 500 mb.</p>
 <p>Matches show the best triangle recorded in Ridgecast for each similar forecast. The over-100 km list deliberately selects exceptional outcomes. The nearest days may still differ substantially. Open a date to see the historical weather analysis.</p>
 <a href="https://github.com/cjessett/xc-forecaster/blob/main/docs/results/cooling.md">Review the backtest ↗</a></section>
 </>}
 <footer>Experimental · NOAA forecasts and Ridgecast flight records. This screen cannot establish launch safety.</footer></>
}
