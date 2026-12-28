// The web side of web/check.sh: bun web/rider.js <ws url> <room> <seconds>
// The game's own game/online.js plays without a page: น้องส้ม sits on a tuk-tuk that drives a circle, and what the page would draw of the others is compared with
// where ROS has them. The courses follow from the clock of the server, the same lines are in ws/src/yipeng_bridge/test/fake.py.
import {online} from '../out/web/game/online.js'
import {decodeServer,encodeClient} from '../out/web/net/wire.js'
import {ROOF_HEIGHT,SEAT_BACK} from '../out/web/game/traffic.js'

const [url,room,seconds]=process.argv.slice(2),origin=url.replace(/^ws/,'http'),{hypot,sin,cos,PI,max,abs}=Math
const KINDS=['tuktuk','scooter','songthaew','car','bus','truck'],RIDES=['','songthaew','car','truck','bus','tuktuk','boat','scooter','plane'],GATE=[776.7,-59.5],LEAVES=[3,12]
const around=([x,y],r,a,w)=>({x:x+r*cos(a),y:y+r*sin(a),yaw:a+(w>0?1:-1)*PI/2,speed:r*abs(w)})
const tuktuk=t=>around(GATE,25,.3*t+.2*sin(.8*t),.3+.16*cos(.8*t))
const mine=t=>around([800,-20],18,-.4*t-.2*sin(.9*t),-.4-.18*cos(.9*t))
const car=(i,t)=>around(GATE,40+12*i,i*2.4+8/(40+12*i)*t,8/(40+12*i))
// Who of the others is it, and where is that one at the second t? The number in a name is the id of the vehicle.
function course(name,t){
  if(!name?.endsWith(' · ROS'))return null
  const i=/ (\d+) · ROS$/.exec(name)?.[1]
  return name.startsWith('ยายสาย')?{...tuktuk(t),kind:'tuktuk'}:i===undefined?null:{...car(Number(i),t),kind:KINDS[i%6]}
}
// As crowd.js draws it: the vehicle hangs below the player and a little ahead.
const middle=({x,y,z,yaw,ride})=>{const kind=RIDES[ride],b=SEAT_BACK[kind]??0;return {kind,x:x+b*sin(yaw),y:-(z+b*cos(yaw)),high:y-ROOF_HEIGHT[kind]-.035,yaw:yaw-PI/2}}

let still=null   // the time stands still while a picture is drawn
const now=()=>still??performance.now(),names=new Map(),pongs=[]
const raw={apart:0,turn:0,speed:0,high:0,n:0,late:[]},turnOff=(a,b)=>abs(Math.atan2(sin(a-b),cos(a-b)))*180/PI
let skew=0,left=null,began=Infinity
const dump=[]
// Every frame as it comes from the wire: the vehicle in it, and where it was at that moment.
function watch(f){
  for(const p of [...f?.welcome?.players??[],...f?.joined?[f.joined]:[]])names.set(p.id,p.name)
  if(f?.left){if(/ 3 · ROS$/.test(names.get(f.left.id)))left??=(now()-skew)/1000;names.delete(f.left.id)}
  if(f?.pong){const rtt=now()-f.pong.ms;pongs.push([rtt,f.pong.ms+rtt/2-f.pong.serverMs]);skew=pongs.toSorted((a,b)=>a[0]-b[0])[0][1]}
  for(const {id,pose} of f?.snapshot?.players??[]){
    const is=course(names.get(id),f.snapshot.ms/1000);if(!is||now()<began+1500)continue
    const at=middle({x:pose.x/100,y:pose.y/100,z:pose.z/100,yaw:pose.yaw*PI/2048,ride:pose.ride}),dx=at.x-is.x,dy=at.y-is.y
    if(at.kind!==is.kind)throw new Error(names.get(id)+' came as '+at.kind)
    raw.apart=max(raw.apart,hypot(dx,dy));raw.turn=max(raw.turn,turnOff(at.yaw,is.yaw));raw.speed=max(raw.speed,abs(pose.speed/100-is.speed));raw.high=max(raw.high,abs(at.high));raw.n++
    if(process.env.DUMP&&names.get(id).startsWith('ยายสาย'))dump.push([f.snapshot.ms,-(dx*cos(is.yaw)+dy*sin(is.yaw))/is.speed*1000])
    raw.late.push(-(dx*cos(is.yaw)+dy*sin(is.yaw))/is.speed*1000)
  }
}
function dial(address,{open,frame,close}){
  const socket=new WebSocket(address,{headers:{Origin:origin}});socket.binaryType='arraybuffer';socket.onopen=open;socket.onclose=close
  socket.onmessage=e=>{const bytes=new Uint8Array(e.data);watch(decodeServer(bytes));frame(bytes)}
  return {send:b=>socket.readyState===1&&socket.send(b),close:()=>socket.close()}
}
// The clock of the server first, on a line of its own.
await new Promise((done,fail)=>{
  const s=new WebSocket(url,{headers:{Origin:origin}});let n=0;s.binaryType='arraybuffer';s.onerror=fail
  const ping=()=>s.send(encodeClient({ping:{ms:Math.round(now())}}))
  s.onopen=()=>{s.send(encodeClient({hello:{version:1,name:'เวลา · ROS',coat:0,room}}));ping()}
  s.onmessage=e=>{const f=decodeServer(new Uint8Array(e.data));if(f?.pong){watch(f);if(++n<20)setTimeout(ping,20);else{s.close();done()}}}
})
const me=()=>{   // as myPose() has it: on the roof, and the speed of a rider is always 0
  const p=mine((now()-skew)/1000),yaw=p.yaw+PI/2,b=SEAT_BACK.tuktuk
  return {x:p.x-b*sin(yaw),y:.035+ROOF_HEIGHT.tuktuk,z:-p.y-b*cos(yaw),yaw,speed:0,clip:4,who:0,ride:5,drone:null}
}
const store={getItem:k=>k==='yipeng.name'?'น้องส้ม':null,setItem(){}}
const game=online({url,room,me,words:{names:['น้องส้ม'],count:'{n}',emotes:[]},store,on:{colors:[]},dial,probe:null,clock:now,doc:null})
began=now();game.start()
// 60 pictures a second. The page shows everybody as they were 120 ms ago.
const shown={apart:0,n:0,rush:0,m:0},rows=[],before=new Map(),since=new Map()
let k=0,most=0
while(now()-began<seconds*1000){
  still=performance.now();game.update();const t=(still-skew)/1000
  if(now()-began>1500){
    most=max(most,game.near.length)
    for(const p of game.near){
      // Who has only just come stands at the first place the page has heard of. That is not motion yet.
      if(!since.has(p.id))since.set(p.id,t)
      const is=course(p.name,t-.12);if(!is||t-since.get(p.id)<.5)continue
      const at=middle(p),d=hypot(at.x-is.x,at.y-is.y),b=before.get(p.id);shown.apart=max(shown.apart,d);shown.n++
      if(b&&t>b.t+.005&&t<b.t+.05){shown.rush+=(hypot(at.x-b.x,at.y-b.y)/(t-b.t)-is.speed)**2;shown.m++}
      before.set(p.id,{t,...at})
      if(p.name.startsWith('ยายสาย')&&k%60===0)rows.push([t,is.x,is.y,at.x,at.y,d,is.speed,p.speed])
    }
  }
  still=null;k++;await Bun.sleep(max(0,began+k*1000/60-now()))
}
game.close()
if(process.env.DUMP)await Bun.write(process.env.DUMP,JSON.stringify(dump))
const f=(v,n=2,w=0)=>v.toFixed(n).padStart(w),late=raw.late.toSorted((a,b)=>a-b),at=q=>late[Math.floor(q*(late.length-1))]??NaN
console.log('ROS -> web: ยายสาย drives in ROS, game/online.js says where the page draws her (as she was 120 ms ago, like everybody)\n  second     ROS has it at       the page has it at    apart   speed  the page')
for(const r of rows)console.log(`  ${f(r[0],1,6)}   ${f(r[1],2,7)} ${f(r[2],2,7)}    ${f(r[3],2,7)} ${f(r[4],2,7)}   ${f(r[5],2,5)} m   ${f(r[6],2,5)}   ${f(r[7],2,5)}`)
console.log(`  greatest error over ${most} vehicles: ${f(raw.apart)} m, ${f(raw.turn,1)} degrees, ${f(raw.speed)} m/s in ${raw.n} places on the wire (wheels ${f(raw.high,3)} m off the ground); ${f(shown.apart)} m in ${shown.n} drawn ones`)
console.log(`  when the server passes a place on it is ${f(at(.05),0)} to ${f(at(.95),0)} ms old, mostly ${f(at(.5),0)}; from picture to picture the speed is off by ${f(Math.sqrt(shown.rush/shown.m))} m/s (rms)`)
if(seconds>13)console.log(`  a car went home at second ${LEAVES[1]}, its player left at ${left?.toFixed(1)??'?'}`)
process.exit(raw.n>100&&most===21&&raw.apart<1&&raw.turn<5&&raw.speed<1.5&&(seconds<=13||left>LEAVES[1]&&left<LEAVES[1]+2)?0:1)
