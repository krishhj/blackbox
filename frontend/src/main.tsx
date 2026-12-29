import {useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {BrowserRouter,Link,useLocation,useNavigate} from 'react-router-dom'
import {Machine} from './components/Play'
import {Room} from './pages/Room'
import type {State} from './types'
import './style.css'
const how=['Gather your team. Share the room code. Everyone joins on their own phone.','Compare clues. Each of you has different evidence about the same machine.','Experiment carefully. Your team shares a few credits. Test what you don\'t know yet.','Decide together. Vote for the rule that explains everything. A majority locks it in.']
function App(){
const [,page,code]=useLocation().pathname.split('/'),go=useNavigate()
const [s,state]=useState<State>(),[err,error]=useState(''),[busy,pending]=useState(false),socket=useRef<WebSocket|null>(null)
function send(type:string,payload={}){if(socket.current?.readyState!==1)return;socket.current.send(JSON.stringify({type,payload,request_id:crypto.randomUUID(),round_id:s?.round_id??null}));pending(true)}
function connect(room:string,nickname?:string){
pending(true);const ws=new WebSocket((location.protocol==='https:'?'wss':'ws')+'://'+location.host+'/ws/'+room);socket.current=ws
ws.onopen=()=>send(nickname?'JOIN_ROOM':'RECONNECT',nickname?{nickname}:{token:sessionStorage[room]})
ws.onmessage=e=>{const m=JSON.parse(e.data);pending(false)
if(m.type==='ERROR'){error(m.message);return}
if(m.state){state(m.state);if(m.token){sessionStorage.setItem(room,m.token);go('/room/'+room,{replace:true})}}}
ws.onclose=e=>{pending(false);if(ws===socket.current)error(v=>e.code===4003?'You were removed by the host.':v||'Connection lost. Reconnecting…')}}
useEffect(()=>{error('');if(page==='room'){if(!socket.current)connect(code);const i=setInterval(()=>send('PING'),20000);return()=>clearInterval(i)}socket.current?.close();socket.current=null;state(undefined);pending(false)},[page,code])
const [tournament,mode]=useState(false);const create=page==='create'
return <main><header className="row justify-between"><Link to="/" className="row"><img width="28" src="/favicon.svg" alt=""/>BlackBox</Link><Link to="/how">How to play</Link></header>
{err&&<button className="error" role="alert" onClick={()=>error('')}>⚠ {err} ×</button>}
{busy&&<progress aria-label="Waiting"/>}
{page==='room'?s?<Room s={s} send={send}/>:<p>{!err&&'Waking up the lab. This can take about a minute.'}</p>:create||page==='join'?<form className="sheet" onSubmit={async e=>{e.preventDefault();error('');pending(true);const data=Object.fromEntries(new FormData(e.currentTarget));if(!create)return connect(String(data.code).trim().toUpperCase(),String(data.nickname))
const host_only=data.role!=='Host and play',scramble=data.shuffle!=='Off';delete data.role;delete data.shuffle;try{const res=await fetch('/api/rooms',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...data,host_only,scramble,rounds:+data.rounds,duration:+data.duration})});if(!res.ok)throw Error();const info=await res.json();sessionStorage[info.code]=info.token;connect(info.code)}catch{pending(false);error('Check the name and try again.')}}}>
<h2>{create?'Create game':'Join game'}</h2>{!create&&<label>Room code<input required name="code" defaultValue={code} maxLength={6}/></label>}<label>Nickname<input name="nickname" required minLength={2} maxLength={16}/></label>
{create&&<><label>Mode<select name="mode" value={tournament?'tournament':'casual'} onChange={e=>mode(e.target.value==='tournament')}><option value="casual">Casual</option><option value="tournament">Office tournament</option></select></label>{tournament&&<><label>Host role<select name="role"><option>Host only</option><option>Host and play</option></select></label><label>Shuffle symbols and cards<select name="shuffle"><option>On</option><option>Off</option></select></label></>}<label>Rounds<select name="rounds" defaultValue="3">{!tournament&&<option>1</option>}<option>3</option><option>5</option></select></label><label>Difficulty<select name="difficulty">{['ramp','beginner','intermediate','advanced'].map(d=><option key={d}>{d}</option>)}</select></label><label>Duration<select name="duration"><option value="0">Automatic</option>{[60,90,120].map(n=><option key={n} value={n}>{n} seconds</option>)}</select></label></>}
<button className="main" disabled={busy}>{create?'Create room':'Join room'}</button></form>:page==='how'?<div className="sheet"><h2>How to play</h2>{how.map((x,i)=><article key={x}>{i+1}. {x}</article>)}<Link className="btn" to="/">Back home</Link></div>:<div className="sheet"><h1>BlackBox</h1><p>Different clues. Limited experiments. One hidden truth.</p><Machine/><Link className="btn main" to="/create">Create game</Link><Link className="btn" to="/join">Join game</Link></div>}</main>}
createRoot(document.getElementById('root')!).render(<BrowserRouter><App/></BrowserRouter>)
