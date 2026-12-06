"""端到端演示：六间教室共用一个容量 3 的图夹，按登记先后排换图。

直接运行：python3 -I demo.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from image_folder import FamilySample, schedule_placements


def main():
    # 上游拟合获批的家族样图：中心为稳健缩放后的四维摆位特征，半径为家族适用半径。
    samples = [
        FamilySample("T1", (1.0, 1.0, 1.0, 0.2), radius=1.5),
        FamilySample("T2", (4.0, 4.0, 3.0, 0.6), radius=1.2),
        FamilySample("T3", (8.0, 7.0, 6.0, 0.9), radius=2.0),
        FamilySample("T4", (12.0, 2.0, 9.0, 0.4), radius=1.0),
    ]
    # (登记序号, 教室, 摆位坐标, 开课时长)；有一个点落在所有半径之外。
    events = [
        (0, "room-1", (1.2, 1.1, 1.0, 0.25), 5),  # T1 开课，全程锁定
        (1, "room-2", (4.1, 4.0, 3.1, 0.55), 1),  # 空位放入 T2
        (2, "room-3", (8.2, 7.1, 6.0, 0.90), 2),  # 空位放入 T3，夹满
        (3, "room-4", (4.0, 4.2, 3.0, 0.60), 2),  # 又是 T2，夹里有图直接照
        (4, "room-5", (20.0, 20.0, 20.0, 5.0), 1),  # 无家族样图在半径内 -> 拒绝
        (5, "room-6", (1.0, 1.0, 1.1, 0.20), 1),  # T1 仍在夹中
        (6, "room-2", (12.1, 2.0, 9.0, 0.42), 1),  # 缺 T4；T1 锁定，T3 将来不再用 -> 淘汰 T3
    ]
    result = schedule_placements(capacity=3, initial_images=["T1"], samples=samples, raw_events=events)

    print(f"最少换图张数（放入次数）: {result.swap_count}")
    print("换图顺序:")
    for swap in result.swaps:
        take_out = "—（夹有空位直接放入）" if not swap.out else f"取出 {swap.out}"
        print(f"  登记{swap.seq}: {take_out} -> 放入 {swap.in_family}（{swap.reason}）")
    print("接受的登记:", result.accepted)
    print("拒绝的登记:")
    for rej in result.rejected:
        print(f"  登记{rej.seq} 教室{rej.room}: {rej.reason}")
    print("图夹最终留图:", sorted(result.final_images))


if __name__ == "__main__":
    main()
