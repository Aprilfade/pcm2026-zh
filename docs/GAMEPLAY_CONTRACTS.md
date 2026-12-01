# 个人模式合同年限随机 1–5 年（DLL 补丁）

2026-12-02 实现并验证。适用于 Build 26869579（汉化版 DLL 基础上打补丁）。

## 原理

个人模式签约时，`GameProcess_Contract::OfficializeProcyclistTransfer`
（RVA 0x2d6050）把同一值写入合同两次（开始年和结束年都等于"当年+1"），
也就是固定 1 年合同：

```
0x2d6adf  45 33 c9        xor  r9d, r9d
0x2d6ae2  44 8b 45 84     mov  r8d, [rbp-0x7c]    ; 当年 + 1
0x2d6ae6  e8 ...          call DBS_CColumn::SetIntData
```

补丁把这处（第二处写入）改成跳到新增 `.gmext` 段里的注入代码：

```
push rcx / push rdx          ; 保存 SetIntData 需要的列指针和偏移
call Cym5Random::s_fn_poGetRandom   ; 0xc5b70，取随机数管理器
call CRandomUnique::GetRandom       ; 0x79a6b0，取 24 位随机数
imul eax, eax, 5
shr  eax, 24                 ; → 0..4
xor  r9d, r9d
mov  r8d, [rbp-0x7c]         ; 当年 + 1（合同开始年）
add  r8d, eax                ; 结束年 = 开始年 + 0..4 → 1..5 年
pop rdx / pop rcx
jmp  0x2d6ae6                ; 回去写合同
```

注意：**必须保存 rcx/rdx**，否则 SetIntData 会用被 RNG 覆盖的指针崩溃
（`EXCEPTION_ACCESS_VIOLATION` in DBS_CColumn::SetIntData, Process_Contract.cpp:568）。

## 用法

```powershell
# 打补丁（先退出游戏；备份自动生成）
.\.venv\Scripts\python.exe tools\patch_contract_years.py `
    --dll "D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll" `
    --site second --mode random

# 只验证写入点（固定 3 年，不调用任何函数，不会崩）
.\.venv\Scripts\python.exe tools\patch_contract_years.py --dll <dll> --site second --mode fixed --years 3
```

## 验证结果

- 固定 3 年版：签出 2029–2031（3 年）✅ 证明改的是结束年
- 随机版：签出 2029–2033（5 年）✅

## 已知风险

- 游戏更新 / Steam 校验文件会还原 DLL，补丁失效，需重新执行。
- 汉化安装器的 `Repair.cmd` 会从 payload 重装汉化 DLL，也会覆盖本补丁。
- 卸载汉化（`Uninstall.cmd`）会恢复原版 DLL，补丁一起消失（备份里没有补丁版）。
- 仅用于个人存档，未经过大量存档测试；签合同前建议先存档。

## 分发注意

发布包（`payload/GameCyclingDLL_Master.dll`）里目前**不含**该补丁。
如果要让其他人也获得"合同随机 1–5 年"，需要：
1. 对 payload 里的 DLL 执行同一补丁；
2. 更新 `payload/manifest.json` 的 `dll_after`；
3. 重新跑 `New-Release.ps1` 打包。
