# 共享图夹换图调度

用业务语言重述的问题：几间教室共用一个容量有限的样图图夹。获批摆位家族各有一张拟合样图和
原半径，摆位只有落在同家族样图半径内才算「有图可照」。从夹中现有样图起，每次只取出或放入
一张，超容量拒绝放入；已开课的摆位全程得有图（该家族样图被锁定，不能取出）。开课与换图按
登记先后统一处理，从实际留下的图接着排。要求给出**最少换图张数和换图顺序**。

## 形式化模型

- 图夹容量 `capacity = K`，初始样图集 `C0`（`|C0| <= K`）。
- 事件流是按 `seq` 排序的开课登记，每条含家族 `f`（半径外为 `None`）和开课时长 `duration`。
- 登记 `f` 时：
  - `f is None` 或夹满且所有样图都被开课锁定 → 拒绝，图夹不变；
  - `f` 已在夹中 → 直接照图，并把 `f` 锁定到本登记开课结束；
  - 否则必须放入 `f`（计 1 张）：夹有空位直接放入；夹满则先从**未锁定**样图中淘汰一张。
- 目标：最小化放入次数，并回读完整换图顺序。

## 算法：带锁定约束的 Belady 贪心

缺图且夹满时，在未锁定样图中淘汰「下一次使用时刻最晚」者（永不复用视为无穷远；
同值按家族名确定化）。经典 Belady 对分页缓存最优；锁定项在开课期间本就不可淘汰，
把它们移出候选不改变交换论证——任何提前淘汰更急用图、留下更晚才用图的方案，都可在
不增加放入次数、不触碰锁定图的前提下交换两者而不更差。因此贪心给出最少放入张数。

## 目录

```text
experiments/
├── image_folder/
│   ├── coverage.py    # 半径覆盖判定（含边界）、按距离/半径之比选家族
│   ├── scheduler.py   # 锁定 + Belady 调度，输出 Swap/Rejected/Schedule
│   └── pipeline.py    # 摆位坐标 -> 家族判定 -> 调度的端到端入口
├── tests/
│   └── test_scheduler.py  # 单测 + 3000 例对暴力状态枚举的穷举对照
├── verify_greedy.py   # 独立的早期验证：4000 随机小例，贪心 vs 暴力 DP
└── demo.py            # 六教室、容量 3 的端到端演示
```

## 运行

```bash
python3 -I /workspace/experiments/demo.py
python3 -I -c "import sys, unittest; sys.path.insert(0, '/workspace/experiments'); \
  unittest.main(module='tests.test_scheduler', verbosity=2)"
```

## 回读字段

- `Schedule.swap_count`：最少换图张数（放入次数；取出不单独计张）。
- `Schedule.swaps`：换图顺序，每条含登记序号、取出家族（空串表示空位放入）、放入家族和原因。
- `Schedule.accepted / rejected`：接受与拒绝的登记；拒绝原因分
  `no_family_sample_in_radius`（半径外无图可照）和 `folder_full_all_pinned`（夹满且全锁定）。
- `Schedule.final_images`：图夹最终实际留下的样图。
