/* 方拓 · 数学战力（原生 JS，无依赖）
 *
 * 战力是把「做过的题」折成一个 0–1000 的数，公式只存在这一个文件里，
 * 看板、题库首页、知识点页、战力卡都调它，谁也不许自己再算一遍。
 *
 *   题满分 = w 难度（基础 1 / 中档 2 / 压轴 4）× c 证据强度（填空 1.0 / 自评 0.7）
 *   题得分 = 题满分 × q 完成质量 × d 新鲜度
 *   q：首次做对 1 · 错后重做通过 0.85 · 还错着 0 · 没做 0
 *   d：60 天内 1 · 60 到 180 天 0.9 · 180 天以上 0.8
 *   战力 = Σ题得分 ÷ Σ题满分 × 1000
 *
 * 分母是全部 88 道，没做过的一分不给，所以这个数说的是「已经证明过多少」，
 * 不需要任何估算。做得少的人分低，这是有意的。
 *
 * 每题的 w / c / 归属和段位门槛都在 assets/power-table.js 里，由 gen_math.py
 * 从 data/questions/*.json 实算生成。**前端不许硬编码满分权重**，
 * 补客观空、加题之后重跑生成脚本，所有分值自动跟着变。
 *
 * 存储（都在读者本机，不上报）：
 *   ft_math_log    { "<qid>": {t, n, f, ok, t0, ts, p:[]} }  逐题作答，战力的唯一输入
 *   ft_math_power  [ {d:"2026-08-21", p:638} ]               一天一条，留 90 条
 *   ft_progress    老键，继续写，/math/ 与 /kanban/ 的旧读取不动
 */
(function () {
  'use strict';

  var LOG = 'ft_math_log', HIST = 'ft_math_power';
  var DAY = 86400000;

  function read(k, empty) {
    try { return JSON.parse(localStorage.getItem(k) || empty); } catch (e) { return JSON.parse(empty); }
  }
  function write(k, v) {
    try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {}
  }
  function table() { return window.__ftPowerTable || null; }

  // —— 老用户迁移：ft_progress 只有两个 0/1 位图，没有时间也没有首次对错 ——
  // 迁过来的条目标 g:1，按 q=0.85、d=0.9 折算，既不当成首次做对，也不清零。
  function migrate(log) {
    var prog;
    try { prog = JSON.parse(localStorage.getItem('ft_progress') || '{}'); } catch (e) { return log; }
    var moved = 0;
    Object.keys(prog).forEach(function (topic) {
      var t = prog[topic] || {};
      Object.keys(t.done || {}).forEach(function (id) {
        if (log[id]) { return; }
        log[id] = { t: topic, n: 1, f: 0, ok: t.correct && t.correct[id] ? 1 : 0, t0: 0, ts: 0, p: [], g: 1 };
        moved++;
      });
    });
    if (moved) { write(LOG, log); }
    return log;
  }

  function log() {
    var l = read(LOG, '{}');
    if (!Object.keys(l).length) { l = migrate(l); }
    return l;
  }

  // —— 记一次作答，math-practice.js 判完就调 ——
  function record(id, topic, correct) {
    var l = read(LOG, '{}'), now = Date.now();
    var r = l[id];
    if (!r) {
      r = l[id] = { t: topic, n: 0, f: correct ? 1 : 0, ok: 0, t0: now, ts: now, p: [] };
    }
    if (r.g) { delete r.g; r.t0 = r.t0 || now; }   // 迁移来的条目，这次起按真实记录走
    r.n++;
    r.ts = now;
    r.ok = correct ? 1 : 0;
    if (correct && r.n > 1) { r.p.push(now); }     // 错过又做对，记一次重做通过
    write(LOG, l);
    return l;
  }

  function decay(ts, legacy) {
    if (legacy) { return 0.9; }
    if (!ts) { return 0.9; }
    var age = (Date.now() - ts) / DAY;
    if (age <= 60) { return 1; }
    if (age <= 180) { return 0.9; }
    return 0.8;
  }

  function quality(r) {
    if (!r || !r.n || !r.ok) { return 0; }
    return r.f ? 1 : 0.85;
  }

  // —— 主计算 ——
  function compute() {
    var tb = table();
    if (!tb) { return null; }
    var l = log();
    var maxSum = 0, sum = 0, tested = 0;
    var mods = {}, first = 0, again = 0, wrong = 0;

    Object.keys(tb.q).forEach(function (id) {
      var e = tb.q[id];                       // [w, c, topic, module]
      var full = e[0] * e[1], mod = e[3];
      var m = mods[mod] || (mods[mod] = { max: 0, sum: 0, n: 0, tested: 0 });
      maxSum += full; m.max += full; m.n++;

      var r = l[id];
      if (r && r.n) {
        tested++; m.tested++;
        if (r.ok) { r.f ? first++ : again++; } else { wrong++; }
      }
      var q = quality(r);
      if (!q) { return; }
      var got = full * q * decay(r.ts, r.g);
      sum += got; m.sum += got;
    });

    var score = maxSum ? Math.round(sum / maxSum * 1000) : 0;
    var enough = tested >= tb.min;
    var byModule = Object.keys(mods).map(function (name) {
      var m = mods[name];
      return { name: name, n: m.n, tested: m.tested,
               score: m.max ? Math.round(m.sum / m.max * 1000) : 0 };
    });

    return {
      score: score, enough: enough, tested: tested, total: Object.keys(tb.q).length,
      need: Math.max(0, tb.min - tested),
      rank: rankOf(score, enough), next: nextRank(score),
      byModule: byModule,
      breakdown: { first: first, again: again, wrong: wrong,
                   untouched: Object.keys(tb.q).length - tested },
      perPoint: maxSum / 1000
    };
  }

  function rankOf(score, enough) {
    var tb = table();
    if (!tb || !enough) { return { name: '还在测', at: 0 }; }
    var hit = tb.ranks[0];
    tb.ranks.forEach(function (r) { if (score >= r[0]) { hit = r; } });
    return { name: hit[1], at: hit[0] };
  }

  function nextRank(score) {
    var tb = table();
    if (!tb) { return null; }
    for (var i = 0; i < tb.ranks.length; i++) {
      if (score < tb.ranks[i][0]) { return { name: tb.ranks[i][1], at: tb.ranks[i][0], gap: tb.ranks[i][0] - score }; }
    }
    return null;
  }

  // —— 单题分值：题卡上「做对 +N 战力」那一行 ——
  function worth(id) {
    var tb = table();
    if (!tb || !tb.q[id]) { return 0; }
    var e = tb.q[id];
    return Math.round(e[0] * e[1] / tb.max * 1000);
  }

  // —— 成长曲线：一天一条，同日覆盖，留 90 条 ——
  function snapshot(score) {
    var h = read(HIST, '[]');
    if (!(h instanceof Array)) { h = []; }
    var d = new Date(), day = d.getFullYear() + '-' +
      ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
    if (h.length && h[h.length - 1].d === day) { h[h.length - 1].p = score; }
    else { h.push({ d: day, p: score }); }
    if (h.length > 90) { h = h.slice(h.length - 90); }
    write(HIST, h);
    return h;
  }

  function history() {
    var h = read(HIST, '[]');
    return h instanceof Array ? h : [];
  }

  window.__ftPower = {
    compute: compute, record: record, worth: worth,
    snapshot: snapshot, history: history, log: log
  };
})();
