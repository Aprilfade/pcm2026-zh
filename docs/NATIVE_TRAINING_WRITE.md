# PCM 2026 个人训练排程写入取证

2027-01-01，仅离线静态分析。**没有足够直接证据支持在 Dashboard 回写完整 program。** 原生单周编辑有据，但存储列不是已证实的热加载入口。

【直接】样本及地址域（下文地址均十六进制）：

- `build/pcm_cxe_chk.bin` SHA256 `3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`；VM 偏移加 F1380 得文件位置。按 `supermod/vm_asm.py:decode_linear` 解码 47EA6D 字节，共 845179 条。只计边界上的 `0F + u32le EXT + u16le argc`。
- `build/original.dll` SHA256 `da0188c3eaeb6d7321b80de380fd2bf518ee185dbf0eef1840eb1efbe0a5370f`，与 `build-fix-27476508/GameCyclingDLL_Master.original.dll` 的 .text/.rdata 逐字节一致。不同于历史 26869579 索引整件散列；按本地 PE 独立反汇编，RSDS `35c633fb-40c2-4b97-a168-d33a3331c43c/1`，符号参照 `build/phase151_dll_symbols.json`。代码 RVA 减 C00、只读数据 RVA 减 1200 得文件偏移。

## 调用契约

- 【直接，任务给定】`DYN_procyclist` 表选择器 `0xDAFF`，字符串 `value_bitfield_training` 为 `0xDA08`。编解码见 `supermod/modules/training_assist.py`。
- 【直接】下表各行均为直接证据。CHK 名称文件偏移对应 `GameManager_` 前缀；DLL `VM_CMemory::LinkExternalFunction` 以 R8 名称、R9 包装器注册（首条 F4AD1/F4ADB/F4AE2，间隔 1F）。参数按 `Net_CArgument::Get_i32Value` 读取顺序，全部 i32，日期为 YYYYMMDD（EDACA CheckDate、EDAD3 起拆年月日），槽下标从 0 开始。

|EXT / 名称偏移 / 包装器 RVA|名称后缀与实参|argc × 次数 / VM 调用例|原生取证 RVA|
|---|---|---|---|
|1297 / 62434C / ED050|eGetProcyclistTrainingBlock(日期)|1 × 6 / 33245C|ED0B6 取参，ED1B0 eGetBlock|
|1298 / 6243B4 / ED250|iGetProcyclistTrainingBlockNbTimeSlot(日期)|1 × 2 / 3326BE|ED2B8 取参，ED3BF 按周求槽数|
|1299 / 624428 / ED530|eGetProcyclistTrainingTimeSlot(日期, 槽下标)|2 × 3 / 332776|ED598、ED62E，ED6AB 取周，ED6DC 读字节|
|1300 / 624494 / ED800|eGetProcyclistTrainingCopyTimeSlot(块类型, 槽下标)|2 × 2 / 41BA2F|ED868、ED873，ED8E0 检查 0..4，ED8F6 按类型匹配副本，ED932 读槽；首参不是日期|
|1301 / 624504 / EDA40|SetProcyclistTrainingBlock(日期, 块类型)|2 × 2 / 4149B2、416570|EDAA8、EDB3E，EDBE6 检查 0..4，EDC18 bCanSetBlock，EDC53 调 SetBlock(461BE0)|
|1302 / 62456C / EDD30|SetProcyclistTrainingTimeSlot(日期, 槽下标, 槽值)|3 × 2 / 41C6B8、41D1BF|EDD8C、EDE22、EDE2E，EDEA5 检查 0..12，EDEB3 取周，EDEDF 检查槽界，EDEE4 写字节|

【直接】4149B2 `0f150500000200` 前为 EXT 1241 的日期结果和 global[24FC]=3；41C6B8 `0f160500000300` 前为日期、下标和 global[24FF]=0。六个包装器的 GetTrainingData 调用分别在 ED19F、ED3A1、ED68D、ED8D2、EDBD5、EDE8C；查的是训练对象，不是直接读写 DA08。例 EDE76/EDE82 取 `GetUserConfig(410C)`，4608C0 在 Training+230 的树按键查找，返回节点+28 或空。主周向量在对象+0，步长 20，副本向量在 +18。

## 行定位与写入

- 【直接】`supermod/vm_asm.py:334` 的单列 `218 Join(db, selector)` 返回 Join 句柄，不在 Join 里传行。`248 Join_szSet(handle:i32, mode:i32, rowArg:i32, text:string)` 共 47 处全为 4 参（93F7F `0ff80000000400`）。DLL 7D5A99 比较 4，7D5AD0 至 7D5AF2 取三整数一字符串，7D5AFF GetJoin，7D5B23 Access(EDX=rowArg,R8D=mode)，有效列且行非 -1 才在 7D5B3E SetStringData。返回的 0 不能证明成功。
- 【直接】普通数据表：7BBD9E → GetRow → 7BB54A 虚槽 +80，数据表虚表文件偏移 C3C1E0。7DBFD7 模式 0 直接用索引，模式 1 经 7DC02F 虚槽 +130 调 GetIndexFromKey(7DC550)。`config_tweak.py:63` 用 `(global[281]=0,0)` 取首行；`ji/si_col/sz_col` 固定 `global[282]=1`，不能把 key=0 当首行。
- 【直接】`Create_ProCyclist` VM 40375A/40376C 用 DAFF 调 AddRow，返回值放 frame[6]，403793/4037C0 按模式 1 用该键写 DA04。DLL 1437AD/1437B4/1437DB 以 `DYN_procyclist_fkIDcyclist`、DA04、目标 BFF 检查外键。原生 DA08 读写两端都用模式 0、索引 0（下节）。【未解决】主键列名，不能把外键或 410C 配置值当作该表主键；首行也不证明任意数据库只有一行。

## 消费与重算

- 【直接，历史索引】`docs/NATIVE_RESEARCH_DIGEST.md:757,1436` 指向 `CFitnessProfile_ProCyclist::ComputeTrainingProgram` (0x1F5630) 和 `ClearTrainingProgram` (0x1F5D20)。
- 【直接】CHK globals[4AB] 文件 2590 为 `(2,DA08)`；代码内无 `08 da 00 00`，无 `02` 读取该 global。12 处 `48 ab 04 00 00` 非 global 取值。DLL 四字节值仅见文件 142D18（注册）和 C695C0（常量池 RVA C6A7C0）。后者两处 RIP 引用如下：
- 【直接】`Training::NotifyLoadGame` 459E48 限模式 2，459E61 取配置，459FB3 加载常量，459FF6 AddJoin，45A056/59 清零模式与行，45A05E Access → 45A066 GetStringData → 45A073 DecodeTraining(463740)，45A08B 起替换主向量。扫描 .text 对 DecodeTraining 的 E8 直调仅此一处。
- 【直接】`Training::NotifySaveDbServer` 45A11A → `CProCyclistTrainingData::Save` 461460，4614BC 同一常量，46153F EncodeTraining(4642A0)，461562/65 清零模式与行，46156A Access → 461585 SetStringData。4615E0 另行 EncodeCopyTraining。对照 `build/research_notes/2026-12-31_农场1k篇报告可用Mod成果核实速查.md:31`。
- 【直接】`ProCyclist_Training_OnClickId` 不同分支 41C3D8/41C448 分别调 1306/1307，EE928/EEA28 尾跳上述体能方法。Compute 在 1F5658 先 Clear，1F5C3F/1F5C88 写块；Clear 自身在 1F5FA1 写块。两者均非 DecodeTraining。VM 410000 至 41FFFF 未见 EXT 177 `Database_SendSynchronization`，DLL 7D0DF5 调数据库同步。
- 【强推断】Dashboard 单改列可能在下次保存被旧向量覆盖；不能把同步当热加载，也不应追加 Compute/Clear，可能改掉计划。【未解决】未见训练编辑必须显式同步的证据，也未排除间接通知。

## 交付判定

【直接】3330F8 是 `New_Main_Page_Dashboard`，不是读档回调。1301 的 SetBlock 可再次调用内部 SetBlock（461CC9 等），461AB8 按技能取槽数，461AC3 resize。1302 只改已有槽。能编码 `B0000I0` 不证明当前车手可接受这两组。

【未解决】只交笔记。下一步静态追踪 3330F8 调用者、模式守卫及读档先后，查 DA08 写后是否有通知重入解码；若走对象接口，沿 414828/4161FA 的周起点、1241 日期计算和 461BE0 邻周分支，证明首组对应日期、合法周范围、技能槽数、拒绝时如何避免半写及重复打开覆盖。未闭合前不注册规划器。
