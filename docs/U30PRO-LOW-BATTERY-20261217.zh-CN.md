# U30 Pro 低电量关机（2026-12-17）

U30 Pro 启用公共的 `unisoc-battery`。F50 Pro 没有电池，不启用。
判断规则和原厂依据见 [低电量原厂对照](LOW-BATTERY-STOCK-20261018.zh-CN.md)，这里只写 Pro 的差异。

**保护程序已完成离线测试；2026-12-18 已只读核对连接的 U30 Pro 原厂分区与设备树，未部署保护程序、未做放电关机验收。**

## 改之前

Pro 镜像带着 `unisoc-battery` 的文件，但打包脚本没有启用它，服务、hotplug 入口和适配也都只认 `u30air`。
Pro 内核没有 charger-manager，充电和电量计驱动没有关机调用，温控只在 SoC 115 °C 时关机。
所以电量耗尽时系统会一直运行到硬件断电。

`native/` 里的 `u30pro-safety` 仍不进镜像：它的 3%、3.35 V 和温度阈值是自定的，另开轮询，
并且用 `charge_behaviour` 暂停和恢复充电，会和 `mu300-charge` 抢同一个开关。

## Pro 的适配

| 项目 | 做法 |
| --- | --- |
| 机型 | 平台标记 `u30pro` 且 `/etc/mu300/model` 为 `u30pro`；F50 Pro 平台标记相同，靠产品名排除 |
| 临界状态 | 不用驱动的 `capacity_level`：`u30pro-ump965x-fgu.c` 在低于 5% 时就报 Critical，不看是否在充电，不是原厂 HAL 的关机决定。改用 Android 对没有该状态的电池的规则：0% 且不在充电 |
| 充电状态 | 电量计没有 `status`，读 `u30pro-charger-master` |
| 接着外部电源 | 充电芯片有输入，或 Type-C 受电端接着时，只认“充电中”，其他状态按“未定”处理，等下一次事件。开始充电的瞬间会报“已满”，PD 硬复位时输入会丢失约 2 秒，用户暂停充电时报“未充电”，都不等于拔线。外部电源存在时不因电量百分比关机；持续欠压仍按下面的原厂规则保护，不因插电而豁免 |
| 持续欠压 | 本机原厂模块确认 +120 mV、5 次、800 ms、低于 3.40 V 继续复查；关机电压从每台设备自己的 DT 读取，本机为 3.10 V。参数缺失时告警并保留 0% 保护，不臆造电压。U30 Air 原有保护保持不变 |
| 事件来源 | 电量计不发电量或电压变化的内核事件。`u30pro-battlog` 本来就每 10 秒读一次，读数时顺带发 `unisoc.battery`；在写记录之前发，磁盘写满也不影响。没有新增轮询，没有改内核 |

关机仍是正常的 `/sbin/poweroff`。

## 还没有证实的

- 电量计 0% 的准确性，以及与 Pro 原厂实际关机时机的对应关系，仍需实机对照。
- 真实放电到关机、低电量时带充电器开机、PD 硬复位时的行为。

## 有实机时要看的

1. `ls /etc/rc.d | grep unisoc-battery`，`logread | grep battery-guard`：服务在运行。
2. `hexdump -C /sys/firmware/devicetree/base/charger-manager/cm-shutdown-voltage`：记录实际值。
3. 先试低电量插着充电器开机：不应关机。0% 附近充电时重新协商 PD、暂停充电后仍接着电源，也不应关机。
4. 拔掉充电器放电到 0%：日志出现 `requesting orderly poweroff`，设备关机并保持关机。记下关机时的 `voltage_now` 和 `voltage_ocv`，
   原厂百分比和电压的对应关系仍需比较，不能只凭一次高于 3.4 V 的读数认定电量计错误。

## 2026-12-18：这台 U30 Pro 自身的只读证据

当前产品标记为 u30pro，运行内核为 6.12.94-u30pro-p1。读取 Android B 槽
vendor_boot_b 的原厂 DTB、ramdisk 和 boot_b 内核，没有写分区、改设置、切系统或重启。
原厂 DTB 前有 64 字节包装。关键属性与运行设备树逐项相同：

| 参数 | 本机值 | 依据 |
| --- | --- | --- |
| 关机电压 | 3100000 µV | charger-manager/cm-shutdown-voltage |
| 电池设计最低电压 | 3450000 µV | battery、battery1/voltage-min-design-microvolt；不是关机阈值 |
| 普通监测周期 | 15000 ms | cm-poll-interval；不是 UVLO 复查间隔 |
| 欠压计数偏移 | +120000 µV | 原厂 cm_uvlo_check_work，0x4760–0x4768 |
| 连续计数 | 5 次 | 0x478c |
| 继续复查窗口 | voltage < 3400000 µV | 0x47c0–0x47c8，比对 3399999 |
| 复查延时 | 200 jiffies = 800 ms | 0x47e0；本机原厂内核内嵌配置 HZ=250 |

电压不高于“关机电压 + 120 mV”才累计，高于它则清零。达到 5 次后，
四舍五入后的 SOC 不高于 1%，或电压不高于关机电压，进入原厂欠压处理。
读取失败不是一个 0 V 样本。原厂此函数没有充电豁免。

模块 sprd-charger-manager.ko 的 vermagic：
`6.6.98-android15-8-g3cb7658a4268-dirty-ab20260203.005522-4k`。
同一 B 槽 boot 内核的版本串：`6.6.98-android15-8-g9a8b79fdfb2e-ab14559829-4k`，
构建时间 Tue Dec 9 15:23:06 UTC 2025。两串分别记录，不据此推断不兼容。
模块 SHA256：`ab2d81d75865524fd86043549bb58a50e7fd2cdaa6ac5d3510bef4aa85ea1499`。
这些版本、地址和摘要仅用于证据复核，未添加任何运行时版本或哈希白名单。

cm_shutdown_handle 的 mode=2 路径上报容量 0 并通知 power_supply，mode=1 直接关机；
没有把本机未追踪含义的全局开关或 mode=0 猜成充电判断。
移植复用已有 ucode 正常 poweroff 入口、既有采样事件和 800 ms deadline timer。

离线新增验证：电压等号边界、五次计数、改变设备树阈值、缺失/损坏属性、
充电但持续欠压、0% 接电和 PD 瞬态、真实 ubusd 通知、写日志失败、F50 Pro 排除。
13 项通过，日志：out/build-logs/20261218-154050-pro-uvlo-evidence-57978/command.log。
这仍不代表电量计精度或真实低电压关机已完成硬件验收。
