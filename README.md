# 把手机上的 Shadowrocket 规则（sr_cnip_ad.conf）导入 Windows FlClash

> 适用：Windows 11 + FlClash 0.9.1（你机器上装的是 `0.9.1+2026101702`）。
> 最新稳定版是 `v0.9.6`（2026-12-15 发布），入口名称基本一致，本教程按 0.9.1 的界面写。
> 本目录里的文件就是为你的配置（策略组 `官网-dash.CyberT.org`）准备好的。

## 为什么不能直接导入

`sr_cnip_ad.conf` 是 **Shadowrocket 专用格式**（`[General]` / `[Rule]` / `[URL Rewrite]` / `[MITM]`），
FlClash 用的是 mihomo 内核的 YAML 配置，两者不通用。需要做三件事：

| 原文件内容 | 处理方式 |
| --- | --- |
| `[Rule]` 里 64,635 条 `REJECT` + 390 条 `PROXY` 规则 | 转成两个 mihomo **规则集（rule-provider）** 文件，放到一个能直链访问的地方（GitHub 仓库） |
| `PROXY` 这个目标名 | mihomo 里没有 `PROXY`，换成你配置里真实存在的策略组名 `官网-dash.CyberT.org` |
| `GEOIP,CN,DIRECT`、`FINAL,PROXY` | 写成普通规则：`GEOIP,CN,DIRECT`；末尾的 `MATCH` 沿用你原配置自带的 |
| `[URL Rewrite]`（google.cn 302 跳转）和 `[MITM]` 证书 | Shadowrocket 专有，FlClash 0.9.1 不支持，**不迁移**；去广告靠的是 REJECT 规则，不依赖 MITM，不影响效果 |
| `[General]` 里的 DoH DNS / ipv6=false | 不是分流规则，不必照搬；你的配置本身已关 IPv6、走 fake-ip + 223.5.5.5 |

转换后规则的匹配顺序和手机完全一致：
`PROXY 段（390 条）→ REJECT 段（64,635 条）→ GEOIP,CN,DIRECT → 原配置剩余规则（含局域网直连、末尾 MATCH 走代理）`。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `sr_cnip_ad_proxy.yaml` | 规则集：原规则 PROXY 段 390 条（14 KB） |
| `sr_cnip_ad_reject.yaml` | 规则集：原规则 REJECT 段 64,635 条（2.3 MB，已去重 34 条） |
| `flclash-extend-script.js` | 贴进 FlClash 的扩展脚本（约 50 行） |
| `convert.py` | 以后上游更新时，重新生成两个 yaml 用 |

---

## 第 1 步：把两个规则集文件放到 GitHub（只需做一次）

> 规则集必须有一个 http 直链。用 GitHub 仓库 + GitHub Desktop 最省事（你机器上已装 GitHub Desktop）。
> 仓库必须是 **Public**，否则 raw 链接取不到。

1. 打开 **GitHub Desktop** → 菜单 `File → New repository…`
   - Name：`flclash-sr-rules`
   - Local path：随便选一个目录（例如 `D:\flclash-sr-rules`）
   - 点 `Create repository`。
2. 把本目录里的 **`sr_cnip_ad_proxy.yaml`**、**`sr_cnip_ad_reject.yaml`**（以及 `convert.py`，方便以后更新）复制到刚建好的仓库文件夹里。
3. 回到 GitHub Desktop：左下角 Summary 填 `add sr_cnip_ad rules` → 点 `Commit to main` → 点 `Publish repository`。
   - **取消勾选 `Keep this code private`** → `Publish repository`。
4. 记下你的 GitHub 用户名，拼出两个地址（把 `<用户名>` 换成你自己的）：
   - `https://raw.githubusercontent.com/<用户名>/flclash-sr-rules/main/sr_cnip_ad_proxy.yaml`
   - `https://raw.githubusercontent.com/<用户名>/flclash-sr-rules/main/sr_cnip_ad_reject.yaml`
5. 浏览器打开第一个地址验证：能看到 `payload:` 开头、`- DOMAIN-SUFFIX,ampproject.org` 这样的行就对了（浏览器访问 GitHub raw 可能需要开着代理）。

## 第 2 步：在 FlClash 里新建扩展脚本

1. 打开 FlClash → 底部 **配置** 页 → 在**当前正在用的配置卡片上点右键**（触屏是长按）→ 菜单里选 **扩展**。
2. 在「扩展模式」里点 **脚本**（下方说明会变成“脚本模式，使用扩展脚本改写整个配置”）。
3. 点 **前往配置脚本** → 右上角 **+** → **从零开始**（也可以先把脚本改好，用「通过文件导入」选 `flclash-extend-script.js`）。
4. 把 `flclash-extend-script.js` 的全部内容粘贴进去。脚本开头两行已按你的仓库填好，**一般不用改**：
   - `PROXY_GROUP`：`官网-dash.CyberT.org`（你配置里的主策略组，名字要一字不差；想走「自动选择」就改成 `"自动选择"`）。
   - `RULES_BASE`：`https://raw.githubusercontent.com/Kaysen1233456/flclash-sr-rules/main`
     （如果 raw 地址下载不动，换成 `https://cdn.jsdelivr.net/gh/Kaysen1233456/flclash-sr-rules@main`）。
5. 填脚本名称（例如 `SR 分流规则`）→ **保存**。

## 第 3 步：启用脚本并应用

1. 回到「扩展」页 → 在「扩展脚本」列表里 **点选刚建的脚本**（右侧出现对勾）。
2. 返回上一页（退出扩展页时会自动应用配置）。
3. 保险起见，在 **仪表盘** 把开关关掉再打开一次。

## 第 4 步：验证是否生效

| 检查点 | 预期结果 |
| --- | --- |
| 配置详情里的规则数 | 从 **516** 变成 **519**（多了 3 条：两个 RULE-SET + 一条 GEOIP） |
| `%APPDATA%\com.follow\clash\profiles\providers\392287042970587136\rules\` | 出现两个新文件（约 14 KB 和 2.3 MB），说明规则集下载成功 |
| 访问 `https://ad.12306.cn` | 打不开（被 REJECT）；「连接」页里对应记录的规则是 `RuleSet(sr-cnip-reject)` |
| 访问 `https://www.google.com` | 正常打开；规则是 `RuleSet(sr-cnip-proxy)` |
| 访问 `https://www.baidu.com` | 正常打开，走直连 |

> 想直接看生成后的运行配置：打开 `%APPDATA%\com.follow\clash\config.yaml`，搜索 `sr-cnip-proxy` 应能搜到 `rule-providers` 和 `RULE-SET` 规则。

## 第 5 步：以后更新规则

上游（johnshall/Shadowrocket-ADBlock-Rules-Forever）每天 08:00 自动更新 `sr_cnip_ad.conf`。更新方法：

1. 在仓库文件夹里运行 `python convert.py`（不带参数会自动下载上游最新 conf，重新生成两个 yaml）。
2. GitHub Desktop 里 Commit → Push。
3. 让 FlClash 立刻重新拉取：**完全退出 FlClash** → 删除
   `%APPDATA%\com.follow\clash\profiles\providers\392287042970587136\rules\` 下的两个缓存文件 → 重新打开 FlClash。
   （不删也行，脚本里 `interval: 86400`，最多 24 小时后自动更新。）

## 常见问题

- **规则集一直下载不下来**：先确认仓库是 Public、raw 地址能在浏览器打开；脚本里已给规则集配了 `proxy: PROXY_GROUP`，会走代理去拉；还不行就把 `RULES_BASE` 换成 jsDelivr 地址（见第 2 步）。不想用 GitHub 的话，把两个 yaml 放到任意能直链访问的静态托管（对象存储、自己的服务器等），把 `RULES_BASE` 换成对应地址前缀即可，文件名保持不变。
- **想换走代理的策略组**：改脚本里的 `PROXY_GROUP` 一处即可（两条 RULE-SET 和 provider 的 `proxy` 都跟着变），保存后重新应用。
- **想回滚**：扩展 → 脚本 → 取消勾选该脚本（或扩展模式切回「标准」），返回即恢复原配置。
- **换了订阅/更新了订阅**：不用动，脚本每次都会套在新配置上；只有策略组名变了才需要改 `PROXY_GROUP`。
- **关于版本**：你装的是 0.9.1，最新稳定版 v0.9.6（2026-12-15）换了新内核 Concord，并修复了“规则/分组很多时打开卡顿”等问题。本方案规则集不写进配置本体，0.9.1 用着没问题；想升级去 GitHub Releases 下 `FlClash-0.9.6-windows-amd64-setup.exe` 即可，升级后扩展页入口不变。
