/* 方拓工作室 · 英语朗读模块（全文朗读 / 生词朗读 / 例句朗读）
 *
 * 为什么要有它：英语精读和范文这几篇是「拿来就练」的材料，但纯文字缺了发音这一环——
 * 学生看得懂 showed up，不知道怎么念；生词抄在本子上，读音全靠猜。中考里听力 25 分 +
 * 人机对话 10 分，占 35/150，练材料却一个音都没有，说不过去。
 *
 * 三个入口，对应三种练法：
 *   全文朗读 —— 逐句播放整篇短文，当前句高亮并自动滚动，跟得上就是精听
 *   生词朗读 —— 点生词直接读；「连读全部」把整组生词过一遍，代替抄十遍
 *   例句朗读 —— 点正文里任意一句单独读；生词切到「单词+例句」模式时，会自动
 *               从上方原文里找出含这个词的那句一起读（词要放回句子里才记得住）
 *   逐句跟读 —— 读完一句留出等长的空档让学生复述，练人机对话的口语部分
 *
 * —— 微信浏览器兼容（这是本模块最主要的复杂度来源）——
 * 两个内核表现完全不同，所以做了双引擎 + 运行时探测：
 *   iOS 微信（WKWebView）/ Safari / 桌面 Chrome：Web Speech API 可用，离线、免请求，
 *     作为首选引擎。
 *   安卓微信（X5 / XWeb 内核）：window.speechSynthesis 对象存在，但 getVoices() 恒为空、
 *     speak() 静默失败——只做特性检测会误判成「支持」，然后点了没声音。所以这里既按 UA
 *     预判（安卓微信/安卓 WebView 直接走音频引擎），又加了运行时探测：调用 speak() 后
 *     1.6 秒内没触发 onstart 就判定引擎不可用，当场切到音频引擎重放同一句，
 *     并把结论记进 sessionStorage，同一次会话不再重复试错。
 *   两个引擎都失败时，控件上给出「用右上角 ··· 在浏览器打开」的提示，而不是静默失灵。
 *
 * 音频引擎的声音来自有道词典的公开发音接口（见下方 AUDIO_SRC）。选它的原因：国内可直连、
 * 免鉴权、<audio> 直接播不需要 CORS、单词和整句都能读。代价是这属于第三方未公开接口，
 * 可能限流或改动——它只在 Web Speech 不可用时才会被用到（主要是安卓微信），一旦失效，
 * 换成自建的 Cloudflare Worker 转发只需要改 AUDIO_SRC 这一个函数，见 README 对应小节。
 *
 * 页面接入方式（只加属性，不写脚本）：
 *   <div data-tts="passage">…英文原文，每段一个 <p>…</div>
 *   <div data-tts="vocab">…生词注释框，词用 <b> 包着…</div>
 *   末尾引一次 <script src="../assets/tts.js" defer></script>
 * 控件、朗读条、句子拆分全部由本文件生成，正文 HTML 不用改结构。
 * 语速和口音选择记在 localStorage，跨文章保持。
 *
 * 埋点：点播放上报 tts_play（label = passage / vocab / sentence），用来判断这个模块
 * 值不值得继续往其他学科铺。新增事件要同步进 scripts/collect_stats.py 的 KNOWN。
 */
(function () {
  var passages = document.querySelectorAll('[data-tts="passage"]');
  var vocabs = document.querySelectorAll('[data-tts="vocab"]');
  if (!passages.length && !vocabs.length) return;

  // —— 配置 ——
  var ACCENTS = {
    us: { label: '美音', lang: 'en-US', re: /^en[-_]US/i, yd: 2 },
    uk: { label: '英音', lang: 'en-GB', re: /^en[-_]GB/i, yd: 1 }
  };
  var RATES = [0.75, 1, 1.25];
  var MAX_CHARS = 150;   // 音频引擎单次请求的最大字符数，超了按词边界切开
  var PROBE_MS = 1600;   // Web Speech 探测窗口：这么久没开口就判定引擎不可用

  // 兜底音源：给一段英文，返回可直接喂给 <audio> 的 mp3 地址。
  // 要换自建服务只改这一处（README「英语朗读模块」一节有 Worker 示例）。
  function AUDIO_SRC(text, accent) {
    return 'https://dict.youdao.com/dictvoice?audio=' + encodeURIComponent(text) +
           '&type=' + ACCENTS[accent].yd;
  }

  // —— 小工具 ——
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function ssGet(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function ssSet(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  function norm(s) { return (s || '').replace(/\s+/g, ' ').trim(); }
  function track(label) { if (window.__ftTrack) { try { window.__ftTrack('tts_play', label); } catch (e) {} } }

  var rate = parseFloat(lsGet('ft_tts_rate')) || 1;
  if (RATES.indexOf(rate) === -1) { rate = 1; }
  var accent = lsGet('ft_tts_accent') === 'uk' ? 'uk' : 'us';
  var shadow = lsGet('ft_tts_shadow') === '1';   // 逐句跟读

  // ============================ 引擎 ============================
  // engine: 'ws' = Web Speech（离线、零请求），'audio' = 远端音频兜底
  var ua = navigator.userAgent || '';
  var isAndroidWeChat = /MicroMessenger/i.test(ua) && /Android/i.test(ua);
  var isAndroidWebView = /Android/i.test(ua) && /; wv\)/i.test(ua);
  var hasWS = !!(window.speechSynthesis && window.SpeechSynthesisUtterance);

  var engine = ssGet('ft_tts_engine');
  if (engine !== 'ws' && engine !== 'audio') {
    // 安卓微信 / 安卓 WebView 上 Web Speech 基本是摆设，直接跳过探测省掉 1.6 秒空等
    engine = (!hasWS || isAndroidWeChat || isAndroidWebView) ? 'audio' : 'ws';
  }
  // 「这个引擎试过并且失败了」——两个都置位才认输，成功一次就全部清零
  var failedWS = false, failedAudio = false;

  function useEngine(e) { engine = e; }
  function confirmEngine(e) {          // 真的出声了才写进 sessionStorage
    engine = e; failedWS = false; failedAudio = false; ssSet('ft_tts_engine', e);
  }

  // Web Speech 的嗓音列表是异步填充的，先取一次，voiceschanged 再取一次
  var voices = [];
  function loadVoices() {
    if (!hasWS) return;
    try { voices = window.speechSynthesis.getVoices() || []; } catch (e) { voices = []; }
  }
  loadVoices();
  if (hasWS && typeof window.speechSynthesis.addEventListener === 'function') {
    window.speechSynthesis.addEventListener('voiceschanged', loadVoices);
  }
  function pickVoice() {
    var want = ACCENTS[accent].re, i;
    for (i = 0; i < voices.length; i++) { if (want.test(voices[i].lang || '')) return voices[i]; }
    for (i = 0; i < voices.length; i++) { if (/^en/i.test(voices[i].lang || '')) return voices[i]; }
    return null;
  }

  // 共用一个 <audio>：iOS 和 X5 里只有「被用户手势播过一次」的元素才允许后续脚本控制，
  // 自动续句全靠复用这一个已解锁的元素
  var audioEl = null;
  function getAudio() {
    if (!audioEl) {
      audioEl = new Audio();
      audioEl.preload = 'auto';
      audioEl.setAttribute('playsinline', '');
    }
    return audioEl;
  }

  // 一次朗读的抽象：speak(text, onEnd, onFail)，两个引擎各自实现，失败时互相兜底
  var current = null;   // { stop: fn }

  function stopEngines() {
    if (current && current.stop) { try { current.stop(); } catch (e) {} }
    current = null;
    if (hasWS) { try { window.speechSynthesis.cancel(); } catch (e) {} }
    if (audioEl) { try { audioEl.pause(); } catch (e) {} }
  }

  function speak(text, onEnd, onFail) {
    text = norm(text);
    if (!text) { onEnd(); return; }
    if (engine === 'ws' && hasWS) { speakWS(text, onEnd, onFail); }
    else { speakAudio(text, onEnd, onFail); }
  }

  function speakWS(text, onEnd, onFail) {
    var done = false, started = false, probe;
    function finish(ok) {
      if (done) return;
      done = true;
      clearTimeout(probe);
      current = null;
      if (ok) { onEnd(); } else { failedWS = true; degrade('audio', text, onEnd, onFail); }
    }
    var u = new window.SpeechSynthesisUtterance(text);
    u.lang = ACCENTS[accent].lang;
    u.rate = rate;
    var v = pickVoice();
    if (v) { u.voice = v; }
    u.onstart = function () { started = true; confirmEngine('ws'); };
    u.onend = function () { finish(true); };
    u.onerror = function (e) {
      // 用户主动 stop 走的是 cancel，会触发 'interrupted' / 'canceled'，那不算失败
      var err = e && e.error;
      if (err === 'interrupted' || err === 'canceled') { done = true; clearTimeout(probe); current = null; return; }
      finish(false);
    };
    current = { stop: function () { done = true; clearTimeout(probe); try { window.speechSynthesis.cancel(); } catch (e) {} } };
    try {
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
    } catch (e) { finish(false); return; }
    // 安卓 WebView 的典型表现：speak() 不报错、也永远不 onstart。探测窗口内没开口就判失败
    probe = setTimeout(function () {
      if (!started && !done) { try { window.speechSynthesis.cancel(); } catch (e) {} finish(false); }
    }, PROBE_MS);
  }

  function speakAudio(text, onEnd, onFail) {
    // 远端接口对长文本不友好，按词边界切成不超过 MAX_CHARS 的小段依次播
    var parts = chunk(text), i = 0, done = false;
    var a = getAudio();
    function fail() {
      if (done) return;
      done = true;
      current = null;
      failedAudio = true;
      degrade('ws', text, onEnd, onFail);
    }
    function next() {
      if (done) return;
      if (i >= parts.length) { done = true; current = null; onEnd(); return; }
      var seg = parts[i++];
      a.onended = next;
      a.onerror = fail;
      // 换 src 之后 playbackRate 在部分内核里会被重置，拿到元数据时再设一次
      a.onloadedmetadata = function () { try { a.playbackRate = rate; } catch (e) {} };
      a.onplaying = function () { confirmEngine('audio'); };
      try {
        a.src = AUDIO_SRC(seg, accent);
        a.playbackRate = rate;
        var p = a.play();
        if (p && p.catch) { p.catch(fail); }
      } catch (e) { fail(); }
    }
    current = { stop: function () { done = true; a.onended = null; a.onerror = null; try { a.pause(); } catch (e) {} } };
    next();
  }

  // 一个引擎失败 → 换另一个重放同一句；两个都失败过就认输
  function degrade(to, text, onEnd, onFail) {
    var dead = (to === 'ws' && (failedWS || !hasWS)) || (to === 'audio' && failedAudio);
    if (dead) {
      // 清掉失败标记：可能只是网络抖了一下，下次点击还应该完整地再试一轮
      failedWS = false; failedAudio = false;
      onFail();
      return;
    }
    useEngine(to);
    speak(text, onEnd, onFail);
  }

  function chunk(text) {
    if (text.length <= MAX_CHARS) return [text];
    var words = text.split(' '), out = [], buf = '';
    for (var i = 0; i < words.length; i++) {
      if (buf && (buf + ' ' + words[i]).length > MAX_CHARS) { out.push(buf); buf = words[i]; }
      else { buf = buf ? buf + ' ' + words[i] : words[i]; }
    }
    if (buf) out.push(buf);
    return out;
  }

  // ============================ 播放队列 ============================
  // 全站同一时刻只有一个队列在播，播新的自动停掉旧的
  var queue = [], qi = 0, playing = false, paused = false, owner = null, gapTimer = null;

  function clearHighlight() {
    var on = document.querySelectorAll('.ft-tts-on');
    for (var i = 0; i < on.length; i++) { on[i].classList.remove('ft-tts-on'); }
  }

  function stop() {
    clearTimeout(gapTimer);
    stopEngines();
    queue = []; qi = 0; playing = false; paused = false; owner = null;
    clearHighlight();
    render();
  }

  function play(items, who, label) {
    stop();
    queue = items; qi = 0; playing = true; paused = false; owner = who;
    if (label) track(label);
    render();
    step();
  }

  function pause() {
    // Web Speech 的 pause()/resume() 在移动端各家实现都不稳（安卓上 resume 经常唤不醒），
    // 所以「暂停」统一实现成「停在当前句」，继续时把这一句重头再读一遍。
    clearTimeout(gapTimer);
    stopEngines();
    paused = true; playing = false;
    render();
  }

  function resume() {
    if (!queue.length) return;
    paused = false; playing = true;
    render();
    step();
  }

  function step() {
    if (!playing || qi >= queue.length) {
      if (playing) { stop(); }
      return;
    }
    var item = queue[qi];
    clearHighlight();
    if (item.el) {
      item.el.classList.add('ft-tts-on');
      if (queue.length > 1) { reveal(item.el); }
    }
    render();
    var started = Date.now();
    speak(item.text, function () {
      if (!playing) return;
      qi++;
      // 逐句跟读：读完留出和这句差不多长的空档（不少于 1.2 秒）让学生复述
      var gap = item.gap || 0;
      if (shadow && item.shadow) { gap = Math.max(1200, Date.now() - started); }
      if (gap) { gapTimer = setTimeout(step, gap); } else { step(); }
    }, function () {
      playing = false;
      clearHighlight();
      showUnsupported();
      render();
    });
  }

  function reveal(el) {
    try {
      var r = el.getBoundingClientRect();
      if (r.top < 70 || r.bottom > (window.innerHeight - 20)) {
        el.scrollIntoView({ block: 'center', behavior: 'smooth' });
      }
    } catch (e) {}
  }

  // 页面切到后台时停掉：iOS 上语音会在后台继续念，切回来对不上高亮
  document.addEventListener('visibilitychange', function () {
    if (document.hidden && (playing || paused)) { stop(); }
  });
  window.addEventListener('pagehide', stopEngines);

  // ============================ 句子拆分 ============================
  var ABBR = /\b(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|vs|etc|No|Fig|e\.g|i\.e)\.$/i;

  function splitSentences(text) {
    var raw = text.match(/[^.!?]+(?:[.!?]+["'’”)]*|$)/g) || [text];
    var out = [], buf = '';
    for (var i = 0; i < raw.length; i++) {
      buf += raw[i];
      if (ABBR.test(buf.replace(/\s+$/, ''))) continue;   // Mr. Li 里的句号不是句末
      out.push(buf); buf = '';
    }
    if (buf) { out.push(buf); }
    return out;
  }

  // 把段落里的文本节点按句拆开、逐句包 <span>，<br> 等元素节点原样保留。
  // 正文里若出现 <b> 这类行内标签，整块当成一句处理，不再往里拆。
  function wrapSentences(p, push) {
    var nodes = [], i;
    for (i = 0; i < p.childNodes.length; i++) { nodes.push(p.childNodes[i]); }
    nodes.forEach(function (n) {
      if (n.nodeType === 1) {
        if (n.tagName !== 'BR' && /[A-Za-z]/.test(n.textContent || '')) {
          n.classList.add('ft-tts-s'); push(n);
        }
        return;
      }
      if (n.nodeType !== 3) return;
      var parts = splitSentences(n.nodeValue), frag = document.createDocumentFragment();
      parts.forEach(function (s) {
        if (!/[A-Za-z]/.test(s)) { frag.appendChild(document.createTextNode(s)); return; }
        var span = document.createElement('span');
        span.className = 'ft-tts-s';
        span.textContent = s;
        frag.appendChild(span);
        push(span);
      });
      p.replaceChild(frag, n);
    });
  }

  // ============================ 样式 ============================
  var css =
    '.ft-tts-bar{background:#F5EDE2;border:1px solid #DCC9AE;border-radius:10px;padding:10px 12px;margin:0 0 12px;font-size:13px;color:#4A473F;}' +
    // 顶部站点导航是 sticky 的，实测 64px 高，吸顶位置要让开它
    '.ft-tts-bar.is-live{position:sticky;top:64px;z-index:9;box-shadow:0 6px 20px rgba(38,37,31,0.12);}' +
    '.ft-tts-row{display:flex;align-items:center;gap:8px;}' +
    '.ft-tts-btn{font-family:inherit;font-size:13px;line-height:1;border:1px solid #DCC9AE;background:#FAF9F6;color:#4A473F;' +
      'border-radius:999px;padding:7px 11px;cursor:pointer;-webkit-tap-highlight-color:transparent;}' +
    '.ft-tts-btn:disabled{opacity:.45;cursor:default;}' +
    '.ft-tts-btn.on{background:#26251F;border-color:#26251F;color:#FAF9F6;}' +
    '.ft-tts-main{flex:1;background:#B5442E;border-color:#B5442E;color:#FAF9F6;font-weight:700;font-size:14px;padding:9px 12px;}' +
    '.ft-tts-opts{display:flex;align-items:center;gap:6px;margin-top:9px;font-size:12px;color:#8B8578;}' +
    '.ft-tts-opts .ft-tts-lab{flex:0 0 26px;}' +
    '.ft-tts-opts .ft-tts-btn{font-size:12px;padding:5px 9px;}' +
    '.ft-tts-opts .ft-tts-sp{margin-left:auto;}' +
    '.ft-tts-hint{margin-top:8px;font-size:11.5px;color:#A9A296;line-height:1.6;}' +
    '.ft-tts-s{cursor:pointer;border-radius:3px;-webkit-tap-highlight-color:rgba(168,118,62,.18);}' +
    '.ft-tts-on{background:#F6E0BE;box-shadow:0 0 0 2px #F6E0BE;}' +
    '.ft-tts-w{cursor:pointer;border-bottom:1px dotted #A8763E;-webkit-tap-highlight-color:rgba(168,118,62,.18);}' +
    '.ft-tts-vhead{display:flex;align-items:center;justify-content:space-between;gap:8px;}' +
    '.ft-tts-vhead .ft-tts-btn{font-size:11.5px;padding:4px 9px;letter-spacing:0;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;}' +
    '.ft-tts-warn{margin-top:8px;font-size:11.5px;color:#B5442E;line-height:1.6;}';
  var st = document.createElement('style');
  st.appendChild(document.createTextNode(css));
  document.head.appendChild(st);

  // ============================ 控件 ============================
  var bars = [];       // 每篇原文一条控制条
  var vocabUIs = [];   // 每个生词框一组按钮

  // classList.toggle 的第二个参数在老 X5 内核上不生效，统一用这个
  function setCls(el, name, on) { if (on) { el.classList.add(name); } else { el.classList.remove(name); } }

  function btn(text, cls, onClick) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'ft-tts-btn' + (cls ? ' ' + cls : '');
    b.textContent = text;
    b.addEventListener('click', onClick);
    return b;
  }

  function showUnsupported() {
    for (var i = 0; i < bars.length; i++) {
      if (bars[i].warn.textContent) continue;
      bars[i].warn.textContent = '这个浏览器没法朗读。点右上角「···」→「在浏览器打开」再试一次。';
    }
  }

  function render() {
    bars.forEach(function (b) {
      var mine = owner === b;
      setCls(b.root, 'is-live', mine && (playing || paused));
      b.main.textContent = mine && playing ? '⏸ 暂停' : (mine && paused ? '▶ 继续' : '▶ 播放全文');
      b.stop.disabled = !mine;
      b.rateBtns.forEach(function (x) { setCls(x, 'on', x._v === rate); });
      b.accBtns.forEach(function (x) { setCls(x, 'on', x._v === accent); });
      setCls(b.shadowBtn, 'on', shadow);
    });
    vocabUIs.forEach(function (v) {
      v.allBtn.textContent = owner === v && playing ? '停止' : '▶ 连读全部';
      v.modeBtn.textContent = v.withExample ? '单词+例句' : '只读单词';
    });
  }

  function buildBar(passage, sentences) {
    var root = document.createElement('div');
    root.className = 'ft-tts-bar';

    var row = document.createElement('div');
    row.className = 'ft-tts-row';
    var bar = { root: root, sentences: sentences, passage: passage };

    bar.main = btn('▶ 播放全文', 'ft-tts-main', function () {
      if (owner === bar && playing) { pause(); return; }
      if (owner === bar && paused) { resume(); return; }
      play(sentences.map(function (s) { return { el: s.el, text: s.text, shadow: true }; }), bar, 'passage');
    });
    bar.stop = btn('■', null, stop);
    bar.stop.setAttribute('aria-label', '停止朗读');
    row.appendChild(bar.main);
    row.appendChild(bar.stop);
    root.appendChild(row);

    // 选项排成两行「标签 + 按钮」，375px 下不会折行（折行会把分隔符甩到行首）
    function optRow(label) {
      var row = document.createElement('div');
      row.className = 'ft-tts-opts';
      var lab = document.createElement('span');
      lab.className = 'ft-tts-lab';
      lab.textContent = label;
      row.appendChild(lab);
      root.appendChild(row);
      return row;
    }

    var rateRow = optRow('语速');
    bar.rateBtns = RATES.map(function (r) {
      var b = btn(r === 1 ? '1.0×' : r + '×', null, function () {
        rate = r; lsSet('ft_tts_rate', String(r));
        if (owner && playing) { stopEngines(); step(); }   // 当前句用新语速重读
        render();
      });
      b._v = r; rateRow.appendChild(b); return b;
    });

    var accRow = optRow('口音');
    bar.accBtns = ['us', 'uk'].map(function (k) {
      var b = btn(ACCENTS[k].label, null, function () {
        accent = k; lsSet('ft_tts_accent', k);
        if (owner && playing) { stopEngines(); step(); }
        render();
      });
      b._v = k; accRow.appendChild(b); return b;
    });
    bar.shadowBtn = btn('逐句跟读', 'ft-tts-sp', function () {
      shadow = !shadow; lsSet('ft_tts_shadow', shadow ? '1' : '0'); render();
    });
    bar.shadowBtn.title = '每读完一句留出等长的空档，让你跟着复述一遍';
    accRow.appendChild(bar.shadowBtn);

    var hint = document.createElement('div');
    hint.className = 'ft-tts-hint';
    hint.textContent = '点正文里任意一句可以单独朗读；生词框里点词读词。';
    root.appendChild(hint);

    bar.warn = document.createElement('div');
    bar.warn.className = 'ft-tts-warn';
    root.appendChild(bar.warn);

    passage.parentNode.insertBefore(root, passage);
    bars.push(bar);
    return bar;
  }

  // ============================ 原文（全文朗读 + 例句朗读） ============================
  var regions = [];   // 每篇原文：{ passage, sentences, bar }

  for (var pi = 0; pi < passages.length; pi++) {
    (function (passage) {
      var sentences = [];
      var ps = passage.querySelectorAll('p');
      var targets = ps.length ? ps : [passage];
      for (var i = 0; i < targets.length; i++) {
        wrapSentences(targets[i], function (el) {
          var t = norm(el.textContent);
          if (t) { sentences.push({ el: el, text: t }); }
        });
      }
      if (!sentences.length) return;
      var region = { passage: passage, sentences: sentences };
      region.bar = buildBar(passage, sentences);

      // 例句朗读：点哪句读哪句
      passage.addEventListener('click', function (e) {
        var el = e.target && e.target.closest ? e.target.closest('.ft-tts-s') : null;
        if (!el || !passage.contains(el)) return;
        play([{ el: el, text: norm(el.textContent) }], region.bar, 'sentence');
      });
      regions.push(region);
    })(passages[pi]);
  }

  // ============================ 生词（生词朗读 + 例句朗读） ============================
  // 把生词条目对回原文里真正用到它的那一句。词条的写法有四种，都要认：
  //   loads...onto / remind...of        省略号是占位，拆成几段要求按顺序出现
  //   try one's best                    sb/sth/one's 同样当占位
  //   short-term / long-term memory     斜杠是并列，任一支命中即可
  //   take care of → takes care of      原文里词形会变，允许常见词尾（-s/-ed/-ing）
  // 词条和句子两边用同一套规则抹平标点，否则 imperfect-looking 这种带连字符的永远对不上。
  var BE = '(?:be|is|are|am|was|were|been|being)';

  function flat(s) { return s.toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim(); }
  function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

  function segments(phrase) {
    return phrase.toLowerCase()
      .replace(/…|\.\.\./g, ' | ')
      .replace(/\b(?:sb|sth|one's|oneself|someone|something)\b/g, ' | ')
      .replace(/[^a-z0-9'| ]+/g, ' ')
      .split('|')
      .map(function (s) { return s.replace(/\s+/g, ' ').trim(); })
      .filter(function (s) { return s.length > 1; });
  }

  function segRe(seg) {
    var words = seg.split(' ').map(function (w) {
      if (w === 'be') return BE;
      // prepare → prepar(e|es|ed|ing)，让 preparing 也能对上
      if (/e$/.test(w) && w.length > 3) { return esc(w.slice(0, -1)) + '(?:e|es|ed|ing|d)?'; }
      return esc(w) + '(?:s|es|d|ed|ing)?';
    });
    return new RegExp('\\b' + words.join('\\s+') + '\\b');
  }

  function matchOne(phrase, region) {
    var parts = segments(phrase);
    if (!parts.length) return null;
    var res = parts.map(segRe);
    for (var i = 0; i < region.sentences.length; i++) {
      var s = region.sentences[i];
      if (s.flat === undefined) { s.flat = flat(s.text); }
      var rest = s.flat, ok = true;
      for (var j = 0; j < res.length; j++) {
        var m = res[j].exec(rest);
        if (!m) { ok = false; break; }
        rest = rest.slice(m.index + m[0].length);
      }
      if (ok) return s;
    }
    return null;
  }

  function findExample(phrase, region) {
    if (!region) return null;
    var alts = phrase.split('/');   // 并列写法，任一支命中就算找到
    for (var i = 0; i < alts.length; i++) {
      var hit = matchOne(alts[i], region);
      if (hit) return hit;
    }
    return null;
  }

  for (var vi = 0; vi < vocabs.length; vi++) {
    (function (box) {
      var head = box.children[0], body = box.children[1] || box;
      var words = body.querySelectorAll('b');
      if (!words.length) return;

      // 找这组生词对应的原文：往前数最近的一篇
      var region = null;
      for (var i = 0; i < regions.length; i++) {
        if (regions[i].passage.compareDocumentPosition(box) & Node.DOCUMENT_POSITION_FOLLOWING) {
          region = regions[i];
        }
      }

      var ui = { withExample: false, box: box, region: region };
      var list = [];
      for (var w = 0; w < words.length; w++) {
        var el = words[w];
        el.classList.add('ft-tts-w');
        el.setAttribute('role', 'button');
        el.setAttribute('tabindex', '0');
        list.push({ el: el, text: norm(el.textContent) });
      }
      ui.list = list;

      // 一条词条要读的内容：单词，或「单词 + 原文里含这个词的那句」
      function itemsFor(entry) {
        var out = [{ el: entry.el, text: entry.text, gap: 320 }];
        if (ui.withExample) {
          var ex = findExample(entry.text, region);
          if (ex) { out.push({ el: ex.el, text: ex.text, gap: 320 }); }
        }
        return out;
      }

      body.addEventListener('click', function (e) {
        var el = e.target && e.target.closest ? e.target.closest('.ft-tts-w') : null;
        if (!el) return;
        var entry = null;
        for (var k = 0; k < list.length; k++) { if (list[k].el === el) { entry = list[k]; } }
        if (!entry) return;
        play(itemsFor(entry), ui, ui.withExample ? 'vocab_example' : 'vocab');
      });

      ui.allBtn = btn('▶ 连读全部', null, function () {
        if (owner === ui && playing) { stop(); return; }
        var items = [];
        list.forEach(function (entry) { items = items.concat(itemsFor(entry)); });
        items.forEach(function (it) { it.gap = it.gap || 320; });
        play(items, ui, ui.withExample ? 'vocab_example' : 'vocab');
      });
      ui.modeBtn = btn('只读单词', null, function () {
        ui.withExample = !ui.withExample;
        render();
      });
      ui.modeBtn.title = '切到「单词+例句」后，会连着读一遍原文里用到这个词的句子';

      if (head && head !== body) {
        head.classList.add('ft-tts-vhead');
        var group = document.createElement('span');
        group.style.cssText = 'display:flex;gap:6px;';
        group.appendChild(ui.modeBtn);
        group.appendChild(ui.allBtn);
        head.appendChild(group);
      } else {
        var wrap = document.createElement('div');
        wrap.style.cssText = 'display:flex;gap:6px;margin-bottom:8px;';
        wrap.appendChild(ui.modeBtn);
        wrap.appendChild(ui.allBtn);
        box.insertBefore(wrap, box.firstChild);
      }
      vocabUIs.push(ui);
    })(vocabs[vi]);
  }

  render();
})();
