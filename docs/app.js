import { streetLayer, drawFrame, phaseAt } from './scene.js?v=2';
import { mountAnalysis } from './analysis.js';

const $ = id => document.getElementById(id);
const all = sel => Array.from(document.querySelectorAll(sel));
const repo = 'https://github.com/pyyyy04/ELEN6885-final-project';
const icons = {
  play:'<path fill="currentColor" stroke="none" d="M6 4q0-1.8 1.5-1l13 8q1.5 1 0 2l-13 8Q6 22 6 20Z"/>',
  pause:'<path fill="currentColor" stroke="none" d="M5 4h5v16H5zm9 0h5v16h-5z"/>',
  reset:'<path d="M3 5v6h6M3 11a9 9 0 1 1 2.2 7.6"/>',
  expand:'<path d="M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6"/>',
  shrink:'<path d="M4 10h6V4m4 0v6h6m0 4h-6v6m-4 0v-6H4"/>',
  arrow:'<path d="M5 19 19 5M5 5h14v14"/>',
  right:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
  down:'<path d="m6 9 6 6 6-6" stroke-width="2.4"/>',
  out:'<path d="M5 12h14"/>',in:'<path d="M5 12h14M12 5v14"/>',
  close:'<path d="m5 5 14 14M19 5 5 19"/>',
  info:'<circle cx="12" cy="12" r="9.5"/><path d="M12 11v5m0-9v.5" stroke-width="2.2"/>',
  trend:'<path d="m1 14 5-5 4 5 4-7 4 5 5-6" stroke="#52e1c4"/><path d="m1 20 5-3 5 3 4-4 4 1 4-4" stroke="#a9a1ff"/>',
  layers:'<path d="m12 2 10 5-10 5L2 7zM2 12l10 5 10-5M2 17l10 5 10-5"/>',
  github:'<path fill="currentColor" stroke="none" d="M12 0a12 12 0 0 0-3.79 23.39c.6.11.82-.26.82-.58v-2.25c-3.34.73-4.04-1.42-4.04-1.42-.54-1.39-1.33-1.76-1.33-1.76-1.09-.74.08-.73.08-.73 1.21.08 1.84 1.24 1.84 1.24 1.07 1.84 2.81 1.31 3.5 1 .11-.78.42-1.31.76-1.61-2.66-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.12-.3-.54-1.53.12-3.18 0 0 1.01-.32 3.3 1.23a11.38 11.38 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18a4.63 4.63 0 0 1 1.24 3.22c0 4.61-2.81 5.63-5.49 5.93.43.37.82 1.1.82 2.22v3.3c0 .32.22.69.83.58A12 12 0 0 0 12 0Z"/>'
};
function icon(name,size=({info:15,down:16,arrow:14,layers:17,github:18,right:15})[name]||19){
  return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">'+icons[name]+'</svg>';
}
all('i[data-icon]').forEach(n=>n.innerHTML=icon(n.dataset.icon));
const state = {demand:'high',pen:30,a:'mp',b:'dqn_full'};
const spans=[186,135,92,72,57];
const colors=['#52e1c4','#a9a1ff'];
const speed=$('speed'), seek=$('seek'), notice=$('notice');
const speedLabel=document.createElement('span');
speedLabel.setAttribute('aria-hidden','true');
speed.before(speedLabel);
speed.onchange=()=>{speedLabel.textContent=speed.selectedOptions[0].text};
speed.onchange();
let zh=false, page='', logData, zoom=2, time=1650, playing=!matchMedia('(prefers-reduced-motion: reduce)').matches;
let loading=false,runs=[],panels=[],last=0,layer,drawn=-1,version=0,loopId,about=false;
const t=(en,cn)=>zh?cn:en;
const demandNames=()=>({low:t('Low','低'),med:t('Medium','中'),high:t('High','高')});
const methods=()=>({mp:'Max-Pressure',fixed:t('Fixed-time','定时控制'),dqn_full:t('Full DQN','全观测 DQN'),dqn_cv:t('CV-only DQN','仅联网车 DQN'),dqn_asym:t('Asymmetric DQN','非对称 DQN')});
const visOnly=m=>m==='dqn_cv'||m==='dqn_asym';
const format=s=>String(Math.floor(s/60)).padStart(2,'0')+':'+String(Math.floor(s%60)).padStart(2,'0');
const cache=new Map();
function file(m) {return state.demand+'_'+m+'_'+(visOnly(m)?state.pen:100)+'.bin'}
function load(m) {
  const name=file(m);
  if(cache.has(name))return cache.get(name);
  const task=(async()=>{
    const resp=await fetch(name);
    if(!resp.ok)throw Error(name+' '+resp.status);
    const stream=resp.body.pipeThrough(new DecompressionStream('gzip'));
    const run=await new Response(stream).json();
    if(run.frames.length!==1801 || run.method!==m || run.seed!==1004)throw Error('Incomplete recording');
    return run;
  })();
  cache.set(name,task);
  if(cache.size>6)cache.delete(cache.keys().next().value);
  task.catch(()=>cache.delete(name));
  return task;
}

function panes(){
  const labels=zh?['平均等待','平均行程','已通过','排队中','待入网']:['Avg. wait','Travel time','Completed','Stopped','Pending'];
  $('pair').innerHTML=['a','b'].map((key,i)=>
    '<article class="pane"><div class="pane-top"><div class="name"><span class="letter">'+key.toUpperCase()+'</span>'+
    '<label class="method-select"><span>'+methods()[state[key]]+'</span>'+icon('down')+
    '<select aria-label="'+t('Controller ','控制器 ')+key.toUpperCase()+'">'+Object.entries(methods()).map(([m,v])=>
      '<option value="'+m+'" '+(state[key]===m?'selected':'')+'>'+v+'</option>').join('')+'</select></label></div>'+
    '<div class="phases"><span><i></i>'+t('N–S','南北')+'</span><span><i></i>'+t('E–W','东西')+'</span></div></div>'+
    '<div class="map"><canvas aria-label="'+methods()[state[key]]+' SUMO '+t('replay','回放')+'"></canvas><div class="compass">N</div><div class="scale"></div></div>'+
    '<dl class="stats">'+labels.map((v,k)=>'<div><dt>'+v+'</dt><dd><span>–</span>'+(k<2?'<small>s</small>':'')+'</dd></div>').join('')+'</dl></article>'
  ).join('');
  panels=all('.pane').map((el,i)=>{
    const select=el.querySelector('select');
    select.onchange=()=>{
      const k=i?'b':'a', other=i?'a':'b';
      if(select.value===state[other])state[other]=state[k];
      state[k]=select.value;panes();refresh();
      all('.method-select select')[i].focus({preventScroll:true});
    };
    return {canvas:el.querySelector('canvas'),light:[...el.querySelectorAll('.phases i')],stat:[...el.querySelectorAll('dd span')],scale:el.querySelector('.scale')};
  });
  layer=null;
}
function settings(){
  for(const [id,map] of [['demand',demandNames()],['pen',{10:'10%',30:'30%',50:'50%',100:'100%'}]]){
    const node=$(id);
    node.innerHTML=Object.entries(map).map(([key,label])=>'<button data-key="'+key+'">'+label+'</button>').join('');
    node.onclick=e=>{
      const k=e.target.dataset.key;
      if(!k||k===String(state[id]))return;
      state[id]=id==='pen'?+k:k;refresh();
    };
  }
  panes();
}
function titleButton(id,str){$(id).title=str;$(id).setAttribute('aria-label',str)}
function options(){
  for(const id of ['pen','demand'])for(const b of $(id).children)b.setAttribute('aria-pressed',String(b.dataset.key===String(state[id])));
  $('rate').textContent=({low:250,med:400,high:475})[state.demand]+t(' veh/h',' 辆/小时');
  const part=visOnly(state.a)||visOnly(state.b);
  const dqn=[state.a,state.b].some(m=>m.startsWith('dqn_'));
  const sample=t('Single replay · traffic seed 1004','单次回放 · 车流种子 1004')+
    (dqn?t(' · retrained DQN seed 0',' · DQN 重训种子 0'):'');
  const hint=!part?t('CV share only changes colors here.','当前联网率仅影响标色。'):
    state.pen===100?t('Extra 100% CV scenario outside the paper.','100% 联网率为论文外的补充场景。'):
    t('CV policies see connected vehicles only.','部分观测策略只看到联网车。');
  $('source').textContent=sample+'  ·  '+hint;
}
async function refresh(){
  const ticket=++version;
  options();loading=true;last=0;notice.hidden=true;
  $('pair').setAttribute('aria-busy','true');$('toggle').disabled=true;
  const timer=setTimeout(()=>{if(version===ticket&&loading){notice.textContent=t('Loading SUMO replay…','正在载入仿真回放…');notice.hidden=false}},220);
  try {
    const fresh=await Promise.all([load(state.a),load(state.b)]);
    if(ticket!==version)return;
    runs=fresh;loading=false;notice.hidden=true;$('toggle').disabled=false;
    $('pair').setAttribute('aria-busy','false');drawn=-1;
    resize();syncPlayer();
  }catch(err){
    if(ticket!==version)return;
    console.error(err);notice.hidden=false;
    notice.textContent=typeof DecompressionStream==='undefined'?t('Please use a current browser with gzip support.','请使用支持 gzip 的新版浏览器。'):t('Could not load the replay.','无法载入回放。');
    const retry=document.createElement('button');retry.textContent=t('Retry','重试');retry.onclick=refresh;notice.append(retry);
  }finally{clearTimeout(timer)}
}
function profile(){
  const cv=$('profile'),c=cv.getContext('2d'),w=cv.width,h=cv.height, max=Math.max(1,...runs.flatMap(r=>r.frames.map(f=>f[4])));
  runs.forEach((r,i)=>{
    c.beginPath();
    for(let k=0;k<=1800;k+=3){
      const x=w*k/1800,y=h-1-(h-2)*r.frames[k][4]/max;
      if(!k)c.moveTo(x,y);else c.lineTo(x,y);
    }
    c.lineWidth=cv.width/cv.clientWidth;c.strokeStyle=colors[i]+'ae';c.stroke();
    c.lineTo(w,h);c.lineTo(0,h);c.closePath();c.fillStyle=colors[i]+'16';c.fill();
  });
}
function resize(){
  if(page!=='replay'||loading||!runs.length)return;
  const box=panels[0].canvas.getBoundingClientRect(),dpr=Math.min(2,devicePixelRatio||1);
  if(!box.width)return;
  const w=Math.round(box.width*dpr),h=Math.round(box.height*dpr);
  if(!layer||layer.width!==w||layer.height!==h||layer.span!==spans[zoom]){
    layer=document.createElement('canvas');layer.width=w;layer.height=h;layer.span=spans[zoom];
    streetLayer(layer,spans[zoom]);
    panels.forEach(p=>{
      p.canvas.width=w;p.canvas.height=h;p.context=p.canvas.getContext('2d',{alpha:false});
      const real=zoom===0?20:10;p.scale.style.width=(real*100/spans[zoom])+'%';p.scale.textContent=real+' m';
    });
  }
  $('in').disabled=zoom===spans.length-1;$('out').disabled=zoom===0;
  const spark=$('profile');spark.width=Math.max(60,Math.round(spark.clientWidth*dpr));spark.height=Math.round(spark.clientHeight*dpr);
  profile();drawn=-1;paint();
}
function paint(){
  if(loading||!layer||!runs.length||page!=='replay')return;
  const n=Math.floor(time);
  panels.forEach((p,i)=>{
    const run=runs[i],f=run.frames[n];
    drawFrame(p.context,layer,run,time,state.pen,spans[zoom]);
    if(drawn===n)return;
    p.stat.forEach((el,k)=>{const v=k<2?(f[6]?f[k+1].toFixed(1):'–'):String(f[k+1]);if(el.textContent!==v)el.textContent=v});
    const phase=phaseAt(run,time);
    p.light.forEach((el,d)=>{
      const active=d===Math.floor(phase/2),status=active?(phase%2?1:2):0;
      el.style.setProperty('--light',['#ff6778','#f3bf54','#52e1a0'][status]);
      const label=(zh?['红灯','黄灯','绿灯']:['Red','Yellow','Green'])[status];el.parentElement.title=label;el.setAttribute('aria-label',label);el.setAttribute('role','img');
    });
  });
  if(n!==drawn){
    drawn=n;$('clock').textContent=format(time);seek.value=n;
    seek.style.setProperty('--prog',time/18+'%');seek.setAttribute('aria-valuetext',format(time));
  }
}
function frame(stamp){
  loopId=0;
  if(!playing||loading||page!=='replay'||document.hidden||about)return;
  if(last)time=Math.min(1800,time+Math.min(250,stamp-last)*Number(speed.value)/1000);
  last=stamp;paint();
  if(time>=1800){playing=false;syncPlayer();return}
  loopId=requestAnimationFrame(frame);
}
function syncPlayer(){
  if(loopId)cancelAnimationFrame(loopId);
  last=0;
  $('toggle').innerHTML=icon(playing?'pause':'play',20);titleButton('toggle',playing?t('Pause','暂停'):t('Play','播放'));
  if(playing&&!loading&&page==='replay'&&!document.hidden&&!about)loopId=requestAnimationFrame(frame);
}
function toggle(){if(time>=1800)time=0;playing=!playing;syncPlayer()}
$('toggle').onclick=toggle;
$('reset').onclick=()=>{time=0;last=0;paint()};
seek.oninput=()=>{time=Number(seek.value);last=0;if(time>=1800){playing=false;syncPlayer()}paint()};
seek.onpointermove=e=>{
  const f=Math.min(1,Math.max(0,(e.clientX-seek.getBoundingClientRect().left)/seek.clientWidth));
  $('seektip').hidden=false;$('seektip').textContent=format(f*1800);$('seektip').style.left=Math.min(95,Math.max(5,f*100))+'%';
};
seek.onpointerleave=seek.onpointerup=()=>$('seektip').hidden=true;
$('out').onclick=()=>{zoom=Math.max(0,zoom-1);resize()};
$('in').onclick=()=>{zoom=Math.min(spans.length-1,zoom+1);resize()};
function expand(){
  const on=$('stage').classList.toggle('focus');
  $('expand').innerHTML=icon(on?'shrink':'expand');titleButton('expand',on?t('Exit focus mode','退出放大'):t('Enlarge comparison','放大对比'));resize();
}
$('expand').onclick=expand;
document.addEventListener('keydown',e=>{
  if(page!=='replay'||about||e.metaKey||e.altKey||e.ctrlKey)return;
  if(e.key==='Escape'&&$('stage').classList.contains('focus'))expand();
  if(e.target.closest('select,input,button,a,dialog'))return;
  if(e.code==='Space'){e.preventDefault();toggle()}
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();time=Math.min(1800,Math.max(0,time+(e.key==='ArrowRight'?5:-5)));paint()}
});
document.addEventListener('visibilitychange',syncPlayer);
new ResizeObserver(resize).observe($('pair'));

function explain(type){
  const body=[];
  if(type==='all'){
    body.push(t('<b>One matched scenario.</b> Both panels use the same scheduled arrivals and turns. We chose seed 1004 to illustrate how shorter waits can coincide with longer trips under high demand. The maps show the centre of a 600 m network. Positions are interpolated between one-second SUMO samples.','<b>同一组交通条件。</b> 两侧车辆计划到达的时间和转向相同。选取种子 1004 是为了展示高需求下等待缩短、行程却变长的现象。画面展示 600 米路网的中心区域，车辆位置由每秒一次的 SUMO 记录插值得到。'));
    body.push(t('<b>Simulation limits.</b> An extra SUMO junction check flagged two collisions with Asymmetric DQN at medium demand, at 25:53 with 10% CVs and 10:21 with 30% CVs. We kept the original trajectories. The study measures traffic flow and delay, and does not evaluate safety.','<b>仿真局限。</b> 额外开启 SUMO 路口检测后，中等需求的非对称 DQN 回放出现两次碰撞警告，联网率 10% 时在 25:53，30% 时在 10:21。原始轨迹均保留。本研究评估通行效率和延误，未评估交通安全。'));
    body.push(t('<b>Reading the counters.</b> Wait and travel are cumulative averages over vehicles that entered, including ongoing trips. Completed counts finished trips. Stopped counts halted vehicles across all four approaches. Pending counts vehicles due to enter but still outside. Neither time measure includes pre-entry delay.','<b>读懂指标。</b> 等待和行程是所有入网车辆的累计平均，含尚未完成的行程。已通过指已完成的行程数，排队中指四条进口车道上的停驶车辆数，待入网指已到发车时间但仍在网外的车辆。两种时间指标均不计入网前的延误。'));
    body.push(t('<b>Timeline.</b> The two lines track stopped vehicles for A and B. The replay opens at 27:30 to show heavy cross traffic. Restart to see the first arrivals. The first ten minutes favor north–south traffic, the next ten are balanced, and the last ten favor east–west. Demand is the hourly rate per approach.','<b>时间轴。</b> 双色折线表示 A 和 B 的排队车辆数。回放从 27:30 打开，点重置可回到第一秒。前十分钟南北向流量较大，中间十分钟平衡，最后十分钟东西向较大。需求值为每条进口车道的平均小时流量。'));
    body.push(t('<b>Replay vs. results.</b> The DQNs were retrained for 200 episodes with seed 0. Replay stops at 1,800 s. The paper averages multiple runs and finishes the final signal decision. Use Results for the original measurements.','<b>回放与论文。</b> DQN 使用训练种子 0 重新训练 200 回合。回放截至 1,800 秒。论文在最后一个信号决策完成后结束，汇总多次实验。要查看原始数据，请打开实验结果。'));
  }
  body.push(t('<b>Connected vehicles (CVs).</b> Mint vehicles transmit their state. Changing the share affects decisions for CV-only and asymmetric DQN. Full DQN and Max-Pressure see every car. Fixed-time uses 30 seconds of green followed by 3 seconds of yellow.','<b>联网车辆。</b> 薄荷绿色车辆会传递状态。改变比例会影响仅联网车 DQN 和非对称 DQN 的决策。全观测 DQN 和 Max-Pressure 都能看到所有车辆。定时策略每轮绿灯 30 秒，随后黄灯 3 秒。'));
  body.push(t('Asymmetric DQN uses a fully informed teacher during training. At deployment its student sees only CVs. At 100% all cars transmit, an additional condition beyond the paper’s CV comparisons.','非对称 DQN 在训练时使用全观测教师，部署时学生只能看到联网车辆。100% 联网率为论文原始对比之外的附加场景。'));
  $('method').querySelector('h2').textContent=type==='all'?t('About this replay','回放说明'):t('Connected vehicles','联网车辆');
  $('explanation').innerHTML=body.map(s=>'<p>'+s+'</p>').join('')+'<a href="'+repo+'/tree/main/docs" target="_blank" rel="noopener">'+t('Replay data and code ↗','回放数据和代码 ↗')+'</a>';
  about=true;syncPlayer();$('method').showModal();
}
all('[data-explain]').forEach(b=>b.onclick=()=>explain(b.dataset.explain));
$('method').onclose=()=>{about=false;syncPlayer()};
$('close').onclick=()=>$('method').close();
$('method').onclick=e=>{if(e.target===$('method')){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close()}};
function translate(){
  document.documentElement.lang=zh?'zh-CN':'en';
  all('[data-en]').forEach(n=>n.textContent=n.dataset[zh?'zh':'en']);
  $('lang').textContent=zh?'EN':'中文';
  for(const [id,en,cn] of [['reset','Restart from 00:00','回到起点'],['in','Zoom in','拉近'],['out','Zoom out','拉远'],['expand','Enlarge comparison','放大对比'],['speed','Playback speed','播放速度'],['close','Close','关闭'],['seek','Replay time','回放时间']])titleButton(id,t(en,cn));
  settings();
}
$('lang').onclick=()=>{zh=!zh;translate();route()};
async function route(){
  page=['#results','#training'].includes(location.hash)?location.hash.slice(1):'replay';
  const isReplay=page==='replay';
  if(!isReplay&&$('stage').classList.contains('focus'))expand();
  $('analysis').hidden=isReplay;$('replay').hidden=!isReplay;
  all('nav a').forEach(el=>{if(el.hash==='#'+page)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current')});
  window.scrollTo(0,0);syncPlayer();
  if(isReplay){panes();await refresh();return}
  try{
    if(!logData){
      $('analysis').textContent=t('Loading archived data…','正在载入原始实验数据…');
      const response=await fetch('results.json');
      if(!response.ok)throw Error(response.status);logData=await response.json();
    }
    if(page!=='replay')mountAnalysis($('analysis'),logData,page,zh,config=>{
      Object.assign(state,config);time=1650;playing=!matchMedia('(prefers-reduced-motion: reduce)').matches;location.hash='replay';
    });
  }catch(err){
    console.error(err);$('analysis').textContent=t('Could not read the archive. ','无法载入实验数据。');
    const retry=document.createElement('button');retry.textContent=t('Retry','重试');retry.onclick=route;$('analysis').append(retry);
  }
}
window.addEventListener('hashchange',route);
translate();route();
