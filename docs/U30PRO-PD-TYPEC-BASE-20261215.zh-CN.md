# PD 与 Type-C 寄存器基址一致性

日期：2026-12-15。来源：[ly-fv 的 PR #2](https://github.com/kanoqwq/u30pro_openwrt/pull/2)、
用户提供的另一台 U30 Pro 的 PD 调试记录截图，以及现有
[原厂策略记录](U30PRO-PD9-20261111.zh-CN.md)。

确认的源码缺陷：Type-C probe 已调用 `u30pro_pmic_typec_base()`，PD probe
却仍直接采用 `pd@e00/reg[1]`。在设备树保留 `0x300`、实际 UMP9651 A001
需要 `0x380` 的设备上，两条驱动访问的不是同一组寄存器。

用户提供的截图记录声称：ID low/high 为 `0xa001`／`0x9651`，将这台设备的
PD DT 基址改为 `0x380` 后建立 9 V PD/PPS 合约。这是外部实机证据；
本轮没有自行连接、修改该设备，也没有复验其充电温度／电流。

修复让 PD probe 调用与 Type-C 相同的已有 helper：

- UMP9651 A001 使用 `0x380`；
- 保留已有 UMP9360 B000 的 `0x300` 分支；
- 其他芯片／修订以及读取 ID 失败保留设备自己的 DT 值，不按机型名、固件版本或哈希拦截；
- 没有证据支持把所有 UMP9651 修订、其他 PMIC 都强行改为同一基址。

PR #2 的 Type-C 修正与完整快充策略此前已有实现，不重复引入其已撤回的
一次性 sysfs 写 PDO 服务。保持现有 charger-manager 的原厂配置解析、
OVP 升降压顺序、JEITA、限充、拔插恢复及 F50 Pro 无电池隔离。
这次只补 PD 的地址一致性，不改变 PDO 电压／电流策略。

`python3 tests/u30pro_pd9.py` 三组原生 C 回归通过，使用生产 probe 的实际
修正片段测试已知 ID、已经正确的 DT、未知修订、未知芯片及两次 ID 读取分别失败。
现有 PD admission／role／OVP 准备恢复及 IIO 电压返回契约回归同时通过。
原始来源摘要保留，修改后的文件摘要登记在 `devices/u30pro/adaptations.json`。

修复位于正式 kernel overlay，后续需重编共享 Pro 内核与配套模块并打包才会生效；
本轮没有完整内核编译或实机 PD 拔插验收。
