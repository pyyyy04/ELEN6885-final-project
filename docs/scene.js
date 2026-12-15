// SUMO's centre is (300,300). Draw in metres in a north-up local coordinate system.
// Static streetscape is illustrative. All moving vehicles and signal states come from SUMO.
const TAU = Math.PI*2;
const rotation = Math.PI/2;
function paint(c) {
  return {
    rect(x,y,w,h,col,r=0) {
      c.fillStyle=col;
      if(!r) { c.fillRect(x,y,w,h); return; }
      c.beginPath(); c.roundRect(x,y,w,h,r); c.fill();
    },
    circle(x,y,r,col) {
      c.fillStyle=col; c.beginPath(); c.arc(x,y,r,0,TAU); c.fill();
    },
    path(p,col,lw=0) {
      c.beginPath();c.moveTo(p[0],p[1]);
      for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);
      if (lw) { c.strokeStyle=col; c.lineWidth=lw; c.stroke(); }
      else {c.closePath(); c.fillStyle=col; c.fill();}
    },
    glow(x,y,r,col) {
      const g=c.createRadialGradient(x,y,0,x,y,r); g.addColorStop(0,col); g.addColorStop(1,col.slice(0,7)+'00');
      c.fillStyle=g; c.fillRect(x-r,y-r,r*2,r*2);
    }
  };
}

function background(c,extent) {
  let seed=197;
  const rnd=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;};
  const {rect,circle,path,glow}=paint(c);
  const repeat=(n,fn)=>{for(let i=0;i<n;i++)fn(i)};
  const quarter=fn=>{c.save();repeat(4,i=>{fn(i);c.rotate(rotation)});c.restore()};
  const lamp=(x,y)=>{glow(x,y,4.8,'#ffdb8540');circle(x,y,.3,'#172231');glow(x,y,1.6,'#fff4cc9c');circle(x,y,.17,'#fff2cb')};
  const tree=(x,y,r=1.55)=>{
    const hue=146+rnd()*35;
    circle(x+.38*r,y+.6*r,r*1.12,'#030b1390');
    circle(x,y,r,'#0b252b');
    repeat(20,i=>{
      const a=rnd()*TAU,d=r*rnd()*.8,dx=Math.cos(a)*d,dy=Math.sin(a)*d;
      circle(x+dx,y+dy,r*(.18+rnd()*.25),'hsl('+hue+' 35% '+(14+rnd()*5-(dx+dy)*1.9)+'%)');
    });
    circle(x-r*.12,y-r*.2,r*.45,'#67b59517');
  };
  function house(x,y,w,h,tone,solar=false){
    rect(x+2,y+2.1,w+.5,h+.6,'#050c1780',.5);
    rect(x+.4,y+.65,w+.7,h+1,'#0a111b',.35);
    rect(x+.6,y+.6,w-.15,h+.6,'#162335',.25);
    for(let k=1;k<w-.5;k+=1.26)rect(x+k,y+h+.36,.69,.5,rnd()<.28?'#f2c47f9c':'#4666737c');
    for(let k=1;k<h-.5;k+=1.26)rect(x+w+.25,y+k,.32,.66,rnd()<.28?'#fbde99a0':'#4666737c');
    rect(x,y,w,h,'#4c5e70',.23);rect(x+.1,y+.12,w-.2,h-.22,'#24303e',.17);
    rect(x+.38,y+.4,w-.76,h-.8,tone,.12);
    for(let k=1;k<w-.5;k+=1.7)rect(x+k,y+.5,.055,h-1,'#121f3070');
    rect(x+.55,y+.54,w-1.1,.15,'#122133bb');
    if(solar){
      for(let j=1;j<h-3.5;j+=2.64)for(let k=1;k<w-6.5;k+=3.85){
        rect(x+k+.28,y+j+.32,3.64,2.35,'#0e1728');
        rect(x+k,y+j,3.66,2.34,'#334f65');
        rect(x+k+.06,y+j+.05,3.54,2.2,'#132b46');
        rect(x+k+1.81,y+j,.04,2.2,'#415974');rect(x+k+.06,y+j+1.1,3.54,.04,'#415974');
      }
    }
    repeat(Math.min(3,Math.floor(h/3)),i=>{
      const u=x+w-3.4,v=y+1.1+i*2.38;
      rect(u+.46,v+.55,2,2,'#111c28');rect(u,v,2,2,'#46596a',.1);rect(u+.16,v+.16,1.7,1.7,'#324356');
      circle(u+1,v+1,.75,'#162534');circle(u+1,v+1,.48,'#2e3b49');
      repeat(4,z=>rect(u+.38,v+.58+z*.27,1.27,.048,'#576875'));
    });
    if(!solar){
      rect(x+1.35,y+1.32,Math.min(5,w/2),2.6,'#192638');rect(x+1.15,y+1,Math.min(5,w/2),2.6,'#3e4f5d');
      repeat(5,k=>rect(x+1.43,y+1.36+k*.38,Math.min(4.36,w/2-.5),.18,'#273a4e'));
      path([x+3,y+3.7,x+3,y+h-1.6,x+w-3.8,y+h-1.6],'#526170',.12);
    }
  }
  function parking(x,y,spots){
    rect(x-.3,y-.3,spots*2.67+.7,10.2,'#1d2a38',.3);
    for(let k=0;k<=spots;k++)rect(x+2.67*k,y,.09,5.1,'#78859294');
    rect(x,y,spots*2.67,.06,'#78859294');
    for (let k=0;k<spots;k++) {
      if(rnd()<.43)continue;
      const l=x+k*2.67+.42,m=y+.32+rnd()*.2;
      rect(l+.25,m+.18,1.8,4.52,'#0c141f',.3);
      rect(l,m,1.8,4.46,['#46596a','#2e4259','#5b5156','#47586f','#607079'][k%5],.3);
      rect(l+.15,m+.8,1.5,.74,'#192632',.1);rect(l+.15,m+3.1,1.5,.52,'#152639',.15);
    }
  }
  rect(-extent,-extent,2*extent,2*extent,'#152633');
  // A longer block becomes visible at the two wider zoom levels.
  quarter(()=>{
    for(let i=10;i<extent+16;i+=24) {
      for(let j=10;j<i-1;j+=24)house(i,j,17,16,'#263649',j%3===1);
      if(i>41)house(i,i,19,15,'#243342');
    }
  });
  quarter(i=>{
    rect(5,5,extent,extent,'#142532');
    for(let x=11;x<extent;x+=22)for(let y=11;y<extent;y+=20){
      if(x<53&&y<32)continue;
      house(x,y,15+rnd()*3,12+rnd()*3,'#243445',rnd()>.5);
      tree(x-1,y+3,1.5);tree(x-1,y+9,1.8);
    }
    for(let x=12;x<extent;x+=5.8)if(x>45)tree(x,8,1.45);
  });
  // North-west, north-east, south-west, south-east.
  rect(-50,-24,39,16,'#253445',.8);house(-35,-27,19,15,'#304154',true);house(-57,-25,17,14,'#26374b');
  house(-29,-47,18,16,'#293a48');parking(-52,-38,7);
  rect(8,-47,45,39,'#192e35',1);
  rect(9.2,-35,2,28,'#354454');rect(9,-16,39,1.45,'#354454');
  house(14,-32,15,14,'#324358');house(32,-31,23,14,'#293745',true);
  for(let j=0;j<6;j++)tree(14+j*6.1,-9.32,1.22+rnd()*.5);
  parking(-32,10.5,8);house(-55,12,18,19,'#2c4151');house(-32,23,20,13,'#263548',true);
  rect(8.1,8.2,22,28,'#183837',1.2);rect(8.1,13.2,33,1.8,'#394b57');
  rect(16.7,8.1,1.82,25,'#394b57');rect(8,22.85,23,1.5,'#344753');
  path([8,8,27,27],'#3b4e57',1.48);
  circle(17.6,17.6,5.7,'#384954');circle(17.6,17.6,4.6,'#1a333e');
  circle(17.6,17.6,4.28,'#39616a');circle(17.6,17.6,4.07,'#174956');
  circle(17.6,17.6,3.75,'#17424e');circle(17.6,17.6,1.2,'#417483');glow(17.6,17.6,4.1,'#3ac2da54');
  repeat(12,i=>{let a=i*TAU/12;circle(17.6+Math.sin(a)*2.9,17.6+Math.cos(a)*2.9,.1,'#75b7bf')});
  house(32,11,23,13,'#314256');house(32,28,17,13,'#223745');
  for(const [x,y] of [[11,13],[24,11],[27,14],[25,20],[27.5,22],[11.2,20],[10.8,26],[14,28],[20,27],[-12,-12],[-12,-16],[-12,-21],[-13,-28],[14,-20],[31,-18],[-35,16],[-34,20],[-9,22],[-9,27]])tree(x,y,1.48+rnd()*.45);
  for(const [x,y] of [[12.4,17.5],[23,17.5],[17.6,12.4],[17.6,22.9],[-15,-12],[-33,11],[31,-15],[-9,18]])lamp(x,y);
  // Kerbs and continuous sidewalks.
  quarter(()=>{
    const length=extent-6;
    rect(4.35,4.35,length,length*.0001+3.48,'#364653',1.6);
    rect(4.35,4.35,3.48,length,'#364653',1.6);
    for(let j=8;j<extent-1;j+=2.1){rect(j,4.65,.065,3,'#1e3041a0');rect(4.65,j,3,.065,'#1e3041a0')}
    for (let j=13;j<extent-1;j+=7) {
      rect(j-1,5.6,2.2,1.76,'#172631',.24);tree(j,6.6,1.18+rnd()*.48);
    }
    for(let j=15;j<extent-1;j+=8.5)tree(7.4,j,1.34+rnd()*.42);
  });
  const road='#293544';
  rect(-extent,-4.5,2*extent,9,road);rect(-4.5,-extent,9,2*extent,road);
  quarter(()=>{
    c.beginPath();c.moveTo(4.5,8);c.quadraticCurveTo(4.5,4.5,8,4.5);c.lineTo(4.45,4.45);c.closePath();c.fillStyle=road;c.fill();
    c.beginPath();c.moveTo(4.53,extent);c.lineTo(4.53,8);c.quadraticCurveTo(4.53,4.53,8,4.53);c.lineTo(extent,4.53);c.strokeStyle='#71808a';c.lineWidth=.2;c.stroke();
    rect(4.21,8,.22,extent,'#0d1824a0');rect(8,4.21,extent,.22,'#0d1824a0');
    rect(3.65,7.75,.105,extent,'#a6b3b5bb');rect(7.75,3.65,extent,.105,'#a6b3b5bb');
    rect(.075,7.4,.095,extent,'#e4b770cd');rect(7.4,.075,extent,.095,'#e4b770cd');
    for(let j=0;j<4;j++)rect(-2.95+j*1.58,7.7,.53,extent,'#0d1b291c');
    // Zebra crossings inside the simulated stop lines.
    for(let j=-3.37;j<3.5;j+=.75)rect(j-.18,4.88,.42,1.59,'#dbe6e5ac',.035);
    rect(.17,7.18,3.56,.29,'#dee9edca');
    for(let y=13;y<extent;y+=25){
      path([1.74,y,1.06,y+1.58,1.59,y+1.25,1.59,y+3.1,1.89,y+3.1,1.89,y+1.25,2.42,y+1.58],'#e0edf0ab');
      path([-1.74,y+3.1,-2.42,y+1.52,-1.89,y+1.85,-1.89,y,-1.59,y,-1.59,y+1.85,-1.06,y+1.52],'#e0edf08a');
    }
    for(let y=19;y<extent;y+=20){lamp(-4.94,y);lamp(y+6,4.95)}
    lamp(5.8,8.7);
  });
  // Fine grain is painted only on resize, never during playback.
  repeat(18000,()=>{const x=(rnd()-.5)*111,y=(rnd()-.5)*86;rect(x,y,.12,.115,rnd()>.5?'#e8f3fe0a':'#00081010')});
  const vignette=c.createRadialGradient(0,0,4,0,0,extent*.81);
  vignette.addColorStop(0,'#04102100');vignette.addColorStop(1,'#02081252');rect(-extent,-extent,extent*2,extent*2,vignette);
}

export function streetLayer(canvas,span) {
  const c=canvas.getContext('2d'), scale=canvas.width/span;
  c.save();c.translate(canvas.width/2,canvas.height/2);c.scale(scale,scale);
  background(c,span*.63);c.restore();
  return canvas;
}

function vehicle(c,p,connected,id,braking) {
  const {rect,path}=p;
  const color=connected?'#46ead4':['#c7d2e2','#9bacbf','#e1e9f1','#a9b6ce','#d7dde8'][id%5];
  c.fillStyle='#04081277';c.fillRect(-.88,-2.22,2.12,5);
  rect(-.95,-2.48,1.9,4.96,color,.41);
  rect(-.94,-1.4,1.88,3.11,connected?'#207572':'#546378',.16);
  path([-.73,-1.57,.73,-1.57,.59,-.67,-.59,-.67],'#122635');
  path([-.59,1.02,.59,1.02,.72,1.77,-.72,1.77],'#162a39');
  rect(-.65,-.67,1.30,1.76,color,.18);
  rect(-.73,-2.41,.45,.22,'#fffbd7',.08);rect(.28,-2.41,.45,.22,'#fffbd7',.08);
  if(braking) {rect(-.68,2.05,1.36,.18,'#ff7466');}
  rect(-.86,2.07,.54,.32,'#ff4e57',.09);rect(.32,2.07,.54,.32,'#ff4e57',.09);
  if(connected){rect(-.37,-.24,.74,.77,'#c4fff7',.27);}
}

// SUMO records the phase after the step. Movement from n to n+1 was
// governed by the signal in sample n+1. Counters stay at sample n.
export function phaseAt(run,t) {
  const i=Math.min(run.frames.length-1,Math.floor(t)+1);
  return run.frames[i][0];
}

export function drawFrame(c,layer,run,t,pen,span) {
  const w=layer.width,h=layer.height,s=w/span;
  c.drawImage(layer,0,0);
  // At the end, draw the last interval at u=1 so brake lights use actual displacement.
  const n=Math.min(run.frames.length-2,Math.floor(t)),u=t-n;
  const a=run.frames[n][7],b=run.frames[n+1][7];
  const p=paint(c), {glow,circle,rect}=p;
  const next=new Map();for(let j=0;j<b.length;j+=4)next.set(b[j],j);
  c.save();c.translate(w*.5,h*.5);c.scale(s,s);
  for(let i=0;i<a.length;i+=4){
    const id=a[i],j=next.get(id);
    if(j===undefined)continue;
    const dx=(b[j+1]-a[i+1])*.1,dy=(b[j+2]-a[i+2])*.1;
    const x=a[i+1]/10-300+dx*u,y=300-a[i+2]/10-dy*u;
    if(Math.abs(x)>span*.5+6||Math.abs(y)>h/(2*s)+6)continue;
    const angle=a[i+3]+u*((b[j+3]-a[i+3]+540)%360-180);
    const connected=run.cv[id]<=pen, stopped=dx*dx+dy*dy<.01;
    c.save();c.translate(x,y);c.rotate(angle*Math.PI/180);c.translate(0,2.5);
    if (connected)glow(0,0,4.1,'#11e9bf59');
    if(stopped)glow(0,2.58,1.67,'#ff403031');
    else glow(0,-3.16,2.32,'#f5f5cd25');
    vehicle(c,p,connected,id,stopped);
    c.restore();
  }
  // Each head sits on the right-hand verge of the incoming approach.
  const factor=Math.min(3.3,Math.max(1,span/100)),phase=phaseAt(run,t);
  for(let k=0;k<4;k++) {
    const state=(phase>>1)===k%2?phase%2?1:2:0;
    const col=['#ff5667','#ffd357','#36f6ab'][state];
    c.save();c.translate(6.56,6.36);c.scale(factor,factor);
    glow(0,0,4.13,col+'42');rect(-2.47,-1.01,4.94,2.02,'#718497',.57);rect(-2.33,-.88,4.66,1.76,'#09121f',.47);
    for(let l=0;l<3;l++){
      const x=1.43*(l-1);
      if(l===state)glow(x,0,1.7,col+'88');
      circle(x,0,.52,l===state?col:'#293846');
      if(l===state)circle(x-.09,-.1,.23,'#ffffff68');
    }
    c.restore(); c.rotate(rotation);
  }
  c.restore();
}
