// From the project root, run node docs/preview.cjs [preview.gif]. Requires @napi-rs/canvas and sharp.
const {createCanvas}=require('@napi-rs/canvas');
const fs=require('node:fs'), {gunzipSync}=require('node:zlib'), path=require('node:path');
const {pathToFileURL}=require('node:url');
const sharp=require('sharp');
const docs=__dirname;
const destination=process.argv[2]||path.join(docs,'preview.gif');
const W=1120, GAP=6, w=(W-GAP)/2, top=56, h=310, bottom=76, H=top+h+bottom;
const start=1650, seconds=13.8, frameCount=160, delay=50, span=92, pen=30;
const white='#f4f7fc', muted='#adbed0', navy='#101822';
const panels=[
  {name:'Max-Pressure', letter:'A', accent:'#52e1c4', method:'mp'},
  {name:'DQN · Full', letter:'B', accent:'#a9a1ff', method:'dqn_full'}
];
const main=createCanvas(W,H), c=main.getContext('2d');
const map=createCanvas(w,h), ctx=map.getContext('2d');
const rect=(x,y,width,height,color,r=0)=>{
  c.fillStyle=color;
  if(!r){c.fillRect(x,y,width,height);return}
  c.beginPath();c.roundRect(x,y,width,height,r);c.fill();
};
function text(x,y,str,size,weight=500,color=white,align='left',font='Helvetica Neue'){
  c.font=weight+' '+size+'px "'+font+'"';
  c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;c.fillText(str,x,y);
}
function dot(x,y,r,fill) {
  c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fillStyle=fill;c.fill();
}
function phase(x,axis,state){
  const color=['#ff6676','#ffce6a','#52e1a1'][state];
  dot(x,28,9,color+'25');dot(x,28,5,color);
  text(x+14,28,axis,15,600,'#dce6f0');
}
function header(panel,signal) {
  rect(0,0,w,top,navy);
  rect(17,14,28,28,panel.accent,7);
  text(31,28,panel.letter,17,700,'#0b1723','center');
  text(58,27,panel.name,21,700);
  phase(w-148,'N–S',signal===0?2:signal===1?1:0);
  phase(w-70,'E–W',signal===2?2:signal===3?1:0);
}
function stats(panel,f) {
  const y=top+h;
  rect(0,y,w,bottom,navy);
  rect(0,y,w,1,'#263749');
  const labels=['Avg. wait','Travel time','Completed','Stopped','Pending'];
  const vals=[f[1].toFixed(1)+' s',f[2].toFixed(1)+' s',String(f[3]),String(f[4]),String(f[5])];
  for(let i=0;i<5;i++){
    const x=Math.round(w*(i+.5)/5);
    if(i)rect(Math.round(w*i/5),y+20,1,36,'#273344');
    text(x,y+21,labels[i],14,500,muted,'center');
    text(x,y+48,vals[i],21,700,i<2?panel.accent:i===4&&f[5]>0?'#ffce6a':white,'center');
  }
}
function timeTag(t){
  const x=W/2,y=top+12, s=Math.floor(t);
  let clock=Math.floor(s/60)+':'+String(s%60).padStart(2,'0');
  rect(x-135,y,270,32,'#091422ec',8);
  text(x-99,y+16,clock,15,700,'#eff7ff','center','Menlo');
  rect(x-65,y+8,1,16,'#465061');
  text(x-52,y+16,'High demand',14,500,'#e2eaf4');
  rect(x+44,y+8,1,16,'#465061');
  text(x+89,y+16,'Seed '+panels[0].run.seed,14,500,'#b1fff0','center');
}
(async()=>{
  const {drawFrame,streetLayer,phaseAt}=await import(pathToFileURL(path.join(docs,'scene.js')).href);
  const layer=streetLayer(createCanvas(w,h),span);
  for(const p of panels){
    p.run=JSON.parse(gunzipSync(fs.readFileSync(path.join(docs,'high_'+p.method+'_100.bin'))));
  }
  if (panels[0].run.seed!==panels[1].run.seed) throw Error('Mismatched traffic seeds');
  function render(t){
    rect(0,0,W,H,'#060e19');
    for(let i=0;i<panels.length;i++){
      const p=panels[i], f=p.run.frames[Math.floor(t)];
      c.save();c.translate(i*(w+GAP),0);
      header(p,phaseAt(p.run,t));
      drawFrame(ctx,layer,p.run,t,pen,span);c.drawImage(map,0,top);
      stats(p,f);
      c.restore();
    }
    timeTag(t);
  }
  const frames=process.env.STILLS?3:frameCount;
  const raw=Buffer.alloc(frames*W*H*4);
  for(let i=0;i<frames;i++){
    const t=start+i*seconds/frames;
    render(t);
    main.data().copy(raw,i*W*H*4);
  }
  if(process.env.STILLS)return;
  console.log('Rendering',W,H,frames,frames*delay+'ms');
  const input={raw:{width:W,height:H*frames,channels:4,pageHeight:H},limitInputPixels:false};
  await sharp(raw,input).gif({loop:0,delay:Array(frames).fill(delay),colours:256,effort:5,
      dither:0,interFrameMaxError:2,interPaletteMaxError:256}).toFile(destination);
  const md=await sharp(destination,{animated:true,limitInputPixels:false}).metadata();
  console.log(md.pages,'frames',md.pageHeight,'px high',md.delay.reduce((a,b)=>a+b,0),'ms',fs.statSync(destination).size,'bytes');
})().catch(e=>{console.error(e);process.exitCode=1});
