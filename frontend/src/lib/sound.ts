let audio:AudioContext|undefined
export function sound(kind:'tap'|'hum'|'ping'|'tick'|'win'|'lose'){
 if(localStorage.bbAudio!=='on'||!window.AudioContext)return
 audio??=new AudioContext()
 const [hz,end,duration]={tap:[480,290,.055],hum:[55,160,.86],ping:[880,1120,.21],tick:[640,640,.07],win:[380,1320,.45],lose:[210,70,.38]}[kind]
 const osc=audio.createOscillator(),gain=audio.createGain(),now=audio.currentTime
 osc.type=kind==='hum'?'triangle':'sine'
 osc.frequency.setValueAtTime(hz,now);osc.frequency.exponentialRampToValueAtTime(end,now+duration)
 gain.gain.setValueAtTime(.08,now);gain.gain.exponentialRampToValueAtTime(.001,now+duration)
 osc.connect(gain).connect(audio.destination);osc.start();osc.stop(now+duration)
}
