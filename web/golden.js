// bun web/golden.js   what the web game itself writes, for the test of the bridge: ws/src/yipeng_bridge/test/golden.json
// Bytes come from the game's own net/wire.js, places from toWire of game/online.js, seats from game/traffic.js. Needs our copy: web/start-web.sh copy
import {encodeClient,encodeServer,decodeServer} from '../out/web/net/wire.js'
import {toWire} from '../out/web/game/online.js'
import {ROOF_HEIGHT,SEAT_BACK} from '../out/web/game/traffic.js'

const hex=bytes=>Buffer.from(bytes).toString('hex')
const kinds=['','songthaew','car','truck','bus','tuktuk','boat','scooter','plane']
// A vehicle in the axes of the web game, and its player: on the roof, as ownPose() in traffic.js puts it.
function rider(kind,x,z,yaw,{speed=0,who=0,y=0}={}){
  const back=SEAT_BACK[kind]??0
  return toWire({x:x-back*Math.sin(yaw),y:y+.035+ROOF_HEIGHT[kind],z:z-back*Math.cos(yaw),yaw,speed,clip:4,who,ride:kinds.indexOf(kind)})
}
const rides=[['tuktuk',776.7,59.5,0],['tuktuk',776.7,59.5,Math.PI/2],['songthaew',-12.345,-640.005,-2.5],['scooter',.004,-.004,3.14159],['car',-985,965,1e-4],
  ['bus',1000,-985,6.2831],['truck',412.77,33.333,4.712]].map(([kind,x,z,yaw],i)=>{
  const o={speed:i*2.345,who:i%3},pose=rider(kind,x,z,yaw,o)
  return {kind,x,z,yaw,...o,pose,hex:hex(encodeClient({move:{seq:i*77+1,ms:i*987654321,pose}}))}
})
const hellos=[['ยายสาย · ROS',1,''],['',0,'check-1'],['a'.repeat(200),7,'x']].map(([name,coat,room])=>({name,coat,room,hex:hex(encodeClient({hello:{version:1,name,coat,room}}))}))
const pings=[0,1,127,128,4294967295,1e13].map(ms=>({ms,hex:hex(encodeClient({ping:{ms}}))}))
const [a,b,c]=rides.map(r=>r.pose),walker=toWire({x:-3.21,y:.45,z:7.89,yaw:-1,speed:1.6,clip:1,who:2,ride:0,drone:{x:-3,y:9,z:8,yaw:2}})
const server=[{welcome:{id:300,rate:15,players:[]}},{welcome:{id:1,rate:15,players:[{id:2,name:'น้องส้ม',coat:3},{id:4294967295,name:'b',coat:0}]}},{joined:{id:9,name:'ยายศรี',coat:5}},{left:{id:70000}},
  {snapshot:{ms:123456789012,players:[{id:1,pose:a},{id:200,pose:walker},{id:3,pose:c}]}},{snapshot:{ms:5,players:[{id:77,pose:b}]}},{spots:{players:[{id:5,x:-900,z:812},{id:6,x:0,z:-1}]}},
  {said:{id:4,kind:7}},{pong:{ms:1234567,serverMs:4294967295}},{refused:{reason:1}}].map(frame=>{const bytes=encodeServer(frame);return {hex:hex(bytes),says:decodeServer(bytes)}})
await Bun.write(new URL('../ws/src/yipeng_bridge/test/golden.json',import.meta.url),JSON.stringify({roof:ROOF_HEIGHT,back:SEAT_BACK,rides,hellos,pings,server},null,1)+'\n')
console.log(rides.length+hellos.length+pings.length,'frames of a client,',server.length,'of the server')
