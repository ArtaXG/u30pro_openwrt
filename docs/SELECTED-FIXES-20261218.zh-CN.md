# 2026-12-18：选定问题修复与屏幕英文支持

本轮修改源码并完成离线检查；本次提交不包含新固件 ZIP，也未部署设备。更新记录见 [changelog](CHANGELOG-20261218.zh-CN.md)。

## 修复范围

| 来源 | 实现 |
| --- | --- |
| [#20](https://github.com/kanoqwq/u30pro_openwrt/issues/20) | 复用已修正的 MU300 流量表单；读写显式绑定表单 slot，拒绝旧响应覆盖新卡，保留同卡未保存编辑，确认弹窗期间换卡仍只操作确认的原卡 |
| [#6](https://github.com/kanoqwq/u30pro_openwrt/issues/6) | 小范围调整：退出的失败事务不永久禁用选卡；保留 pending-route 和失败诊断标记，手动重试仍经过原有互斥锁、AT owner、物理卡与 RF 顺序。相同目标但仍有 pending-route 时重新完成该路由，不把它误判为无操作。没有新增守护、周期重试或 CP 重启 |
| [PR #18](https://github.com/kanoqwq/u30pro_openwrt/pull/18) | 采用首次初始化标记保护 LAN、APN、时区、语言、主题和用户网络策略；保留必要的增量 USB 租约／防火墙入口 |
| [#21](https://github.com/kanoqwq/u30pro_openwrt/issues/21) | 保留 phy0 等 radio 属性，出厂 AP 改为可识别的未初始化模板；导入凭据成功提交后才写标记；独立 UCI 参数支持单引号等字符；保留 AIC AP 原有选项；Android SSID／密码一次 XML 解码，首次导入使用 CN 而非 TR |
| [PR #19](https://github.com/kanoqwq/u30pro_openwrt/pull/19) | U30 Pro 接入 ucode 电池保护，复用 battlog 既有采样与 ubus 事件；F50 Pro 不启用。0% 且确定无充电时正常关机，接电、PD 瞬态或未知读数不误判。已从连接的 U30 Pro 原厂 B 槽模块及内核配置核实 UVLO：+120 mV、5 次、800 ms；关机电压动态读取本机 DT |
| [PR #22](https://github.com/kanoqwq/u30pro_openwrt/pull/22) | 完整构建入口准备 uhttpd，显式传入选定的 uhttpd_apks 路径，保留未变缓存复用 |
| [PR #23](https://github.com/kanoqwq/u30pro_openwrt/pull/23) | 采纳屏幕中英文方案；语言跟随 LuCI，出厂中文不变；修正 PR 测试的默认语言冲突；动态格式保持 printf 类型；SSID、短信、套餐和插件名不被误翻译；服务 reload 与原生来源摘要已更新 |

#8 的 AIC 总线问题、#3 温度告警未修改。SIPA #577 不应用到 Pro。

## 六轮离线回归记录

这些是按风险划分的六轮检查，不是六次完整硬件验收。均使用正式源码；设备、调制解调器与真实关机均未操作。

1. **流量 RPC 与浏览器**：Pro、MU300、E5 的真实 common.js／traffic.js；390/1280 像素、独立套餐及计数、旧响应、编辑、清空确认；Pro/MU300 另覆盖自动跟随上网卡时的旧表单和确认竞争，全部通过。
2. **首次安装／保留配置**：Pro 6 项 defaults、16 项 package state、24 项 public build；真实 UCI 的第二次运行保留修改后的配置。MU300 6 项 defaults 通过，F50 55 默认亮度保留。E5 已有独立配置标记，源码核对无需重复修复。
3. **选卡与失败恢复**：18 项 U30 Pro、27 项 F50 Pro 离线用例通过；覆盖板型、卡源组合、失败回退、手动关闭 WAN、单 RF 选择及 orphan pending-route 重试；不加入新 AT reader 或改动控制通道。
4. **电池 RPC／事件及故障**：最终 13 项通过，包括真实 ubusd 派发、日志写入失败仍通知保护、一次且仅一次关机请求、接电 0%、PD 硬复位、读数缺失、F50 Pro 排除及启动链接。关机动作为离线计数器，没有让实机关机。
5. **屏幕语言与原生渲染**：5 项翻译／真实 C 渲染检查、17 项导航、3 项屏幕切卡、3 项 SIM 状态检查通过。正式 u30pro-runtime.py 已构建并检查变更的 ARM64 屏幕程序与源码 receipt；原生来源检查通过。
6. **普通更新、差分与回滚**：3 项实际交付用例通过；覆盖首次引入、后续更新、回滚及重放，保留两卡流量、用户语言／主题、屏幕设置、壁纸及插件数据；5 项无线配置保留、实际 OTA 无线配置保留、真实 UCI 热点导入及 Android XML 解码通过。

主矩阵日志：`out/build-logs/20261218-143553-pr-review-complete-482/command.log`。
最终电池事件与更新交付结果：`out/build-logs/20261218-151118-selected-fixes-final-54495/command.log`。
最终导入、MU300 差异与源码检查：`out/build-logs/20261218-151323-selected-last-checks-57065/command.log`。
这些日志包含先前失败的夹具结果时，以后续针对修正后的用例结果为准；不把跳过当通过。原矩阵的一项无关 hostapd 容器测试因未指定 MU300_WRT_IMAGE 跳过。

## 边界

U30 Pro 低电量实际放电验收尚未做；UVLO 参数已由该机原厂 DT、模块反汇编与内嵌内核配置核实，读取过程未修改设备。详见 U30PRO-LOW-BATTERY-20261217.zh-CN.md。功能、交付和构建回归为离线结果，不宣称硬件验收。

MU300／E5 的 SIPA #577 按维护者最后要求采纳社区证据，未进行本地功能或性能测试；未修改已接入的 U30 Air。

UVLO 最终边界／事件回归：`out/build-logs/20261218-154050-pro-uvlo-evidence-57978/command.log`（13 项，无跳过）。
`out/build-logs/20261218-154151-pro-uvlo-delivery-58246/command.log`：UVLO 适配更新后的普通更新、差分及回滚 3 项全部通过。

提交前复核：`out/build-logs/20261218-154721-precommit-review-58738/command.log`，114 项离线用例全部通过，无跳过；另通过桌面/手机双卡浏览器回归。
