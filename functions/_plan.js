/* 补漏顺序：把学生的诊断结果交给豆包大模型，让它排一份两周的补漏计划。
 *
 * 这一份只放纯逻辑，不碰 Request / Response，好在 node 里直接测。
 * HTTP 那一层在 functions/api/plan.js。
 *
 * 为什么要有这个文件：模型讲题、批改、按遗忘曲线排错题，豆包爱学都比我们强，
 * 那些不该重做。模型做不了的是「方拓站上有哪些章节、每节几道题、哪节有人讲」，
 * 这份知识只在 data/questions/ 和 data/practice.json 里。所以分工是
 * 模型出判断和顺序，站点出可选项和落点，两边都不越界：
 *
 *   - 候选知识点由 _catalog.js 给死，模型只能从里面挑
 *   - 模型挑完，validate() 再对着清单核一遍，编出来的一律丢掉
 *   - 顺序里每一步都落到站上真实存在的 /lianxi/ 或 /math/ 页面
 *
 * 学生的作答记录一直在他自己浏览器里，这里只在他按下按钮时收到一份匿名快照
 * （模块对错数、错题的知识点和次数），没有姓名、没有账号、不落库。
 */

export const ARK_BASE = 'https://ark.cn-beijing.volces.com/api/v3';

// 模型有时会把 JSON 裹在 ```json 里，或者前后带一句话。
export function extractJson(text) {
  if (!text) { return null; }
  const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/);
  const body = fenced ? fenced[1] : text;
  const start = body.indexOf('{');
  const end = body.lastIndexOf('}');
  if (start < 0 || end <= start) { return null; }
  try { return JSON.parse(body.slice(start, end + 1)); } catch (e) { return null; }
}

// —— 送进模型的那份「站上有什么」——
export function catalogLines(catalog) {
  return catalog.topics.map((t) => {
    const diff = Object.keys(t.diff).map((k) => `${k}${t.diff[k]}`).join('/');
    const learn = t.learn.length
      ? `有讲（${t.learn.map((m) => m.point).join('、')}）`
      : '没有讲，只有题';
    return `- ${t.topic}｜${t.title}｜${t.module}｜${t.n} 题（${diff}）｜${learn}｜考点：${t.tags.join('、')}`;
  }).join('\n');
}

// —— 学生这一侧的材料 ——
export function studentLines(input) {
  const out = [];
  const by = input.byModule || {};
  const mods = Object.keys(by);
  if (mods.length) {
    out.push('诊断卷各模块得分：');
    mods.forEach((m) => {
      const b = by[m] || {};
      out.push(`- ${m}：${b.right || 0} / ${b.total || 0}`);
    });
  }
  if (input.tested != null && input.total != null) {
    out.push(`题库整体：已做 ${input.tested} / ${input.total} 道。`);
  }
  const wrong = (input.wrong || []).slice(0, 40);
  if (wrong.length) {
    out.push('错题本里还没销号的：');
    wrong.forEach((w) => {
      const tags = (w.tags || []).join('、');
      out.push(`- ${w.topic}${tags ? '（' + tags + '）' : ''}，错了 ${w.times || 1} 次`);
    });
  } else {
    out.push('错题本是空的。');
  }
  return out.join('\n');
}

export const SYSTEM = [
  '你是方拓工作室网站上的中考数学补漏规划助手。方拓是上海的一位一对一辅导老师，',
  '这个网站上的题和讲解都是他自己写的。',
  '',
  '你要做的是给一个初中生排一份两周的补漏顺序。三条硬规矩：',
  '1. 只能从「站上有的知识点」清单里挑，topic 必须原样照抄清单里的英文 slug。',
  '   清单以外的知识点、题目、链接、教辅书名，一个都不许出现。',
  '2. 排 3 到 5 步，按先补什么后补什么排，每步说清为什么排在这个位置。',
  '   基础模块没过关就先补基础，别一上来让人啃压轴。',
  '3. 标着「没有讲，只有题」的知识点，learn 只能填 false。',
  '',
  '语气像一个见过很多学生的老师在说话，短句，具体，不喊口号。',
  '不要用破折号，不要用「不是……而是……」这类句式，不要写「值得注意的是」。',
  '',
  '只输出 JSON，不要任何解释性文字，形状是：',
  '{"summary":"一句话说这份顺序的总思路，40 字以内",',
  ' "steps":[{"topic":"清单里的 slug","learn":true,"days":"第 1-2 天","why":"为什么排在这里，50 字以内"}],',
  ' "ask":"带着这份顺序去问方老师时，最该问的一个具体问题，40 字以内"}',
].join('\n');

export function buildMessages(input, catalog) {
  return [
    { role: 'system', content: SYSTEM },
    {
      role: 'user',
      content: [
        '站上有的知识点（topic 必须从这里照抄）：',
        catalogLines(catalog),
        '',
        '这个学生的情况：',
        studentLines(input),
        '',
        '排一份两周补漏顺序。',
      ].join('\n'),
    },
  ];
}

// —— 模型挑完，再对着清单核一遍 ——
// 模型编一个不存在的知识点，页面上就是一条死链。宁可少一步，不给死链。
export function validate(plan, catalog) {
  if (!plan || typeof plan !== 'object') { return null; }
  const byTopic = {};
  catalog.topics.forEach((t) => { byTopic[t.topic] = t; });

  const seen = {};
  const steps = [];
  (Array.isArray(plan.steps) ? plan.steps : []).forEach((s) => {
    const t = byTopic[s && s.topic];
    if (!t || seen[t.topic]) { return; }
    seen[t.topic] = 1;
    // 没有讲页的知识点，learn 一律按 false，模型说有也不算
    const learn = !!s.learn && t.learn.length > 0;
    steps.push({
      topic: t.topic,
      title: t.title,
      n: t.n,
      href: `/math/${t.topic}/`,
      learn: learn,
      learnHref: learn ? `/lianxi/${t.learn[0].slug}.html` : '',
      learnPoint: learn ? t.learn[0].point : '',
      days: String((s.days || '')).slice(0, 20),
      why: String((s.why || '')).slice(0, 120),
    });
  });
  if (steps.length < 2) { return null; }
  return {
    summary: String(plan.summary || '').slice(0, 120),
    steps: steps.slice(0, 5),
    ask: String(plan.ask || '').slice(0, 120),
  };
}

// —— 调一次方舟 ——
export async function makePlan(input, opts) {
  const { apiKey, model, catalog } = opts;
  const doFetch = opts.fetchImpl || fetch;
  const base = opts.base || ARK_BASE;

  const res = await doFetch(`${base}/chat/completions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify({
      model: model,
      messages: buildMessages(input, catalog),
      temperature: 0.4,
      max_tokens: 900,
      response_format: { type: 'json_object' },
    }),
  });

  const text = await res.text();
  if (!res.ok) {
    let why = '', code = '';
    try {
      const e = JSON.parse(text).error || {};
      why = e.message || '';
      code = e.code || '';
    } catch (e) { /* 方舟偶尔回非 JSON，下面用状态码兜底 */ }
    const err = new Error(why || `方舟返回 ${res.status}`);
    err.status = res.status;
    err.code = code;
    throw err;
  }

  let body;
  try { body = JSON.parse(text); } catch (e) { throw new Error('方舟返回的不是 JSON'); }
  const content = body && body.choices && body.choices[0]
    && body.choices[0].message && body.choices[0].message.content;
  const plan = validate(extractJson(content), catalog);
  if (!plan) {
    const err = new Error('模型给的顺序里没有一条落在站上的知识点上');
    err.code = 'BadOutput';
    throw err;
  }
  return plan;
}
