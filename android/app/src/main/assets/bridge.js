/* 方拓 App 注入脚本：在页面脚本之前运行（addDocumentStartJavaScript），只注入白名单域名。
 *
 * 1. 用安卓原生 TextToSpeech 顶替 window.speechSynthesis。
 *    安卓 WebView 自带的 speechSynthesis 基本不可用（getVoices() 为空、speak() 不出声），
 *    站点代码（assets/tts.js、单词远征）照常按 Web Speech API 调用，不用改一行。
 *    取消语义和 Chrome 一致：正在读的那句 error='interrupted'，排队的 error='canceled'。
 * 2. <a download href="blob:..."> 的下载（录音保存、JSON 备份导出），
 *    原生 DownloadListener 拿不到 blob 内容，这里读成 base64 交给原生写进「下载」目录。
 *
 * 和原生之间只走 FangtuoApp 这一个 WebMessageListener，消息都是 JSON 字符串。
 */
(function () {
  'use strict';
  var bridge = window.FangtuoApp;
  if (!bridge || window.__ftApp) return;
  window.__ftApp = true;

  function send(msg) { try { bridge.postMessage(JSON.stringify(msg)); } catch (e) {} }

  // ============================ 朗读 ============================
  function addEvents(obj) {
    obj._l = {};
    obj.addEventListener = function (type, fn) {
      if (typeof fn !== 'function') return;
      (this._l[type] = this._l[type] || []).push(fn);
    };
    obj.removeEventListener = function (type, fn) {
      var a = this._l[type]; if (!a) return;
      var i = a.indexOf(fn); if (i >= 0) a.splice(i, 1);
    };
    obj.dispatchEvent = function (ev) {
      var h = this['on' + ev.type];
      if (typeof h === 'function') { try { h.call(this, ev); } catch (e) { setTimeout(function () { throw e; }); } }
      var a = (this._l[ev.type] || []).slice();
      for (var i = 0; i < a.length; i++) { try { a[i].call(this, ev); } catch (e) { setTimeout(function () { throw e; }); } }
      return true;
    };
  }

  function Utterance(text) {
    if (!(this instanceof Utterance)) throw new TypeError("Failed to construct 'SpeechSynthesisUtterance'");
    this.text = text == null ? '' : String(text);
    this.lang = '';
    this.voice = null;
    this.volume = 1;
    this.rate = 1;
    this.pitch = 1;
    this.onstart = this.onend = this.onerror = this.onpause = this.onresume = this.onboundary = this.onmark = null;
    addEvents(this);
  }

  function fire(u, type, extra) {
    var ev = { type: type, target: u, currentTarget: u, utterance: u, charIndex: 0, charLength: 0,
               elapsedTime: u._t0 ? (Date.now() - u._t0) : 0, name: '' };
    if (extra) for (var k in extra) ev[k] = extra[k];
    u.dispatchEvent(ev);
  }

  var voices = [];
  var prefix = Math.random().toString(36).slice(2, 8) + '_';
  var seq = 0;
  var queue = [];
  var cur = null;

  var synth = {
    speaking: false,
    pending: false,
    paused: false,
    onvoiceschanged: null,
    getVoices: function () { return voices.slice(); },
    speak: function (u) {
      if (!(u instanceof Utterance)) throw new TypeError("Failed to execute 'speak' on 'SpeechSynthesis'");
      queue.push(u);
      sync();
      next();
    },
    cancel: function () {
      var pend = queue; queue = [];
      var c = cur; cur = null;
      if (c) send({ t: 'stop' });
      sync();
      if (c) fire(c, 'error', { error: 'interrupted' });
      for (var i = 0; i < pend.length; i++) fire(pend[i], 'error', { error: 'canceled' });
    },
    // 原生 TTS 没有暂停：暂停就停掉当前句，恢复时从这句开头重读
    pause: function () {
      if (synth.paused) return;
      synth.paused = true;
      var c = cur;
      if (c) { cur = null; send({ t: 'stop' }); queue.unshift(c); c._resumed = true; fire(c, 'pause'); }
      sync();
    },
    resume: function () {
      if (!synth.paused) return;
      synth.paused = false;
      if (queue[0] && queue[0]._resumed) fire(queue[0], 'resume');
      next();
    }
  };
  addEvents(synth);

  function sync() {
    synth.speaking = !!cur || (synth.paused && queue.length > 0);
    synth.pending = queue.length > 0;
  }

  function next() {
    if (cur || synth.paused || !queue.length) { sync(); return; }
    var u = cur = queue.shift();
    u._id = prefix + (++seq);
    sync();
    if (!/\S/.test(u.text)) {        // 空文本原生 TTS 不回调，直接走完
      var id = u._id;
      setTimeout(function () { if (cur && cur._id === id) { started(u); done(u, 'end'); } }, 0);
      return;
    }
    send({
      t: 'speak', id: u._id, text: u.text,
      lang: u.lang || (u.voice && u.voice.lang) || document.documentElement.lang || '',
      voice: u.voice ? u.voice.voiceURI || u.voice.name : '',
      rate: +u.rate || 1, pitch: u.pitch == null ? 1 : +u.pitch, volume: u.volume == null ? 1 : +u.volume
    });
  }

  function started(u) {
    if (u._started) return;
    u._started = true; u._t0 = Date.now();
    if (u._resumed) { u._resumed = false; return; }
    fire(u, 'start');
  }

  function done(u, type, err) {
    cur = null;
    sync();
    if (type === 'end') fire(u, 'end'); else fire(u, 'error', { error: err || 'synthesis-failed' });
    next();
  }

  bridge.addEventListener('message', function (e) {
    var m; try { m = JSON.parse(e.data); } catch (x) { return; }
    if (m.t === 'voices') {
      voices = (m.list || []).map(function (v) {
        return { voiceURI: v.name, name: v.name, lang: v.lang, localService: !!v.local, 'default': !!v['default'] };
      });
      var ev = { type: 'voiceschanged', target: synth };
      synth.dispatchEvent(ev);
      return;
    }
    if (m.t === 'saved' || m.t === 'save-failed') return;
    var u = cur;
    if (!u || u._id !== m.id) return;      // cancel 之后迟到的回调
    if (m.t === 'start') started(u);
    else if (m.t === 'end') { started(u); done(u, 'end'); }
    else if (m.t === 'error') done(u, 'error', m.error);
  });

  try {
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, enumerable: true, get: function () { return synth; } });
  } catch (e) {
    try { window.speechSynthesis = synth; } catch (x) {}
  }
  try { window.SpeechSynthesisUtterance = Utterance; } catch (e) {}
  send({ t: 'init' });

  // ============================ blob 下载 ============================
  function saveHref(href, name) {
    fetch(href).then(function (r) { return r.blob(); }).then(function (b) {
      var fr = new FileReader();
      fr.onload = function () {
        var s = String(fr.result), i = s.indexOf(',');
        send({ t: 'save', name: name || 'download', mime: b.type || 'application/octet-stream', data: s.slice(i + 1) });
      };
      fr.readAsDataURL(b);
    }).catch(function () {});
  }
  function grab(a) {
    if (!a || !a.hasAttribute || !a.hasAttribute('download')) return false;
    var href = a.href || '';
    if (href.indexOf('blob:') !== 0 && href.indexOf('data:') !== 0) return false;
    saveHref(href, a.getAttribute('download'));
    return true;
  }
  var origClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (grab(this)) return;
    return origClick.apply(this, arguments);
  };
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[download]') : null;
    if (a && grab(a)) { e.preventDefault(); }
  }, true);
})();
