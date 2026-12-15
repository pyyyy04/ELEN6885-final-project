// All numbers in these views are aggregate experimental results. The paired
// replay buttons open an example episode, not a reconstruction of the mean.
const color = { dqn_cv: '#52e1c4', dqn_asym: '#a9a1ff', dqn_full: '#70b4ff',
  mp: '#f3bc79', mp_cv: '#c99c6e', fixed: '#8395aa', dqn_iter: '#ec9ece' };
const play = '<svg width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 3.5L16 10 5 16.5Z" fill="currentColor" stroke="currentColor" stroke-linejoin="round"/></svg>';
const fmt = v => v.toFixed(1);
const difference = v => (v > 0 ? '+' : '') + v.toFixed(2).replace('-', '−');
const rates = [10, 30, 50];
// Language changes remount the same view. Keep its controls independent of the other view.
const selections = {
  results: { demand: 'med', pen: '10', metric: 'wait' },
  training: { demand: 'med', pen: '10', index: 1, sd: true }
};

export function mountAnalysis(root, data, page, zh, transition) {
  root.classList.add('analysis');
  const t = (en, cn) => zh ? cn : en;
  const training = page === 'training';
  const state = selections[page];
  const methods = {
    dqn_full: t('Full DQN', '全观测 DQN'), dqn_cv: t('CV-only DQN', '仅 CV 的 DQN'),
    dqn_asym: t('Asymmetric DQN', '非对称 DQN'), fixed: t('Fixed-time', '定时控制'),
    mp: 'Max-Pressure', mp_cv: t('CV-only Max-Pressure', '仅 CV 的 Max-Pressure'),
    dqn_iter: t('Self-iterated DQN', '自迭代 DQN'), a2c_full: t('Full A2C', '全观测 A2C'),
    a2c_cv: t('CV-only A2C', '仅 CV 的 A2C'), a2c_asym: t('Asymmetric A2C', '非对称 A2C')
  };
  const demands = {low: t('Low', '低'), med: t('Medium', '中'), high: t('High', '高')};
  const metrics = {
    wait: [t('Waiting time', '等待时间'), t('Seconds halted on incoming lanes per vehicle that entered.', '每辆入网车辆在进口车道上平均停等的秒数。')],
    travel: [t('Travel time', '行程时间'), t('Seconds from entry until arrival or episode end, averaged over all entrants.', '从入网到抵达或仿真结束的时间，按所有入网车辆取平均，单位为秒。')],
    throughput: [t('Throughput', '吞吐量'), t('Vehicles that completed their trips per episode.', '每回合完成行程的车辆数。')],
    entry: [t('Awaiting entry', '待入网车辆'), t('Scheduled vehicles still outside the network at episode end.', '每回合结束时按计划应已出发、但仍未入网的车辆数。')],
    queue: [t('Queue length', '排队长度'), t('Average number of halted vehicles across all four incoming lanes.', '四条进口车道上停等车辆总数的时间平均值。')]
  };
  const chip = key => 'style="--an-series:' + (color[key] || '#8ca4bb') + '"';
  const group = (field, title, options) =>
    `<div class="an-group" role="group" aria-label="${title}">
      ${field === 'metric' ? '' : `<span>${title}</span>`}
      <div class="an-options">${Object.entries(options).map(([key,label]) =>
        `<button type="button" data-${field}="${key}" aria-pressed="${state[field] === key}">${label}</button>`).join('')}</div>
    </div>`;
  const replay = (a,b,caption) => `<button type="button" class="an-replay" data-compare="${a},${b}">${play}${caption}</button>`;
  const head = () => `<div class="an-head">
    <div><h1>${training ? t('Learning curves','学习曲线') : t('Experiment results','实验结果')}</h1>
      <p>${training ? t('DQN checkpoints over 200 episodes · 10% connected vehicles for both CV policies', '200 回合的 DQN 训练过程 · 两种基于 CV 的策略均使用 10% 渗透率') :
        t('320 runs across 49 settings · Each run averages 10 shared test scenarios', '49 组配置，共 320 次运行 · 每次运行取 10 个共同测试场景的均值')}</p>
    </div>
    <div class="an-filters">
      ${group('demand',t('Demand','车流需求')+' · '+({low:250,med:400,high:475})[state.demand]+t(' veh/h per approach',' 辆/小时/进口道'),training ? {med: demands.med, high: demands.high} : demands)}
      ${training ? '' : group('pen',t('Connected vehicles (CVs)','联网车辆 (CV) 占比'),{10:'10%',30:'30%',50:'50%'})}
    </div></div>`;

  // Use one scale from zero to the largest observed mean. Never infer a
  // training standard deviation for deterministic controllers.
  function rankings() {
    const {metric, demand, pen} = state;
    const higher = metric === 'throughput';
    const rows = data.summary.filter(r => r.demand === demand && (r.pen === +pen || r.pen === 100))
      .sort((a,b) => (a[metric] - b[metric]) * (higher ? -1 : 1));
    const max = Math.max(...rows.map(r => r[metric]));
    const unit = ['travel','wait'].includes(metric) ? t('s','秒') : t('veh','辆');
    const format = v => metric === 'entry' && demand !== 'high' ? v.toFixed(2) : fmt(v);
    return `<section class="an-panel an-rank">
      ${group('metric', t('Performance metric','绩效指标'), Object.fromEntries(Object.entries(metrics).map(([k,m])=>[k,m[0]])))}
      <p class="an-definition">${metrics[metric][1]}</p>
      <div class="an-row an-columns"><span>${t('Controller','控制器')}</span>
        <span>${higher ? t('Higher is better ↑','越高越好 ↑') : t('Lower is better ↓','越低越好 ↓')}</span>
        <span>${t('Mean','均值')} (${unit})</span><span>± ${t('SD','标准差')}</span>
      </div>
      ${rows.map(r => `<div class="an-row" ${chip(r.method)}>
        <div class="an-label">${methods[r.method]}</div>
        <div class="an-track" aria-hidden="true"><i style="width:${100*r[metric]/max}%"></i></div>
        <strong>${format(r[metric])}</strong>
        <span>${r.sd[metric] === null ? '—' : '± ' + format(r.sd[metric])}</span>
      </div>`).join('')}
      <p class="an-foot">${t('Sample SD across 10 DQN or 5 A2C training seeds. Rule-based controllers have no training variability. A2C was evaluated only at medium demand.', '样本标准差来自 10 个 DQN 或 5 个 A2C 训练种子。规则控制器无需训练。A2C 仅在中等需求下评估。')}</p>
    </section>`;
  }

  function context() {
    const {demand, pen} = state;
    const get = (m,p=100) => data.summary.find(r => r.demand === demand && r.method === m && r.pen === p);
    const cv = rates.map(p=>get('dqn_cv',p).wait);
    const full = get('dqn_full'), mp = get('mp');
    const peak = Math.max(...cv) * 1.1;
    return `<aside class="an-side">
      <section class="an-panel">
        <h2>${t('Effect of CV penetration','渗透率的影响')}</h2>
        <p>${t('Mean waiting time for the CV-only DQN', '仅使用 CV 的 DQN 平均等待时间')}</p>
        <div class="an-spark">
          ${cv.map((v,i) => `<button type="button" data-pen="${rates[i]}" aria-pressed="${rates[i] === +pen}">
            <span style="height:${100*v/peak}%"><b>${fmt(v)}${t('s',' 秒')}</b></span><small>${rates[i]}%</small>
          </button>`).join('')}
          <div class="an-reference" style="bottom:${100*full.wait/peak}%"></div>
        </div>
        <div class="an-benchmark"><span></span>${t('Full DQN','全观测 DQN')} · ${fmt(full.wait)} ${t('s','秒')}</div>
        ${replay('dqn_cv','dqn_asym', t('Replay CV-only vs. asymmetric','回放仅 CV 与非对称 DQN'))}
      </section>
      <section class="an-panel">
        <h2>${t('Full DQN vs. Max-Pressure','全观测 DQN 与 Max-Pressure')}</h2>
        <p>${demand === 'high' ? t('Shorter waits came with longer trips. Neither time metric counts delays before entry.', '平均等待更短，平均行程却更长。两项指标都未计入入网前的延误。') :
          t('Full DQN had shorter mean waits and trips under this demand.', '在此需求下，全观测 DQN 的平均等待和行程时间均较短。')}</p>
        <div class="an-duel"><span></span><b>DQN</b><b>Max-P.</b>
          ${['wait','travel','throughput','entry'].map(k => `<span>${metrics[k][0]}${k==='wait'||k==='travel'?' ('+t('s','秒')+')':''}</span><strong>${fmt(full[k])}</strong><strong>${fmt(mp[k])}</strong>`).join('')}
        </div>
        ${replay('mp','dqn_full', t('Replay both controllers','同步回放两种控制器'))}
      </section>
    </aside>`;
  }

  function tests() {
    const rows = data.tests.filter(r => r.demand === state.demand && r.pen === +state.pen);
    const primary = data.tests.filter(r=>r.family === 'asym_vs_cv');
    const min = Math.min(...primary.map(r=>r.welch_p_holm)).toFixed(3);
    return `<details class="an-panel an-tests">
      <summary>${t('Statistical comparisons','统计检验')}<span>${demands[state.demand]} · ${state.pen}% CV</span></summary>
      <p>${t(`No difference between asymmetric and CV-only DQN met the 5% threshold after Holm correction across 18 comparisons (minimum adjusted Welch P = ${min}). This does not establish equivalence.`, `非对称 DQN 与仅使用 CV 的 DQN 共 18 项比较，经 Holm 校正后均未达到 5% 显著性水平（最小 Welch 校正 P 值为 ${min}）。这并不能证明两者等效。`)}</p>
      <div class="an-table-wrap" tabindex="0" role="region" aria-label="${t('Selected comparisons','当前比较')}">
      <table><thead><tr><th>${t('DQN comparison','DQN 方法比较')}</th><th>${t('Metric','指标')}</th><th>Δ (${t('s','秒')})</th>
        <th>Welch P</th><th>Welch + Holm</th><th>${t('Paired P','配对 P')}</th><th>${t('Paired + Holm','配对 + Holm')}</th></tr></thead>
        <tbody>${rows.map(r => `<tr>
          <td>${methods[r.method].replace(' DQN','')} − ${methods[r.reference].replace(' DQN','')}</td>
          <td>${metrics[r.metric.slice(4)][0]}</td><td>${difference(r.difference_s)}</td>
          ${[r.welch_p,r.welch_p_holm,r.paired_p,r.paired_p_holm].map(p=>`<td>${p.toFixed(4)}</td>`).join('')}</tr>`).join('')}</tbody>
      </table></div>
      <p>${t('Each method uses 10 training seeds. Both tests are two-sided. We applied Holm correction separately to the 18 primary and 24 self-iteration comparisons. Self-iteration used 600 episodes instead of 200.', '每种方法使用 10 个训练种子。两种检验均为双侧检验。18 项主比较和 24 项自迭代比较分别做 Holm 校正。自迭代共训练 600 回合，其他方法训练 200 回合。')}</p>
    </details>`;
  }

  // Labels use CSS percentages so the SVG can resize without distorting
  // typography. All checkpoints are present in the DOM and selectable.
  function curves() {
    const series = data.curves.filter(r=>r.demand===state.demand);
    const episodes = series[0].episodes;
    const x = i=>i*100/(episodes.length-1);
    const max = Math.ceil(Math.max(...series.flatMap(r=>r.mean.map((m,i)=>m+(state.sd?r.sd[i]:0))))/20)*20;
    const y = v=>100-100*v/max;
    const points = (r,dir=0)=>r.mean.map((m,i)=>x(i)+','+y(m+dir*r.sd[i]));
    const label = t('Training episode','训练回合');
    const ticks = Array.from({length: max/20+1}, (_,i)=>i*20);
    return `<div class="an-grid">
      <section class="an-panel an-training">
        <div class="an-chart-head"><h2>${t('Mean waiting time (s)','平均等待时间（秒）')}</h2>
          <label><input type="checkbox" data-bands ${state.sd?'checked':''}> ± 1 ${t('SD','标准差')}</label>
        </div>
        <div class="an-legend">${series.map(r=>`<span ${chip(r.method)}><i></i>${methods[r.method]}</span>`).join('')}</div>
        <div class="an-plot" tabindex="0" role="slider" aria-label="${label}" aria-valuemin="${episodes[0]}" aria-valuemax="${episodes.at(-1)}" aria-valuenow="${episodes[state.index]}">
          ${ticks.map(v=>`<div class="an-y" style="top:${y(v)}%"><span>${v}</span></div>`).join('')}
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            ${state.sd ? series.map(r=>`<polygon points="${points(r,1).concat(points(r,-1).reverse()).join(' ')}" fill="${color[r.method]}" opacity=".13"/>`).join(''):''}
            ${series.map(r=>`<polyline points="${points(r).join(' ')}" fill="none" vector-effect="non-scaling-stroke" stroke-width="2.6" stroke-linejoin="round" stroke="${color[r.method]}"/>`).join('')}
          </svg>
          ${episodes.map((ep,i)=>`<div class="an-x" data-checkpoint="${i}" style="left:${x(i)}%"><span>${ep}</span>
            ${series.map(r=>`<i style="top:${y(r.mean[i])}%;--an-series:${color[r.method]}"></i>`).join('')}</div>`).join('')}
        </div>
        <div class="an-axis">${label}</div>
        <p class="an-foot">${t('Each point averages 10 training seeds. Each policy was tested on the same three traffic scenarios, separate from the ten used for final evaluation. Shading shows one sample standard deviation.', '每个点为 10 个训练种子的均值。各次策略评估共用 3 个交通场景，与最终测试的 10 个场景互不重叠。阴影表示一个样本标准差。')}</p>
      </section>
      <aside class="an-side">
        <section class="an-panel">
          <div class="an-chart-head"><h2 data-episode></h2>
            <div class="an-steps">${[-1,1].map(dir=>`<button type="button" data-step="${dir}" aria-label="${dir===1?t('Next checkpoint','下一个检查点'):t('Previous checkpoint','上一个检查点')}"><svg width="16" height="16" viewBox="0 0 16 16"><path d="${dir===1?'M6 3l5 5-5 5':'M10 3L5 8l5 5'}" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></button>`).join('')}</div>
          </div>
          <p>${t('Mean ± SD in seconds','均值 ± 标准差（秒）')}</p>
          <div class="an-readings" aria-live="polite"></div>
          <p>${t('Move across the chart, tap a point or use the arrow keys to inspect a checkpoint.', '在图上移动、轻触或用方向键查看各回合的数据。')}</p>
        </section>
        <section class="an-panel">
          <h2>${t('Early training','训练初期')}</h2>
          <p>${t('Mean waits were longer for the asymmetric DQN than for the CV-only DQN at episode 20, then shorter at the next four checkpoints. The gap narrowed by episode 200. We did not test learning speed statistically.', '与仅使用 CV 的 DQN 相比，非对称 DQN 在第 20 回合的平均等待时间更长，接下来四个检查点更短。到第 200 回合，差距已缩小。未对学习速度做显著性检验。')}</p>
          ${replay('dqn_cv','dqn_asym',t('Replay retrained DQNs (seed 0)','回放重训的 DQN（种子 0）'))}
        </section>
      </aside>
    </div>`;
  }
  function bindChart() {
    const series = data.curves.filter(r=>r.demand===state.demand);
    const plot = root.querySelector('.an-plot');
    const eps = series[0].episodes, last = eps.length-1;
    const steps = root.querySelectorAll('[data-step]');
    function select(i) {
      state.index = Math.min(last,Math.max(0,i));
      const n = state.index;
      root.querySelectorAll('[data-checkpoint]').forEach(el=>el.classList.toggle('an-selected', +el.dataset.checkpoint===n));
      root.querySelector('[data-episode]').textContent = t('Episode '+eps[n], '第 '+eps[n]+' 回合');
      plot.setAttribute('aria-valuenow',eps[n]);
      steps.forEach(b=>b.setAttribute('aria-disabled',n + +b.dataset.step < 0 || n + +b.dataset.step > last));
      root.querySelector('.an-readings').innerHTML = series.map(r=>`<div ${chip(r.method)}><i></i><span>${methods[r.method]}</span><strong>${fmt(r.mean[n])}</strong><small>± ${fmt(r.sd[n])}</small></div>`).join('');
    }
    select(state.index);
    const inspect = e => {
      const box = plot.getBoundingClientRect();
      const pos = Math.round(last*(e.clientX-box.left)/box.width);
      if (pos !== state.index) select(pos);
    };
    plot.onpointerdown = inspect;
    plot.onpointermove = e => { if(e.pointerType==='mouse'||e.buttons) inspect(e); };
    plot.onkeydown = e => {
      const options = {ArrowLeft:-1,ArrowRight:1,ArrowUp:1,ArrowDown:-1,Home:-last,End:last};
      if(!Object.hasOwn(options,e.key)) return;
      e.preventDefault();
      select(state.index+options[e.key]);
    };
    steps.forEach(b=>b.onclick=()=>select(state.index + +b.dataset.step));
    root.querySelector('[data-bands]').onchange = e => {
      state.sd = e.target.checked;
      draw();
      root.querySelector('[data-bands]').focus({preventScroll:true});
    };
  }
  function draw() {
    const expanded = !!root.querySelector('.an-tests[open]');
    root.innerHTML = head() + (training ? curves() : `<div class="an-grid">${rankings()}${context()}</div>${tests()}`);
    if (training) bindChart();
    else root.querySelector('.an-tests').open = expanded;
    for(const field of ['demand','pen','metric']) {
      root.querySelectorAll('[data-'+field+']').forEach((btn,i)=>{
        btn.onclick = () => {
          if (state[field]===btn.dataset[field]) return;
          state[field] = btn.dataset[field];
          draw();
          root.querySelectorAll('[data-'+field+']')[i].focus({preventScroll:true});
        };
      });
    }
    root.querySelectorAll('[data-compare]').forEach(btn=>btn.onclick=()=>{
      const [a,b] = btn.dataset.compare.split(',');
      transition({demand:state.demand, pen:+state.pen, a, b});
    });
  }
  draw();
}
