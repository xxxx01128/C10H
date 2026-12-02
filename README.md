# polli_relay.py — 把免费端点限流变成排队

## 为什么需要它

Hermes 一次 agent 任务会连续调 3–5 次模型（工具结果要回灌）。免费端点限「45 秒 1 次/IP」，
第 2 次调用必 402。中继做三件事：

1. 串行排队，上游请求间隔 ≥52s；
2. 相同请求体 SHA-256 命中缓存，重复调用不烧额度；
3. 402/429 自动等待重试（最多 180s）。

## 跑法

```bash
python3 polli_relay.py --port 8787 &
hermes chat --provider custom --base-url http://127.0.0.1:8787/v1 -q "..."
```

状态检查：`curl 127.0.0.1:8787/v1/stats`

## 实测

```
{"upstream": 11, "cache_hit": 3, "throttled_s": 689.2, "errors": 9}
```
11 次真实调用里有 689 秒纯排队 —— 这就是免费方案的隐性成本。

## 换掉它

拿到任何正常 API key（OpenRouter 等）后，删掉中继，把 `base_url` 指回官方端点即可，
Hermes 侧不需要改别的东西。这是 model-agnostic 的好处。
