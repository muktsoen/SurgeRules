# module/

Surge 模块。**2026-12-06 起新增的模块一律放这里**；在此之前的老模块留在根目录不动，因为 Surge 安装模块时地址已固化，移动会断更新。

```
https://raw.githubusercontent.com/muktsoen/SurgeRules/main/module/<文件名>
```

| 文件 | 用途 | 依赖 |
| --- | --- | --- |
| `TestFlight-Relay.sgmodule` | TestFlight 中转，`storefront` 参数可选美区/国区/跟随设备 | `TestFlight-Relay-storefront.js` 需放在 Surge 配置目录 |

## 命名与约定

- 文件名用英文短横线，Surge 里显示的模块名写在 `#!name`。
- 需要用户选择的地方用 `#!arguments`，默认值写全，说明写进 `#!arguments-desc`。
- 参数全部经 `{{{名称}}}` 引用；删参数时把占位符一起删掉，不要留悬空引用。
- 模块配套脚本若放在仓库里，用锁定 commit 的 raw 地址引用，不用 `main`。

## 编辑方式

```
Surge → 模块 → 找到该模块 → 编辑（会弹出参数表）→ 改完重新启用
```
