import {useEffect,useState} from 'react'
import {Play,Rule,Symbols,Observation} from '../components/Play'
import type {Props} from '../types'
import {clock} from '../lib/time'
export function Room({s,send}:Props){
const host=s.host===s.me,me=s.players.find(p=>p.id===s.me)!,url=location.origin+'/join/'+s.code
const [seconds,time]=useState(0),[copied,copy]=useState(false)
useEffect(()=>{const end=performance.now()+(s.ends_at-s.server_now)*1000;function update(){time(Math.max(0,Math.ceil((end-performance.now())/1000)))}update();const i=setInterval(update,100);return()=>clearInterval(i)},[s])
if(s.status==='LOBBY')return <div className="sheet"><small>Room code</small><h1>{s.code}</h1><div className="row"><button onClick={async()=>{try{await navigator.clipboard.writeText(url);copy(true)}catch{prompt('Invite link',url)}}}>{copied?'Copied':'Copy link'}</button>{!!navigator.share&&<button onClick={()=>navigator.share({url}).catch(()=>{})}>Share</button>}</div>
<h2>Players · {s.players.length}</h2>{s.players.map(p=><article key={p.id}> {p.connected?'●':'○'} {p.name} {p.id===s.host?'· Host':''} {p.ready?'· Ready':''}</article>)}<button onClick={()=>send('PLAYER_READY')}>{me.ready?'Unready':'Ready'}</button>
{host&&<><button className="main" disabled={s.players.length<2} onClick={()=>{if(s.players.every(p=>p.ready)||confirm('Some players are not ready. Start anyway?'))send('START_GAME',{confirm:true})}}>Start game</button>{s.players.length<2&&<p>Invite at least one more player.</p>}</>}</div>
if(s.status==='COUNTDOWN')return <div className="sheet"><h2>Round {s.number} · {s.difficulty}</h2><h1>{seconds}</h1></div>
if(s.status==='ACTIVE')return <><div className="row bar justify-between"><strong>Round {s.number}/{s.rounds}</strong><strong>{clock(seconds)}</strong><span>{s.credits} credits</span></div><Play key={s.round_id} s={s} send={send}/></>
if(s.status==='ROUND_RESULTS')return <div className="sheet"><h2>{s.choice==='timeout'?"Time's up. No answer was locked.":s.points?'Correct!':'Incorrect'}</h2><h1>+{s.points}</h1><p>{s.log.length} experiments · {s.taken}s</p><article><Rule card={s.cards.find(c=>c.id===s.answer)!}/></article>{s.clues.map(c=><article key={c.id}><Observation row={c}/>{c.math}</article>)}<div className="row">Best test <Symbols items={s.best}/></div>{host&&<button className="main" onClick={()=>send('NEXT_ROUND')}>Next</button>}<p>Continuing in {seconds}s</p></div>
return <div className="sheet"><h2>Final score</h2><h1>{s.ranking[0].score}</h1>{s.ranking.map(t=><article key={t.name}>{t.name} · {t.correct}/{s.rounds} correct · {t.used} experiments</article>)}{host&&<button className="main" onClick={()=>send('PLAY_AGAIN')}>Play again</button>}</div>}
