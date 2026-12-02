# SurgeRules

本人自行维护的适配 Surge 的分流规则，每日自动更新，仅自用。

## 目录结构

```
rules/            分流规则（.list，供 Surge RULE-SET 订阅）
China.list        例外：留在根目录，见下方说明
*.sgmodule        模块（保持根目录：Surge 安装模块时地址已固化，移动会断更新）
*.js              模块配套脚本（与模块同根目录，模块内以 URL 引用）
Anisette.json     杂项数据
vowifi-country-rules.yaml
.github/          GitHub Actions：上游规则每日/每周自动合并
```

新增规则一律放 `rules/`。`*.sgmodule` 与脚本留在根目录不动。

**China.list 为什么在根目录**：这份列表约 131k 条、3.6 MB。改版时移到 `rules/` 后，Surge iOS 拉取新地址持续失败（external resources 报 `The file does not exist`，强制刷新后仍不加载，`match_rule` 无法命中），换回根目录旧地址立刻恢复。暂时保留根目录兼容地址，待查清 Surge 的拉取上限后再迁移。仓库内 `rules/China.list` 与根目录 `China.list` 内容相同，以根目录那份为准（同步脚本写根目录）。

## rules/

| 文件 | 用途 | 更新方式 |
| --- | --- | --- |
| AI.list | AI 服务分流 | 每日自动合并 QuixoticHeart / ddgksf2013 / skk.moe / blackmatrix7 / VPSDance，保留自定义区 |
| Apple.list | Apple 服务分流 | 每日自动合并 QuixoticHeart |
| China.list | 国内直连 | 每日自动合并 QuixoticHeart + VirgilClyne（根目录同名文件） |
| Emby.list | Emby 服务器 | 每日自动合并 blackmatrix7 |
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

China.list 例外，仍为 `https://raw.githubusercontent.com/muktsoen/SurgeRules/main/China.list`。
