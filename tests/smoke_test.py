"""交互冒烟测试：静态一致性检查 + 无头 Edge 渲染后模拟点击，覆盖曝光三角模拟器、灵感库、构图方案、安全快门、EV 速查表、课程。

用法（仓库根目录）：
  1) python -m http.server 8391 --bind 127.0.0.1 --directory .
  2) python tests/smoke_test.py        # 输出 SUMMARY 与所有 FAIL / JSERR 行
"""
import re, subprocess, sys, os, json
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(R, 'index.html'), encoding='utf-8').read()

# ---------- 静态一致性 ----------
guides_blk = src[src.find('/* ================= 参考线'): src.find('/* ================= 焦距取景示意')]
guides = set(re.findall(r"key\s*:\s*'(\w+)'", guides_blk))
sp_blk = src[src.find('/* ================= 场景参数速查'): src.find('/* ================= 检查清单')]
skeys = set(re.findall(r"key\s*:\s*'(\w+)'", sp_blk))
idea_blk = src[src.find('/* ================= 拍摄灵感库'): src.find('/* ================= 构图方案推荐')]
sc_used = re.findall(r"sc:'(\w+)'", idea_blk)
g_used = set(re.findall(r"'(\w+)'", ' '.join(re.findall(r"g:\[([^\]]+)\]", idea_blk))))
print('ideas:', len(sc_used), '| unresolved scene keys:', sorted(set(sc_used) - skeys), '| unresolved guide keys:', sorted(g_used - guides))
csc_blk = src[src.find('var compSchemes'): src.find('var cscCats')]
cg = set(re.findall(r"'(\w+)'", ' '.join(re.findall(r"g:\[([^\]]+)\]", csc_blk))))
print('schemes:', len(re.findall(r"key:'(\w+)', name", csc_blk)), '| unresolved guide keys:', sorted(cg - guides))
mini_blk = src[src.find('var cscMini'): src.find('var compSchemes')]
print('scheme keys without mini svg:', sorted(set(re.findall(r"key:'(\w+)', name", csc_blk)) - set(re.findall(r"^\s+(\w+): '<rect", mini_blk, re.M))))
# 单一来源防脱节：assets 不得再持有根 index.html 的副本（由 CI 构建时复制）
import os as _os
_stale = _os.path.join(R, 'app/src/main/assets/index.html')
if _os.path.exists(_stale):
    print('STALE ASSETS COPY: app/src/main/assets/index.html exists and must not (CI copies from root)')
    sys.exit(1)
_wf = open(_os.path.join(R, '.github/workflows/build-apk.yml'), encoding='utf-8').read()
assert 'cp index.html manifest.json sw.js app/src/main/assets/' in _wf, 'CI sync step missing'
print('assets single-source: OK (CI copies from repo root)')

# ---------- 注入交互测试 ----------
TEST_JS = r'''
try {
  var R = [];
  function T(name, ok, info){ R.push((ok ? 'PASS' : 'FAIL') + ' | ' + name + (info ? ' | ' + info : '')); }
  window.addEventListener('error', function(e){ R.push('JSERR | ' + e.message + ' @' + e.lineno); });
  function clickEl(el){ el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }
  function chip(box, txt){ var f = null; Array.prototype.forEach.call(box.querySelectorAll('.chip'), function(c){ if(c.textContent === txt) f = c; }); return f; }
  function stopsText(){ return [$('simApStop').textContent, $('simShStop').textContent, $('simIsoStop').textContent].join(' / '); }
  function num(t){ var m = /([+\-−]?\d+\.?\d*)EV/.exec(t); return m ? parseFloat(m[1].replace('−','-')) : NaN; }

  /* A-D 曝光三角模拟器 */
  Object.keys(simScenes).forEach(function(k){
    var a = simScenes[k].auto, sc = simScenes[k];
    clickEl(Array.prototype.filter.call($('simSceneChips').children, function(c){ return c.dataset.k === k; })[0]);
    T('sim[' + k + '] scene chip on', Array.prototype.filter.call($('simSceneChips').children, function(c){ return c.classList.contains('on'); })[0].dataset.k === k);
    var ref = $('simRef').textContent;
    T('sim[' + k + '] 参考行文案', ref.indexOf('f/' + a.n + ' · 1/' + a.t + 's · ISO' + a.iso) >= 0, ref.slice(0, 40));
    T('sim[' + k + '] 参考值均有对应档位', !!chip($('simApChips'), 'f/' + a.n) && !!chip($('simShChips'), '1/' + a.t) && !!chip($('simIsoChips'), String(a.iso)));
    T('sim[' + k + '] svg 图层齐全', !!document.getElementById('simAll') && !!document.getElementById('sTrees') && !!document.getElementById('sBokeh') && !!document.getElementById('sMove') && !!document.getElementById('sStreak') && !!document.getElementById('sNoise') && !!document.getElementById('sHL'), 'e0=' + sc.e0);
    /* 打乱 */
    clickEl($('simApChips').children[0]); clickEl($('simShChips').children[6]); clickEl($('simIsoChips').children[0]);
    var pv = $('evVerdict').textContent;
    clickEl(btnSimAuto);
    T('sim[' + k + '] 一键正确曝光→ok', $('evVerdict').classList.contains('ok'), pv.slice(0, 22) + ' => ' + $('evVerdict').textContent);
    T('sim[' + k + '] 三项偏差均为 ±0', /±0/.test($('simApStop').textContent) && /±0/.test($('simShStop').textContent) && /±0/.test($('simIsoStop').textContent), stopsText());
    /* 分参数偏差之和 == 总偏差 */
    var idx = simAp.indexOf(a.n), n2 = simAp[Math.min(simAp.length - 1, idx + 1)];
    clickEl(chip($('simApChips'), 'f/' + n2));
    var expAp = -2 * Math.log(n2 / a.n) / Math.LN2;
    var gotAp = num($('simApStop').textContent);
    var total = Math.abs(num($('evVerdict').textContent));
    var sum = num($('simApStop').textContent) + num($('simShStop').textContent) + num($('simIsoStop').textContent);
    T('sim[' + k + '] 光圈单步偏差准确', Math.abs(gotAp - expAp) < 0.06, 'expect ' + expAp.toFixed(2) + ' got ' + gotAp);
    T('sim[' + k + '] 分项之和≈总偏差', Math.abs(Math.abs(sum) - total) < 0.11, 'sum=' + sum.toFixed(2) + ' total=' + total + ' (' + $('evVerdict').textContent + ')');
    var all = document.getElementById('simAll');
    T('sim[' + k + '] 亮度滤镜已应用', /brightness\(/.test(all.style.filter), all.style.filter);
    clickEl(btnSimAuto);
    var eqBtn = $('simEq').querySelector('.chip');
    if(eqBtn){
      clickEl(eqBtn);
      T('sim[' + k + '] 等效曝光切换后仍正确', $('evVerdict').classList.contains('ok'), eqBtn.textContent + ' => ' + $('evVerdict').textContent);
    } else T('sim[' + k + '] 等效曝光有候选', false, $('simEq').textContent.slice(0, 40));
    clickEl(btnSimAuto);
  });

  /* A2 切场景体验 + 挑战可解性 */
  Object.keys(simScenes).forEach(function(k){
    /* 先把参数打乱到离谱，再切场景：应立即回到参考曝光 */
    clickEl($('simApChips').children[0]); clickEl($('simShChips').children[6]); clickEl($('simIsoChips').children[0]);
    var others = Object.keys(simScenes).filter(function(x){ return x !== simSceneKey; });
    clickEl(Array.prototype.filter.call($('simSceneChips').children, function(c){ return c.dataset.k === others[0]; })[0]);
    T('sim[' + others[0] + '] 切场景后直接回到参考曝光', $('evVerdict').classList.contains('ok') && $('simApChips').querySelector('.on') && $('simShChips').querySelector('.on') && $('simIsoChips').querySelector('.on'), $('evVerdict').textContent);
    /* 连抽 12 次「新挑战」：每一题在当前参数下都不应已经达成 */
    var preDone = 0;
    for(var r = 0; r < 12; r++){ newChallenge(); if(simScenes[simSceneKey].ch[challengeIdx].c(simStops())) preDone++; }
    T('sim[' + others[0] + '] 新挑战不会白送达成', preDone === 0, 'preDone=' + preDone + ' /12');
  });
  var unsolvable = [];
  Object.keys(simScenes).forEach(function(k){
    var sc = simScenes[k], ap0 = sim.ap, sh0 = sim.sh, iso0 = sim.iso;
    simSceneKey = k;
    sc.ch.forEach(function(c, ci){
      var found = false;
      simAp.forEach(function(n){ simSh.forEach(function(t){ simIso.forEach(function(g){
        sim.ap = n; sim.sh = t; sim.iso = g;
        var st = simStops();
        if(!found && Math.abs(st) <= 1 && c.c(st)) found = true;
      }); }); });
      if(!found) unsolvable.push(k + '#' + (ci + 1));
    });
    sim.ap = ap0; sim.sh = sh0; sim.iso = iso0;
  });
  simSceneKey = 'sunny'; simToRef(); renderSimScene(); newChallenge(true); simUpdate();
  T('模拟器：8 道挑战全部有解（档位内可达成）', unsolvable.length === 0, unsolvable.join(','));

  /* E 灵感库 */
  var bad = [];
  ideas.forEach(function(it, i){
    ideaOpen = i; renderIdeas();
    var d = $('ideaList').querySelector('.idea-detail');
    if(!d){ bad.push(i + ':no-detail'); return; }
    var rows = d.querySelectorAll('tr').length, tips = d.querySelectorAll('.comp li').length;
    var labels = Array.prototype.map.call(d.querySelectorAll('th'), function(th){ return th.textContent; }).join(',');
    if(rows !== 5 || tips < 3 || labels !== '参考模式,光圈,快门,ISO,曝光补偿') bad.push(i + ':rows=' + rows + ',tips=' + tips + ',' + labels);
    var link = d.querySelector('.idea-link');
    var prevActive = JSON.stringify(active);
    clickEl(link);
    var gok = allGuides.every(function(g){ return (it.g.indexOf(g.key) >= 0) === !!active[g.key]; });
    if(!gok) bad.push(i + ':guides ' + link.textContent);
    it.g.forEach(function(g){ if(link.textContent.indexOf(guideNamesOf([g])) < 0) bad.push(i + ':name ' + g); });
    if(!document.getElementById('tab-cam').classList.contains('active')) bad.push(i + ':tab-not-switched');
    active = JSON.parse(prevActive);
  });
  ideaOpen = -1; renderIdeas();
  T('灵感库 36 条：参数表+构图建议+应用参考线+跳转取景', bad.length === 0, bad.join('; '));
  T('灵感库已无旧元素', !$('btnPractice') && !$('jTotal') && !$('journalList'));
  var catsBad = ideas.filter(function(it){ return ideaCats.indexOf(it.c) < 0; }).length;
  ideaCats.forEach(function(c){ ideaCat = c; renderIdeas(); var n = $('ideaList').querySelectorAll('.idea').length; if(c !== '全部' && n !== ideas.filter(function(x){ return x.c === c; }).length) catsBad++; });
  ideaCat = '全部'; renderIdeas();
  T('灵感库分类筛选数量正确', catsBad === 0, 'bad=' + catsBad);

  /* F 构图方案 */
  var n0 = 0; cscCats.forEach(function(c){ cscCat = c; renderCsc(); var n = $('cscList').querySelectorAll('.csc-card').length; if(!n) n0++; });
  T('构图方案：6 个分类均有卡片', n0 === 0);
  cscCat = '全部'; renderCsc();
  var cards = $('cscList').querySelectorAll('.csc-card');
  T('构图方案：全部=8 张', cards.length === 8, 'n=' + cards.length);
  var undef = Array.prototype.filter.call(cards, function(cd){ return /undefined/.test(cd.innerHTML) || !cd.querySelector('svg'); }).length;
  T('构图方案：卡片含示意图且无 undefined', undef === 0, 'bad=' + undef);
  var sbad = [];
  compSchemes.forEach(function(s){
    var b = Array.prototype.filter.call($('cscList').querySelectorAll('.idea-link'), function(x){ return x.dataset.k === s.key; })[0];
    clickEl(b);
    if(!allGuides.every(function(g){ return (s.g.indexOf(g.key) >= 0) === !!active[g.key]; })) sbad.push(s.key);
    if(s.suits.some(function(c){ return cscCats.indexOf(c) < 0; })) sbad.push(s.key + ':suits');
  });
  T('构图方案：8 张卡应用参考线正确', sbad.length === 0, sbad.join(','));

  /* G 安全快门 */
  var ssBad = [];
  [[16, 24, 30, 3, 4], [24, 36, 60, 5, 8], [35, 53, 60, 7, 8], [50, 75, 125, 9, 15]].forEach(function(r){
    clickEl(chip($('ssFL'), r[0] + 'mm'));
    var o1 = $('ssOut').textContent;
    if(o1.indexOf('1/' + r[1] + 's') < 0 || o1.indexOf('≥1/' + r[2] + 's') < 0) ssBad.push('off ' + r[0] + ': ' + o1);
    clickEl(chip($('ssVr'), '开 VR（约慢 3 档）'));
    var o2 = $('ssOut').textContent;
    if(o2.indexOf('1/' + r[3] + 's') < 0 || o2.indexOf('≥1/' + r[4] + 's') < 0) ssBad.push('on ' + r[0] + ': ' + o2);
    clickEl(chip($('ssVr'), '手持（关 VR）'));
    if(saved.ssF !== r[0]) ssBad.push('persist ' + r[0]);
  });
  T('安全快门：4 焦段×VR 开关计算+持久化', ssBad.length === 0, ssBad.join('; '));

  /* G2 景深计算器：35mm 定焦可用 f/1.4，套机焦段禁用；切焦段自动收拢光圈 */
  var dofBad = [];
  [[16, true, 'f/3.5'], [24, true, 'f/5.6'], [35, false, null], [50, true, 'f/8']].forEach(function(r){
    clickEl(chip($('dofFL'), r[0] + 'mm'));
    var b14 = chip($('dofAP'), 'f/1.4');
    if(!!b14.disabled !== r[1]) dofBad.push(r[0] + 'mm f/1.4 disabled=' + b14.disabled);
    if(r[2] && $('dofOut').textContent.indexOf(r[2]) < 0) dofBad.push(r[0] + 'mm 未收拢到 ' + r[2] + '：' + $('dofOut').textContent.slice(0, 40));
  });
  clickEl(chip($('dofFL'), '35mm'));
  clickEl(chip($('dofAP'), 'f/1.4'));
  T('景深：35mm 用 f/1.4，套机焦段禁用并收拢', dofBad.length === 0 && /35mm · f\/1\.4/.test($('dofOut').textContent), dofBad.join('; ') + ' | ' + $('dofOut').textContent.slice(0, 30));
  var H = dofCalc(35, 1.4, 2).H;
  T('景深：35mm f/1.4 超焦距数值合理', H > 43 && H < 44, 'H=' + H.toFixed(2) + 'm');
  clickEl(chip($('dofFL'), '16mm'));
  clickEl(chip($('dofAP'), 'f/8'));
  clickEl(chip($('dofFL'), '35mm'));

  /* H2 摄像头切换按钮（v4.3 用户改动） */
  T('摄像头：切换按钮存在且默认隐藏', !!$('btnLens') && $('btnLens').style.display === 'none');

  /* H EV 表：解析参数反算 EV100 校验 */
  var evBad = [];
  evRows.forEach(function(r){
    var m = /f\/([\d.]+) · 1\/(\d+)s · ISO(\d+)/.exec(r.ex);
    var ev = 2 * Math.log(parseFloat(m[1])) / Math.LN2 + Math.log(parseInt(m[2], 10)) / Math.LN2 - Math.log(parseInt(m[3], 10) / 100) / Math.LN2;
    if(Math.abs(ev - parseFloat(r.ev)) > 0.25) evBad.push('EV' + r.ev + '(' + r.light + ') 实算 ' + ev.toFixed(2));
  });
  T('EV 速查表：10 行参数反算与 EV 标注一致', evBad.length === 0, evBad.join('; '));
  T('EV 速查表渲染行数', $('evTable').querySelectorAll('tr').length === evRows.length + 2, 'rows=' + $('evTable').querySelectorAll('tr').length);

  /* I 课程完成（不再依赖日志） */
  var lb = document.querySelector('#lessonList .lesson button') || document.querySelector('.lesson button');
  if(lb){ clickEl(lb); T('课程完成按钮可用', /已完成/.test(lb.textContent), lb.textContent); }

  /* J 融合：影调曲线库（1dlut-z30-filters 数据） */
  T('影调库：40 套预设齐全', tonePresets.length === 40, 'count=' + tonePresets.length);
  var toneBad = [];
  tonePresets.forEach(function(p){
    if(!p.id || !p.name || !p.cam || !p.spec || !p.cat) toneBad.push(p.id || '?');
    if(toneCats.indexOf(p.cat) < 0) toneBad.push('cat:' + p.id);
  });
  T('影调库：字段与分类完整', toneBad.length === 0, toneBad.join(','));
  var curveBad = [];
  [['soft-portrait',[0.095753,0.189215,0.290341,0.500438,0.694565,0.911998]],
   ['hard-street',[0,0.090429,0.210336,0.499336,0.774496,0.996705]],
   ['cinema-dark',[0,0.076111,0.178374,0.42598,0.676026,0.966371]],
   ['neutral',[0,0.12549,0.25098,0.501961,0.752941,1]]].forEach(function(r){
    var p = tonePresets.filter(function(x){return x.id===r[0];})[0];
    var y = toneCurve(p.spec), idx=[0,32,64,128,192,255];
    r[1].forEach(function(v,i){ if(Math.abs(y[idx[i]]-v) > 0.00001) curveBad.push(r[0]+'@'+idx[i]); });
    for(var j=1;j<256;j++) if(y[j]+1e-9 < y[j-1]) curveBad.push(r[0]+':nonmono@'+j);
  });
  T('影调库：曲线与上游公式逐点一致且单调', curveBad.length === 0, curveBad.join(','));
  var tb = toneBytes(tonePresets[0].spec);
  T('影调库：256 点量化字节', tb.length===256 && tb[0]>=0 && tb[255]<=255 && tb[0]<=tb[255]);
  var allCards = $('toneList').querySelectorAll('.tone-card').length;
  clickEl(chip($('toneCats'), '人像'));
  var portraitCards = $('toneList').querySelectorAll('.tone-card').length;
  T('影调库：分类筛选生效', allCards===40 && portraitCards>0 && portraitCards<40, allCards+'→'+portraitCards);
  clickEl(chip($('toneCats'), '全部'));
  clickEl($('toneList').querySelectorAll('.tone-card')[1]);
  T('影调库：点卡片切换详情', $('toneDetail').textContent.indexOf(tonePresets[1].name)>=0 && !!$('toneDetail').querySelector('.tone-curve'));
  var sl = $('toneSlots').querySelector('select[data-slot="C1"]');
  sl.value = 'cinema-dark'; sl.dispatchEvent(new Event('change', {bubbles:true}));
  var st = JSON.parse(localStorage.getItem('z30tool-v3') || '{}');
  T('影调库：C1–C9 槽位规划持久化', !!(st.tone && st.tone.slots.C1 === 'cinema-dark'), JSON.stringify(st.tone && st.tone.slots));
  T('影调库：槽位共 9 行', $('toneSlots').querySelectorAll('select').length === 9);

  /* K 融合：ZENCHE 联机助手与监看 */
  $('ptpCamIp').value = '192.168.1.1'; $('ptpDevIp').value = '192.168.1.20';
  clickEl($('ptpGen'));
  var cmd = $('ptpCmds').textContent;
  T('联机助手：PTP/IP 与收件命令生成', cmd.indexOf('tcp://192.168.1.1:15740')>=0 && cmd.indexOf('ftp://192.168.1.20:2121')>=0 && cmd.indexOf('http://192.168.1.20:8080/upload/')>=0, cmd.slice(0,50));
  var extUrl = null, oldBridge = window.Z30Bridge;
  window.Z30Bridge = { openExternal: function(u){ extUrl = u; } };
  clickEl(document.querySelector('[data-ext]'));
  T('联机助手：外链走系统浏览器桥', extUrl && extUrl.indexOf('1dlut-z30-filters')>0, String(extUrl));
  window.Z30Bridge = oldBridge;
  T('监看：5 种工具按钮齐全', $('monChips').querySelectorAll('.chip').length === 5);
  var mon0 = monIsOn();
  clickEl($('monChips').querySelector('.chip'));
  T('监看：开关切换生效', monIsOn() !== mon0, 'on=' + monIsOn());
  clickEl($('monChips').querySelector('.chip'));
  var fc = monFalseColor(0.5);
  T('监看：假色映射返回 RGB', fc.length===3 && fc.every(function(v){return typeof v === 'number';}), fc.join(','));
  T('监看：画布存在', !!$('monCanvas') && !!$('scopeCanvas'));

  /* K2 监看回归（v1.5 修复）：叠层 contain 对齐 + RGB 波形非水平 */
  var monSaved = JSON.parse(JSON.stringify(monState));
  monState = { hist:false, wave:true, peak:true, zebra:false, falseC:false };
  renderMonChips();
  var tCv = document.createElement('canvas'); tCv.width = 320; tCv.height = 180; /* 16:9 左暗右亮 */
  var tCx = tCv.getContext('2d');
  var tG = tCx.createLinearGradient(0,0,320,0);
  tG.addColorStop(0,'#141414'); tG.addColorStop(.5,'#a0a0a0'); tG.addColorStop(.55,'#d04040'); tG.addColorStop(1,'#f5f5f5');
  tCx.fillStyle = tG; tCx.fillRect(0,0,320,180);
  tCx.fillStyle = '#ffffff'; tCx.fillRect(150, 55, 20, 70);   /* 中央硬边白块：触发峰值对焦 */
  var pEl = $('photo');
  var k2Done = false;                        /* K2 完成标记：后续会改动 photo.src 的测试须等它结束 */
  pEl.src = tCv.toDataURL('image/png');
  function monRegWait(){
    if(!(pEl.complete && pEl.naturalWidth)){ setTimeout(monRegWait, 40); return; }
    try {
      $('stage').classList.add('has-photo');
      /* 本段异步完成时，前面同步执行的模式段已改掉共享的监看状态；此处显式重建自身前置状态 */
      monState = { hist:false, wave:true, peak:true, zebra:false, falseC:false };
      monIdle = 0;
      monRunning = true; monLast = 0; monLoop(600);
      T('监看回归：采样缓冲随画面比例变形（16:9→160×90）', monSamp.width === 160 && monSamp.height === 90, monSamp.width + '×' + monSamp.height);
      /* stage 默认 3:2，内容 16:9 → 左右 letterbox：边缘叠层应为透明，画面区应有峰值内容 */
      var mctx2 = $('monCanvas').getContext('2d');
      var mcd = mctx2.getImageData(0, 0, $('monCanvas').width, $('monCanvas').height);
      var aL = 0, aC = 0, cy2 = Math.round(mcd.height/2);
      for(var lx = 0; lx < 5; lx++) aL = Math.max(aL, mcd.data[(cy2*mcd.width + lx)*4 + 3]);
      for(var cx3 = Math.round(mcd.width*0.42); cx3 <= Math.round(mcd.width*0.58); cx3++)
        for(var cy3 = -10; cy3 <= 10; cy3++)
          aC = Math.max(aC, mcd.data[((cy2+cy3)*mcd.width + cx3)*4 + 3]);
      T('监看回归：叠层 contain 对齐（letterbox 透明、画面区有内容）', aL === 0 && aC > 0, 'edgeα=' + aL + ' centerα=' + aC);
      /* RGB 波形轨迹随画面亮度起伏：左半波形应低于右半（y 值更大） */
      var sd = $('scopeCanvas').getContext('2d').getImageData(0, 0, 320, 96);
      function yMean(x0, x1){
        var sy = 0, c = 0;
        for(var xx = x0; xx < x1; xx++) for(var yy = 0; yy < 96; yy++){
          var o2 = (yy*320 + xx)*4;
          if((sd.data[o2] + sd.data[o2+1] + sd.data[o2+2]) / 3 > 40){ sy += yy; c++; }
        }
        return c ? sy/c : -1;
      }
      var yl = yMean(4, 80), yr = yMean(240, 316);
      T('监看回归：RGB 波形随画面亮度起伏（非水平直线）', yl > 0 && yr > 0 && (yl - yr) > 6, 'yLeft=' + yl.toFixed(1) + ' yRight=' + yr.toFixed(1));
      /* 还原 */
      $('stage').classList.remove('has-photo'); pEl.removeAttribute('src');
      monState = monSaved; renderMonChips(); monStart();
      var pre2 = $('__r');
      if(pre2){
        var rows = R.slice(1), f2 = rows.filter(function(x){ return /^(FAIL|JSERR)/.test(x); });
        pre2.textContent = 'SUMMARY | total=' + (rows.length + 1) + ' fails=' + f2.length + '\n' + rows.join('\n');
      }
    } catch(e){ R.push('JSERR | 监看回归 | ' + e.message); }
    k2Done = true;
    /* 无论成败都刷新汇总：否则异步段推入的 FAIL/JSERR 不会出现在最终输出里 */
    var preK = $('__r');
    if(preK){
      var rowsK = R.slice(1), fK = rowsK.filter(function(x){ return /^(FAIL|JSERR)/.test(x); });
      preK.textContent = 'SUMMARY | total=' + (rowsK.length + 1) + ' fails=' + fK.length + '\n' + rowsK.join('\n');
    }
  }
  setTimeout(monRegWait, 40);

  /* L 拍摄模式（自由 / 会议 / 风景） */
  T('模式：三个模式 chips', $('modeChips').querySelectorAll('.chip').length === 3);
  function clickMode(k){ clickEl(Array.prototype.filter.call($('modeChips').children, function(c){ return c.dataset.key === k; })[0]); }
  var opSaved2 = +$('opacity').value;
  clickMode('meeting');
  T('模式：会议徽章显示', $('modeBadge').style.display === 'block' && $('modeBadge').textContent === '会议');
  T('模式：会议指南含三段建议', $('modeGuide').style.display === 'block'
    && $('modeGuide').textContent.indexOf('主体放置') >= 0
    && $('modeGuide').textContent.indexOf('留白') >= 0
    && $('modeGuide').textContent.indexOf('背景处理') >= 0);
  T('模式：会议参考线独占（九宫格+上三分）', active.thirds === true && active.portrait === true && active.golden === false && active.landscape === false);
  T('模式：会议低干扰（浓度45+监看全关）', +$('opacity').value === 45 && !monIsOn(), 'op=' + $('opacity').value + ' mon=' + monIsOn());
  T('模式：会议裁切框关闭', currentCrop === 'none');
  T('模式：会议场景联动', currentScene === 'mtg');
  T('模式：会议参数条切换', $('cpbScene').textContent.indexOf('正式会议') >= 0);
  T('模式：会议九宫格图示存在', $('modeGuide').querySelectorAll('svg').length >= 1);
  clickMode('landscape');
  T('模式：风景参考线（九宫格+下三分地平线）', active.thirds === true && active.landscape === true && active.portrait === false);
  T('模式：风景场景与参数条', currentScene === 'lsm' && $('cpbScene').textContent.indexOf('日常风景') >= 0);
  T('模式：风景徽章', $('modeBadge').textContent === '风景');
  T('模式：风景浓度 70', +$('opacity').value === 70);
  var lsChip = Array.prototype.filter.call($('modeChips').children, function(c){ return c.dataset.key === 'landscape'; })[0];
  var freeChip = Array.prototype.filter.call($('modeChips').children, function(c){ return c.dataset.key === 'free'; })[0];
  T('模式：chips 高亮与当前模式一致', lsChip.classList.contains('on') && !freeChip.classList.contains('on'));
  T('模式：参数条无「ISO ISO」重复', $('cpbScene').textContent.indexOf('ISO ISO') < 0, $('cpbScene').textContent.slice(0, 80));
  clickMode('free');
  T('模式：自由模式收起指南与徽章', $('modeGuide').style.display === 'none' && $('modeBadge').style.display === 'none');
  T('模式：自由模式恢复浓度', +$('opacity').value === opSaved2, opSaved2 + '→' + $('opacity').value);
  var stM = JSON.parse(localStorage.getItem('z30tool-v3') || '{}');
  T('模式：持久化 mode=free', stM.mode === 'free');
  clickMode('meeting');
  var stM2 = JSON.parse(localStorage.getItem('z30tool-v3') || '{}');
  T('模式：持久化 mode=meeting 与 preOp', stM2.mode === 'meeting' && stM2.preOp === opSaved2, JSON.stringify({m: stM2.mode, p: stM2.preOp}));
  clickMode('free');

  /* M 稳定性回归：摄像头生命周期 / 照片载入失败 / 输入清空 */
  function fakeStream(){
    return { getTracks: function(){ return [{ stop: function(){} }]; },
             getVideoTracks: function(){ return [{ stop: function(){}, getCapabilities: function(){ return {}; }, getSettings: function(){ return {}; }, applyConstraints: function(){ return Promise.resolve(); } }]; } };
  }
  /* M1 stopCamera 全量清理（流、残影、状态类、按钮文字、监看画布） */
  stream = fakeStream();
  var srcSets = [];
  Object.defineProperty(cam, 'srcObject', { configurable: true, get: function(){ return null; }, set: function(v){ srcSets.push(v); } });
  stage.classList.add('has-media');
  $('monCanvas').getContext('2d').fillRect(0, 0, $('monCanvas').width, $('monCanvas').height);
  stopCamera();
  T('稳定：stopCamera 关流并清残影', stream === null && srcSets.length === 1 && srcSets[0] === null);
  T('稳定：stopCamera 回到空态并复位按钮', !stage.classList.contains('has-media') && $('btnCam').textContent === '开启摄像头');
  var monClr = $('monCanvas').getContext('2d').getImageData(0, 0, $('monCanvas').width, $('monCanvas').height).data;
  var monLeft = 0;
  for(var mi = 3; mi < monClr.length; mi += 4) if(monClr[mi] !== 0) monLeft++;
  T('稳定：stopCamera 清监看叠层', monLeft === 0, 'px=' + monLeft);
  /* M2 btnCam 开关切换 */
  stream = fakeStream();
  clickEl($('btnCam'));
  T('稳定：btnCam 开启状态下点击即关闭', stream === null && note.textContent.indexOf('已关闭') >= 0, note.textContent.slice(0, 40));
  /* M3 离开取景 Tab 自动关摄像头 */
  stream = fakeStream();
  var learnBtn = Array.prototype.filter.call(document.querySelectorAll('.tabbar button'), function(b){ return b.dataset.tab === 'tab-learn'; })[0];
  clickEl(learnBtn);
  T('稳定：切出取景页自动关摄像头', stream === null && note.textContent.indexOf('自动关闭') >= 0);
  gotoTab('tab-cam');
  setNote('');
  T('稳定：回到取景页 Tab 正常', document.getElementById('tab-cam').classList.contains('active'));
  /* M4 非图片文件选择被拦截（同步路径） */
  try {
    var dt = new DataTransfer();
    dt.items.add(new File(['x'], 'a.txt', { type: 'text/plain' }));
    $('fileInput').files = dt.files;
    $('fileInput').dispatchEvent(new Event('change', { bubbles: true }));
    T('稳定：非图片文件被拦截并提示', note.textContent.indexOf('不是图片') >= 0 && !stage.classList.contains('has-media'), note.textContent.slice(0, 40));
  } catch(e){ R.push('JSERR | 稳定：非图片拦截 | ' + e.message); }
  setNote('');
  /* M5 选择照片后 input 值已清空 */
  T('稳定：选择后 input 值已清空', $('fileInput').value === '', 'val="' + $('fileInput').value + '"');
  /* M6 水平仪权限请求带 catch 兜底（静态检查） */
  T('稳定：水平仪权限请求有异常兜底', /requestPermission\(\)\.then[\s\S]{0,200}?\.catch/.test(document.documentElement.innerHTML));

  /* M7 损坏图片走真实 change 流程：解码失败后回退空态并提示（异步；须等 K2 结束，否则会替换它正在等待的 photo.src） */
  try {
    var m7WaitK = 0;
    function m7Start(){
      if(!k2Done && m7WaitK < 150){ m7WaitK++; setTimeout(m7Start, 40); return; }
      if(!k2Done){ R.push('FAIL | 稳定：等待 K2 超时，损坏照片测试未执行 | waits=' + m7WaitK); m7Report(); return; }
      var dtBad = new DataTransfer();
      dtBad.items.add(new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00])], 'bad.png', { type: 'image/png' }));
      $('fileInput').files = dtBad.files;
      $('fileInput').dispatchEvent(new Event('change', { bubbles: true }));
      var mTries = 0;
      (function mBadWait(){
        if(stage.classList.contains('has-photo') && mTries < 100){ mTries++; setTimeout(mBadWait, 40); return; }
        T('稳定：损坏照片解码失败回退空态并提示', !stage.classList.contains('has-media') && !stage.classList.contains('has-photo')
          && note.textContent.indexOf('无法解码') >= 0, note.textContent.slice(0, 40) + ' tries=' + mTries);
        setNote('');
        m7Report();
      })();
    }
    function m7Report(){
      var preR = $('__r');
      if(preR){
        var rowsR = R.slice(1), fR = rowsR.filter(function(x){ return /^(FAIL|JSERR)/.test(x); });
        preR.textContent = 'SUMMARY | total=' + (rowsR.length + 1) + ' fails=' + fR.length + '\n' + rowsR.join('\n');
      }
    }
    setTimeout(m7Start, 40);
  } catch(e){ R.push('JSERR | 稳定：损坏照片回退 | ' + e.message); }

  /* M8 监看开着但无画面源：空转约 3 秒（25 个采样周期）后循环自停且不再续帧，monStart 可重新唤醒
     无头环境 rAF 不触发，故同步推进 monLoop 模拟帧 */
  try {
    var monSaved3 = monState;
    monState = { hist:false, wave:true, peak:false, zebra:false, falseC:false };
    renderMonChips();
    monRunning = true; monLast = 0; monIdle = 0;
    var m8Frames = 0, m8Ts = 0;
    while(monRunning && m8Frames < 60){ m8Frames++; m8Ts += 120; monLoop(m8Ts); }
    var m8Stopped = !monRunning && m8Frames === 26;
    monStart();                                /* 唤醒后应重新在跑 */
    var m8Woke = monRunning;
    monRunning = false;                        /* 收尾：停循环、还原监看状态 */
    monState = monSaved3; renderMonChips(); monStart();
    T('稳定：监看无源时空转 25 个周期后自停', m8Stopped, 'frames=' + m8Frames + ' running=' + monRunning);
    T('稳定：自停后 monStart 可唤醒', m8Woke);
  } catch(e){ R.push('JSERR | 稳定：监听空转自停 | ' + e.message); }

  var fails = R.filter(function(x){ return /^(FAIL|JSERR)/.test(x); });
  R.unshift('SUMMARY | total=' + R.length + ' fails=' + fails.length);
  var pre = document.createElement('pre'); pre.id = '__r'; pre.textContent = R.join('\n'); document.body.appendChild(pre);
} catch(e) {
  var pre = document.createElement('pre'); pre.id = '__r'; pre.textContent = 'HARNESS-ERROR | ' + e.message + '\n' + e.stack; document.body.appendChild(pre);
}
'''
marker = '})();\n</script>\n</body>'
assert src.count(marker) == 1, 'IIFE tail marker not found'
test_html = src.replace(marker, TEST_JS + '\n' + marker)
tp = os.path.join(R, '_test.html')
open(tp, 'w', encoding='utf-8').write(test_html)

edge = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
out = subprocess.run([edge, '--headless=new', '--disable-gpu', '--no-first-run', '--virtual-time-budget=6000',
                      '--window-size=420,900', '--dump-dom', 'http://127.0.0.1:8391/_test.html'],
                     capture_output=True, timeout=90)
html = out.stdout.decode('utf-8', 'replace')
m = re.search(r'<pre id="__r">(.*?)</pre>', html, re.S)
print('==== TEST RESULTS ====')
print(m.group(1) if m else 'NO RESULT BLOCK; dom len=%d; stderr=%s' % (len(html), out.stderr.decode('utf-8','replace')[-600:]))

# 异步段完整性校验：汇总数字可能掩盖未执行的异步测试（汇总在其完成前已写出）
# 此处核对关键行确实存在，缺失即判定失败并以非零码退出
text = m.group(1) if m else ''
REQUIRED = [
  '监看回归：采样缓冲随画面比例变形',
  '监看回归：叠层 contain 对齐',
  '监看回归：RGB 波形随画面亮度起伏',
  '稳定：损坏照片解码失败回退空态并提示',
]
missing = [x for x in REQUIRED if x not in text]
if not text.startswith('SUMMARY') or missing:
    print('HARNESS-INCOMPLETE | 异步测试行缺失或汇总未刷新 | ' + '; '.join(missing))
    sys.exit(1)
if not re.search(r'^SUMMARY \| total=\d+ fails=0\r?$', text, re.M):
    sys.exit(1)
sys.exit(0)
