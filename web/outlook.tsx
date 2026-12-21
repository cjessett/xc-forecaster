import {useEffect,useState} from 'react'

type Match={day:string,km:number,distance:number}
type Model='HRRR'|'GFS'
type Card={source:Model,day:string,offset:number}&({status:'unavailable'}|{
 status:'experimental',issue:string,valid:string,available:string,rank:number,below:number,
 triangle?:{km:number[],days:number},launch?:{minutes:number[],days:number},
 days:number,wind:number,temperature:number,closest:Match[],exceptional:Match[]
})
type Signal={day:string,watch:boolean|null,agreement:number|null,votes:Record<string,boolean|null>}
type Feed={signals?:Signal[],as_of:string,generated:string,cards:Card[]}
const zone='America/Los_Angeles'
const dayName=(day:string)=>new Date(day+'T12:00:00Z').toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric',weekday:'short'})
const clock=(iso:string)=>new Date(iso).toLocaleTimeString('en-US',{timeZone:zone,hour:'numeric',minute:'2-digit'})
const localDay=()=>new Date().toLocaleDateString('sv-SE',{timeZone:zone})

function Matches({items}:{items:Match[]}){
 return <>{items.map(m=><a className="match" key={m.day} href={'#'+m.day}>
 <span>{dayName(m.day)}, {m.day.slice(0,4)}</span><b>△ {m.km.toFixed(1)} km　↗</b></a>)}</>
}

const localTime=(m:number)=>((Math.floor(m/60)+11)%12+1)+':'+String(m%60).padStart(2,'0')+(m<720?' AM':' PM')

function Signals({item}:{item?:Signal}){
 if(!item)return null
 const votes=Object.entries(item.votes)
 const count=item.agreement
 const state=item.watch===true?'Active':item.watch===false?'No signal':votes.length===1&&votes[0][1]===false?'Awaiting day 2':'Incomplete'
 return <section className="signal" aria-label="Forecast agreement">
 <div className="signalrow">
 <div><span>XC Watch · over 100 km</span><b className={item.watch?'active':''}>{state}</b></div>
 <div><span>XC Confidence · agreement</span><b>{count!==null?count+' of 3 favorable':votes.length<3?'Awaiting HRRR':'Incomplete'}</b></div>
 </div>
 <div className="votes">{votes.map(([key,val])=><span key={key} className={val?'yes':''}>
 {key.startsWith('GFS')?'GFS · '+key.slice(-1)+' days out':key==='HRRR1'?'HRRR · 1 day out':'HRRR · morning'} {val===null?'unavailable':val?'✓ favorable':'· no signal'}</span>)}</div>
 <small>Either early GFS run can trigger a watch. Two favorable runs out of three indicate agreement. These runs share weather information.</small>
 </section>
}

function Estimates({card}:{card:Extract<Card,{status:'experimental'}>}){
 const km=card.triangle?.km, times=card.launch?.minutes
 return <div className="estimates">
 {km&&<div><span>Triangle · top-decile pilot</span><b>{km[1]} km</b>
 <small>Median estimate · modeled range {km[0]}–{km[2]} km</small>
 <small>Typical error about 30 km. The range missed roughly one in three test flights.</small></div>}
 {times&&<div><span>First recorded 20+ km launch</span><b>{localTime(times[1])} PT</b>
 <small>Middle half · {localTime(times[0])}–{localTime(times[2])}</small>
 <small>Typical error about 40 min. Lift may start earlier.</small></div>}
 </div>
}

function Panel({card}:{card:Card}){
 const morning=card.source==='HRRR'
 return <article className="panel">
 <div className="horizon"><b>{card.offset===0?'Today':card.offset===1?'Tomorrow':card.offset+' days ahead'}</b><small>{card.source}</small></div>
 <h2>{dayName(card.day)}</h2>
 {card.status==='unavailable'?<p role="status">No verified forecast for this issue. Check the archive for past dates.</p>:<>
 {card.offset!==(morning?0:3)&&<p className="transfer">Uses the {morning?'same-day':'three-day'} model at a different lead. Skill varies by lead.</p>}
 <div className="rank"><span>Relative XC potential</span><strong>{card.rank}<small> / 100</small></strong></div>
 <div className="meter" aria-hidden="true"><div style={{width:card.rank+'%'}}/></div>
 <p>Ranks above {card.below} of {card.days} past triangle days.</p>
 <Estimates card={card}/>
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

function Timeline({cards,signals}:{cards:Card[],signals?:Signal[]}){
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
  const watch=signals?.find(s=>s.day===day)?.watch
  const stamp=new Date(day+'T12:00Z').toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric'})
  return <button key={day} type="button" aria-pressed={active===day} onClick={()=>{
    choose(day)
    if(window.matchMedia('(max-width: 780px)').matches)
     requestAnimationFrame(()=>document.getElementById('daily-detail')?.scrollIntoView({block:'start'}))
   }}>
   <span>{weekday}</span><b>{stamp}</b>{watch&&<small className="badge">Watch</small>}
   {items.map(c=><span className="value" key={c.source}><small>{c.source}</small><b>{c.status==='experimental'?c.rank:'—'}</b></span>)}
  </button>
 })}</div>
 <p>The watch opens three days out. Treat longer leads as tentative.</p>
 </section>
 <div id="daily-detail" aria-live="polite"><Signals item={signals?.find(s=>s.day===active)}/><div className="grid forecasts">{cards.filter(c=>c.day===active).map(c=><Panel key={c.source+c.day} card={c}/>)}</div></div>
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
 <Timeline key={data.as_of} cards={data.cards} signals={data.signals}/>
 <a className="backdays" href="#daily-list" onClick={e=>{e.preventDefault();document.querySelector<HTMLButtonElement>('.dates [aria-pressed=true]')?.focus();document.getElementById('daily-list')?.scrollIntoView()}}>↑ All forecast dates</a>
 <section className="guide"><h2>Reading the outlook</h2>
 <p>Each model compares its forecast with earlier seasons from the same model. Higher scores indicate a stronger signal for recorded triangles over 100 km. HRRR uses ridge conditions. GFS also considers cooling at 500 mb.</p>
 <p>XC Watch uses the smaller GFS model from three and two days before the flight. Each run votes when it reaches the top quarter of its own training scores. HRRR joins the day before and again on the morning. XC Confidence counts the two GFS votes and the latest HRRR vote. Agreement is experimental. Event probabilities are withheld.</p>
 <p>Distance estimates assume a pilot at the 90th percentile of prior recorded triangle performance. The range spans model quantiles 10–90. Only 24 held-out dates had a top-decile pilot. A longer flight is possible.</p>
 <p>Timing estimates use the first local launch that led to a recorded flight of at least 20 km, across routes on days with a recorded triangle. They reflect pilot arrival and reporting. Weather added little to typical seasonal timing. No estimate establishes when lift starts or ends.</p>
 <p>Matches show the best triangle recorded in Ridgecast for each similar forecast. The over-100 km list deliberately selects exceptional outcomes. The nearest days may still differ substantially. Open a date to see the historical weather analysis.</p>
 <a href="https://github.com/cjessett/xc-forecaster/blob/main/docs/results/guidance.md">Review the backtest ↗</a></section>
 </>}
 <footer>Experimental · NOAA forecasts and Ridgecast flight records. This screen cannot establish launch safety.</footer></>
}
