// ============================================================
// FlClash 扩展脚本 · 让当前配置套用手机上的 Shadowrocket 规则 sr_cnip_ad
//
// 原理：规则本体放在你的 GitHub 仓库里，以 rule-provider（规则集）方式加载；
//       脚本只做两件事：注册两个规则集，把 3 条规则插到规则列表最前面。
//
// 用法：配置页 → 在配置卡片上点右键 → 扩展 → 扩展模式选「脚本」
//       → 前往配置脚本 → 右上角 + → 从零开始 → 粘贴本脚本 → 保存 → 勾选它
//
// 只需要改下面两行：
// ============================================================

// 1) 走代理的规则交给哪个策略组（名字要和「代理」页里的策略组完全一致）
var PROXY_GROUP = "官网-dash.CyberT.org";

// 2) 规则文件所在仓库的地址前缀（写到 main 分支为止，末尾不要带 /）
//    已按你的仓库填好；以后改了仓库名或用户名再改这里
//    如果 raw 下载不动，可换成：https://cdn.jsdelivr.net/gh/Kaysen1233456/flclash-sr-rules@main
var RULES_BASE = "https://raw.githubusercontent.com/Kaysen1233456/flclash-sr-rules/main";

function main(config) {
  var providers = config["rule-providers"] || {};

  // 原规则里目标为 PROXY 的 390 条（域名后缀 / 关键字 / IP 段）
  providers["sr-cnip-proxy"] = {
    type: "http",
    behavior: "classical",
    format: "yaml",
    url: RULES_BASE + "/sr_cnip_ad_proxy.yaml",
    path: "./sr_cnip_ad_proxy.yaml",
    interval: 86400,
    proxy: PROXY_GROUP
  };

  // 原规则里目标为 REJECT 的 64635 条（广告 / 跟踪域名）
  providers["sr-cnip-reject"] = {
    type: "http",
    behavior: "classical",
    format: "yaml",
    url: RULES_BASE + "/sr_cnip_ad_reject.yaml",
    path: "./sr_cnip_ad_reject.yaml",
    interval: 86400,
    proxy: PROXY_GROUP
  };

  config["rule-providers"] = providers;

  // 手机规则的三段结构：PROXY 段 → REJECT 段 → GEOIP,CN,DIRECT → 其余走代理
  // 末尾仍由原配置自己的规则兜底（含局域网直连、原 MATCH 等）
  var original = config.rules || [];
  config.rules = [
    "RULE-SET,sr-cnip-proxy," + PROXY_GROUP,
    "RULE-SET,sr-cnip-reject,REJECT",
    "GEOIP,CN,DIRECT"
  ].concat(original);

  return config;
}
