# SurgeRules

本人自行维护的适配 Surge 的分流规则，每日自动更新，仅自用。

## 目录结构

```
rules/            分流规则（.list，供 Surge RULE-SET 订阅）
*.sgmodule        模块（保持根目录：Surge 安装模块时地址已固化，移动会断更新）
*.js              模块配套脚本（与模块同根目录，模块内以 URL 引用）
Anisette.json     杂项数据
vowifi-country-rules.yaml
.github/          GitHub Actions：上游规则每日/每周自动合并
```

新增规则一律放 `rules/`。`*.sgmodule` 与脚本留在根目录不动。

## rules/

| 文件 | 用途 | 更新方式 |
| --- | --- | --- |
| AI.list | AI 服务分流 | 每日自动合并 QuixoticHeart / ddgksf2013 / skk.moe / blackmatrix7 / VPSDance，保留自定义区 |
| Apple.list | Apple 服务分流 | 每日自动合并 QuixoticHeart |
| Emby.list | Emby 服务器 | 每日自动合并 blackmatrix7 |
| Global.list | Global 分流 | 每日自动合并 QuixoticHeart 的 gfw.list + proxy.list，去重，去掉已被现网 Global 之前列表覆盖的重复规则，保留自定义区 |
| Oracle.list | Oracle 云 | 每日自动合并 |
| PayPal.list | PayPal | 每日自动合并 blackmatrix7 + QuixoticHeart |
| Manga.list | 漫画站 | 手动维护 |
| APNs.list | Apple 推送 | 手动维护 |
| kraken+krak.list | Kraken / Krak | 手动维护 |
| 香港资产.list | 香港金融资产 | 手动维护（当前在 Surge 中注释掉） |
| 德国资产.list | 德国金融资产 | 手动维护 |
| 屏蔽微信热更新.list | 微信热更新拦截 | 手动维护 |

## 订阅地址

```
https://raw.githubusercontent.com/muktsoen/SurgeRules/main/rules/<文件名>
```
