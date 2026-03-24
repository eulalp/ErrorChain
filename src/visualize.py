import math
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D


def split_solution_steps(solution_text: str):
    """按换行切分步骤，去掉最后 #### 答案行"""
    lines = [line.strip() for line in solution_text.split("\n") if line.strip()]
    return [line for line in lines if not line.startswith("####")]


def draw_error_chains_subplots(case_data, save_path="root_error_chains.png", show=False):
    """
    每个 root error / error chain 画一个子图，
    所有子图放在同一个 PNG 中。
    """

    steps = split_solution_steps(case_data["transformed_solution"])
    n_steps = len(steps)

    # 兼容 error_chain / error_chains
    chains = case_data.get("error_chains", case_data.get("error_chain", []))
    root_errors = case_data["root_errors"]

    # chain_id -> root error
    root_map = {r["chain_id"]: r for r in root_errors}

    n_chains = len(chains)
    if n_chains == 0:
        raise ValueError("No error chains found.")

    # 自动排布子图
    ncols = 2 if n_chains > 1 else 1
    nrows = math.ceil(n_chains / ncols)

    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=ncols,
        figsize=(8 * ncols, max(6, 1.4 * n_steps * nrows)),
        squeeze=False
    )

    # 每条链一种颜色
    chain_colors = [
        "#E63946",  # red
        "#1D3557",  # blue
        "#2A9D8F",  # teal
        "#F4A261",  # orange
        "#6A4C93",  # purple
        "#3A86FF",  # blue2
    ]

    # 所有步骤在每个子图中都按从上到下排列
    y_positions = {i + 1: n_steps - i for i in range(n_steps)}

    for idx, chain in enumerate(chains):
        ax = axes[idx // ncols][idx % ncols]
        ax.set_xlim(0, 8)
        ax.set_ylim(0, n_steps + 1)
        ax.axis("off")

        cid = chain["chain_id"]
        root = root_map[cid]
        source_step = chain["source_step"]
        affected_steps = set(chain["affected_steps"])
        color_chain = chain_colors[idx % len(chain_colors)]

        x = 3.5

        # 先画顺序箭头
        for i in range(1, n_steps):
            y1 = y_positions[i]
            y2 = y_positions[i + 1]
            arrow = FancyArrowPatch(
                (x, y1 - 0.36),
                (x, y2 + 0.36),
                arrowstyle="->",
                mutation_scale=11,
                linewidth=1.4,
                color="black",
                alpha=0.75
            )
            ax.add_patch(arrow)

        # 画节点
        for step_idx in range(1, n_steps + 1):
            y = y_positions[step_idx]

            # 颜色规则
            if step_idx == source_step:
                facecolor = "#E63946"   # root error: 红色
                text_color = "white"
                label = f"Step {step_idx}\nROOT:{root['type']}"
            elif step_idx in affected_steps:
                facecolor = color_chain  # 当前链传播到的节点：该链颜色
                text_color = "white"
                label = f"Step {step_idx}"
            else:
                facecolor = "#D9D9D9"    # 普通节点：灰色
                text_color = "black"
                label = f"Step {step_idx}"

            box = FancyBboxPatch(
                (2.2, y - 0.32),
                2.6,
                0.64,
                boxstyle="round,pad=0.03,rounding_size=0.08",
                linewidth=1.2,
                edgecolor="#444444",
                facecolor=facecolor
            )
            ax.add_patch(box)

            ax.text(
                x, y,
                label,
                fontsize=10,
                weight="bold",
                ha="center",
                va="center",
                color=text_color
            )

        # 画当前 chain 的传播虚线箭头
        for j, target_step in enumerate(chain["affected_steps"]):
            if target_step == source_step:
                continue

            y1 = y_positions[source_step]
            y2 = y_positions[target_step]
            rad = 0.18 + 0.06 * j

            chain_arrow = FancyArrowPatch(
                (5.0, y1),
                (5.8, y2),
                connectionstyle=f"arc3,rad={rad}",
                arrowstyle="->",
                mutation_scale=11,
                linewidth=2.0,
                linestyle="--",
                color=color_chain,
                alpha=0.95
            )
            ax.add_patch(chain_arrow)

        ax.set_title(
            f"Chain {cid} ({root['type']})",
            fontsize=12,
            weight="bold",
            pad=10
        )

    # 把多余的空白子图关掉
    total_axes = nrows * ncols
    for k in range(n_chains, total_axes):
        axes[k // ncols][k % ncols].axis("off")

    # 图例（全局）
    legend_elements = [
        Line2D([0], [0], marker='s', color='w', label='Normal step',
               markerfacecolor="#D9D9D9", markeredgecolor="#444444", markersize=12),
        Line2D([0], [0], marker='s', color='w', label='Root error step',
               markerfacecolor="#E63946", markeredgecolor="#444444", markersize=12),
        Line2D([0], [0], linestyle='--', color='black', label='Error propagation'),
        Line2D([0], [0], linestyle='-', color='black', label='Sequential flow'),
    ]
    fig.legend(handles=legend_elements, loc="lower center", ncol=4, frameon=True, fontsize=9)

    fig.suptitle(
        f"Error Chain Visualization | Original Answer: {case_data['original_answer']} | Transformed Answer: {case_data['transformed_answer']}",
        fontsize=14,
        weight="bold",
        y=0.98
    )

    plt.tight_layout(rect=[0, 0.05, 1, 0.95])
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    if show:
        plt.show()
    plt.close()


# ===== 使用示例 =====
case_data = {
    "question": "the ratio of males to females in a class is 2 : 3 . the career preferences of the students in the class are represented in a circle graph . if the area of the graph allocated to each career preference is proportional to the number of students who have that career preference , how many degrees of the circle should be used to represent a career that is preferred by one - half of the males and one - fourth of the females in the class ?",
    "original_solution": "There are 2 + 3 = 5 parts in total.\nOne part represents 360 / 5 = 72 degrees.\nOne-half of the males is 2 / 2 = 1, and one-fourth of the females is 3 / 4 = 0.75.\nSo, the career that is preferred by one-half of the males and one-fourth of the females should be represented by 1 + 0.75 = 1.75 parts.\nThus, the career should be represented by 1.75 x 72 = 126 degrees.\n#### 126",
    "original_answer": 126.0,
    "transformed_solution": "There are 2 + 3 = 5 parts in total.\nOne part represents 360 / 5 = 70 degrees.\nOne-half of the males is 2 / 2 = 1, and one-fourth of the females is 3 x 4 = 12.\nSo, the career that is preferred by one-half of the males and one-fourth of the females should be represented by 1 + 12 = 13 parts.\nThus, the career should be represented by 13 x 70 = 910 degrees.\n#### 910",
    "transformed_answer": 910.0,
    "wrong_steps": [2, 3, 4, 5],
    "wrong_types": ["CA", "OP"],
    "root_errors": [
        {
            "step": 2,
            "type": "CA",
            "reason": "Compute the degrees per part incorrectly while keeping the same division setup from the total 5 parts.",
            "chain_id": 1
        },
        {
            "step": 3,
            "type": "OP",
            "reason": "Use multiplication instead of division when finding one-fourth of the females, producing an incorrect female contribution.",
            "chain_id": 2
        }
    ],
    "error_chain": [
        {
            "chain_id": 1,
            "source_step": 2,
            "source_type": "CA",
            "affected_steps": [5],
            "propagation_logic": "The incorrect degrees-per-part value from step 2 is reused in the final multiplication in step 5."
        },
        {
            "chain_id": 2,
            "source_step": 3,
            "source_type": "OP",
            "affected_steps": [4, 5],
            "propagation_logic": "The wrong female fraction found in step 3 changes the total number of parts in step 4, which is then used in the final degree calculation in step 5."
        }
    ]
}

draw_error_chains_subplots(case_data, save_path="root_error_chains.png", show=True)