/* POST /api/plan —— 诊断报告底下那个「排一份两周补漏顺序」。
 *
 * Cloudflare Pages Function。这是全站第一个后端，加它的理由写在 _plan.js 顶上。
 * 站点其余部分仍然是纯静态、无账号、无数据库，这个接口也不写任何存储。
 *
 * 环境变量在 Cloudflare Pages 控制台配，不进仓库：
 *   ARK_API_KEY   火山方舟的 API Key
 *   ARK_MODEL     推理接入点 ID（ep-xxxx）或模型 ID。**必填，没有默认值**，
 *                 见下面 onRequestPost 里那段注释
 *   ARK_BASE      可选，换区域或本地联调时才填，默认北京
 *
 * 没配 ARK_API_KEY 时返回 503 和一句人话，前端据此把按钮藏起来，
 * 线上不会出现一个点了没反应的按钮。
 */
import { CATALOG } from '../_catalog.js';
import { makePlan } from '../_plan.js';

const MAX_BODY = 16 * 1024;      // 一份诊断快照撑死几 KB，超了就是有人在灌
const WINDOW_MS = 60 * 1000;
const PER_WINDOW = 3;            // 同一个 IP 一分钟最多三次

// 一个进程内的粗糙限流。Workers 会起多个实例，所以它拦不住铁了心的人，
// 挡的是手滑连点和顺手写的脚本。真被盯上要靠 Cloudflare 那边的速率规则。
const hits = new Map();

function limited(ip) {
  const now = Date.now();
  const rec = hits.get(ip) || [];
  const live = rec.filter((t) => now - t < WINDOW_MS);
  if (live.length >= PER_WINDOW) { return true; }
  live.push(now);
  hits.set(ip, live);
  if (hits.size > 5000) { hits.clear(); }
  return false;
}

// 出事时给站长一个能查的线索，学生看到的仍然只有那句友好话
function reasonOf(e) {
  if (!e) { return 'unknown'; }
  if (e.code === 'BadOutput') { return 'bad_output'; }
  if (!e.status) { return 'network'; }        // fetch 直接抛，多半是出不去
  if (e.status === 401 || e.status === 403) { return 'auth'; }
  // 方舟这两种都回 404，但要做的事不一样：一个是名字写错，一个是名字对但没开通
  if (e.status === 404) {
    return /NotOpen/i.test(e.code || '') ? 'model_not_open' : 'model_not_found';
  }
  if (e.status === 429) { return 'quota'; }
  return 'upstream_' + e.status;
}

function json(data, status) {
  return new Response(JSON.stringify(data), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });
}

export async function onRequestPost(context) {
  const { request, env } = context;

  // ARK_MODEL 不给默认值。第一次上线时它没配，代码拿一个猜的模型名去调，
  // 方舟回 404，页面上是一个点了就报错的按钮。宁可按钮不出现，也不猜。
  if (!env.ARK_API_KEY || !env.ARK_MODEL) {
    return json({ error: '这个功能还没开通', configured: false }, 503);
  }

  const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
  if (limited(ip)) {
    return json({ error: '歇一分钟再点，一分钟最多排三次' }, 429);
  }

  const raw = await request.text();
  if (raw.length > MAX_BODY) {
    return json({ error: '数据太大了' }, 413);
  }

  let input;
  try { input = JSON.parse(raw); } catch (e) {
    return json({ error: '数据格式不对' }, 400);
  }
  if (!input || typeof input !== 'object') {
    return json({ error: '数据格式不对' }, 400);
  }

  try {
    const plan = await makePlan(input, {
      apiKey: env.ARK_API_KEY,
      model: env.ARK_MODEL,
      base: env.ARK_BASE || undefined,
      catalog: CATALOG,
    });
    return json({ plan: plan });
  } catch (e) {
    // 上游的错不原样吐给学生，但要留一个粗粒度的 reason，不然线上出事只能靠猜。
    // reason 只有这几个固定值，不含 key、不含模型返回的原文。
    console.log('plan failed:', e && e.status, e && e.code, e && e.message);
    return json({
      error: '这会儿排不出来，过一会儿再试，或者直接把报告截图发给方老师',
      reason: reasonOf(e),
    }, 503);   // 注意别用 502：Cloudflare 会拿自己的纯文本错误页顶掉，JSON 到不了前端
  }
}

// 探活：前端进页面时问一句「这功能开了吗」，没开就不显示按钮。
// 顺带报一下两个变量各自在不在，只报在不在、不报值。Cloudflare Pages 的环境变量
// 只对「之后的部署」生效，在面板里存完不重新部署，跑着的这版仍然读不到，
// 这两个布尔值就是用来分辨「没配」和「配了但没重新部署」的。
export async function onRequestGet(context) {
  const env = context.env;
  return json({
    configured: !!(env.ARK_API_KEY && env.ARK_MODEL),
    has: { key: !!env.ARK_API_KEY, model: !!env.ARK_MODEL },
  });
}
