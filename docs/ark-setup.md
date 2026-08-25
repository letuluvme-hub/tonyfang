# 火山方舟接入速查

> 站上 `/api/plan`（诊断报告底下的两周补漏顺序）调的是火山引擎方舟的豆包大模型。
> 这一份记的是「填什么、去哪填、报错怎么查」，代码怎么组织见 README
> 「两周补漏顺序：站点出可选项，模型出顺序」。

## 官方文档

| 文档 | 地址 |
|---|---|
| 对话 Chat API（`model` 参数、请求响应格式） | https://www.volcengine.com/docs/82379/1494384 |
| 管理推理接入点 Endpoint | https://www.volcengine.com/docs/82379/1261491 |
| 在线推理（常规） | https://www.volcengine.com/docs/82379/2121998 |
| 文档中心总入口 | https://www.volcengine.com/docs/82379 |
| 方舟控制台 | https://console.volcengine.com/ark |
| 推理接入点列表（直达） | https://console.volcengine.com/ark/region:ark+cn-beijing/endpoint |

这几页是 JS 渲染的，`curl` 和一般的抓取工具拿到的是空壳，要用浏览器打开。

## `ARK_MODEL` 填什么

两条路都行，**不是必须建推理接入点**：

| 填法 | 长什么样 | 前提 |
|---|---|---|
| 模型 ID | `doubao-seed-1-6-251015` | 该模型已在控制台「开通管理」里开通 |
| 推理接入点 ID | `ep-20250208xxxx` | 先在「在线推理」建接入点 |

**模型 ID 要带版本后缀。** 光写 `doubao-seed-2-0-lite` 这种没有日期尾巴的名字，
方舟回 404。第一次上线就是栽在这儿，代码里给了个猜来的默认值，所以现在
`ARK_MODEL` 改成必填、不给默认值。

想知道自己账号能调哪些，最省事的是**看控制台**，方舟 → 开通管理，那一页列的就是
这个账号能调的模型，名字连版本后缀一起写着，照抄即可。

要用命令行的话，拿 key 在**自己电脑上**跑（key 不要发给别人）。这个路由确认存在
（不带 key 时回 401）：

```bash
# macOS / Linux
curl -sS https://ark.cn-beijing.volces.com/api/v3/models \
  -H "Authorization: Bearer $ARK_API_KEY"
```

**Windows 的 PowerShell 里不能照抄上面那条。** `curl` 在 PowerShell 里是
`Invoke-WebRequest` 的别名，不认 `-sS`，反斜杠也不是续行符，会报
「找不到与参数名称 sS 匹配的参数」。两种写法任选：

```powershell
# 一、绕开别名，直接调 Windows 自带的真 curl（注意是 curl.exe），写成一行
curl.exe -sS https://ark.cn-beijing.volces.com/api/v3/models -H "Authorization: Bearer 你的key"

# 二、用 PowerShell 原生的写法
$k = "你的key"
Invoke-RestMethod https://ark.cn-beijing.volces.com/api/v3/models -Headers @{ Authorization = "Bearer $k" } | ConvertTo-Json -Depth 5
```

返回的清单里挑一个填进 `ARK_MODEL`。响应大概率是 OpenAI 那套 `{"data":[{"id":...}]}`
的形状，真拿到之后照实际字段读，别照这句猜。

## 环境变量在哪填

Cloudflare Pages 项目 → Settings → Environment variables → **Production**：

| 变量 | 值 |
|---|---|
| `ARK_API_KEY` | 方舟的 API Key |
| `ARK_MODEL` | 上面那两种之一，必填 |
| `ARK_BASE` | 可选，换区域或本地联调才填 |

**存完必须重新部署一次。** Pages 的环境变量只对之后的部署生效，存完不重部署，
跑着的那一版仍然读不到，从外面看跟没配一模一样。Deployments 页面点最新那次的
Retry deployment，或者往生产分支推一次。

配好了这样确认：

```bash
curl -sS https://fangtuo.top/api/plan
# {"configured":true,"has":{"key":true,"model":true}}  ← 齐了
```

PowerShell 里换成 `curl.exe -sS https://fangtuo.top/api/plan`，或者干脆浏览器打开
https://fangtuo.top/api/plan 。

`has` 只报变量在不在，不报值。

## 报错怎么查

失败一律回 HTTP 503 加一个 `reason`，学生看到的只有那句友好话。

```bash
curl -sS -X POST https://fangtuo.top/api/plan \
  -H 'Content-Type: application/json' -d '{"byModule":{}}'
```

PowerShell 版本（单引号里的 JSON 在 PowerShell 里会被吃掉引号，所以用这个写法）：

```powershell
Invoke-RestMethod https://fangtuo.top/api/plan -Method Post -ContentType 'application/json' -Body '{"byModule":{}}' -SkipHttpErrorCheck
```

| `reason` | 意思 | 去哪修 |
|---|---|---|
| `auth` | 401/403，key 不对或过期 | 方舟控制台重建 API Key |
| `model_not_found` | 404，名字写错（多半是漏了版本后缀） | 用上面那条 `models` 接口对一下 |
| `model_not_open` | 404，名字对但没开通 | 控制台「开通管理」里激活这个模型 |
| `quota` | 429，限流或欠费 | 看账户余额和 QPS 配额 |
| `network` | fetch 直接抛，多半是出不去 | Cloudflare 边缘到境内那一跳，见下 |
| `bad_output` | 模型返回的顺序没有一条落在站上的知识点上 | 看 `functions/_plan.js` 的提示词 |
| `upstream_NNN` | 方舟回了别的状态码 | 按 NNN 查方舟文档 |

**失败不要改回 502。** Worker 返回 502 时 Cloudflare 用自己的纯文本错误页
（`content-type: text/plain`，内容就是 `error code: 502`）把响应整个换掉，
接口那句 JSON 一个字都到不了前端，线上出事只能靠猜。503 能正常送达。

## 还没验过的一件事

Cloudflare 的边缘节点到火山引擎（境内）这一跳，只有真配齐之后打一次才知道通不通、多慢。
本地和容器里直连是通的（`ark.cn-beijing.volces.com` 回 401 而不是连接失败），
但那不能代表 Cloudflare 的出口。

如果配齐之后 `reason` 一直是 `network`，退路是把这个接口挪到境内的函数服务上，
前端不用改，只改 `assets/plan.js` 里那个 `API` 常量。
