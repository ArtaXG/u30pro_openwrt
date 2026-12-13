# 屏幕物理切卡误报失败（2026-12-14）

U30 Pro，MU5358 board 3，运行 6.12.94-u30pro-p1。内置卡与外置卡共用
slot 0，由 `psim_select` 选择；本次未改变 AT owner、射频权限或启动顺序。

实机屏幕操作的系统调用确认：`printf '%s\n' "$value"` 在该调用环境下
分开写数值与换行。数值写入成功，随后只含换行的 sysfs 写入返回 EINVAL：

```text
writev(psim_select, ["1", ""], 2) = 1
writev(psim_select, ["", "\n"], 2) = -1 EINVAL
```

因此卡源实际已改变，控制器却报告 `physical_mux_write_failed`；回退同样
失败，保留 `u30pro-switch-incomplete` 后，屏幕和网页均禁止继续切卡。
不能通过清除标记或无条件忽略写入错误修复。

共享物理卡控制器改为 `printf '%s' "$value"`，只写合法的单字节数值。
保留写入失败处理、GPIO 回读、原厂 SIM 断电／上电顺序及事务回退。
不修改内核驱动、不加延时或重试、不引入运行时 Python 依赖。

实机临时诊断程序已撤换回正式控制路径；修正版经屏幕动作使用的后台入口
切换外置卡成功，系统调用仅写入一个字节，SIM、射频和 WAN 恢复正常。
最终屏幕点按验收与后台入口验证分开记录，不能相互替代。
修正版热部署后，用户再次通过屏幕切卡并确认正常。

离线回归新增 `test_external_mux_writes_only_the_numeric_value`，在可用的
POSIX shell 下覆盖外置／内置往返、写入字节及事务标记清理。构建和普通／
差分更新继续使用原有 overlay 文件路径，无新增安装步骤。

离线结果：U30 Pro 卡源测试 16 项通过；F50 Pro 卡源、共享射频确认及
SIM／射频瞬时通信失败恢复测试共 35 项通过。
