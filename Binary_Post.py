# ============================================================
# 主要修改：
# 1. 采集反应时（RT），waitKeys 前调用 event.clearEvents() 避免按键污染
# 2. 逐试次增量保存数据，防止程序中途崩溃导致数据全部丢失
# 3. 支持 Escape 中止实验并保存已完成的数据
# 4. trial 顺序与左右呈现位置改为程序内随机化（不再依赖 pre_order / pre_side 列）
# 5. 读取 trial 文件后校验ev列是否完整
# 6. 新增练习试次（不计入正式数据）
# 7. 安全色/风险色映射按被试编号奇偶做被试间反转，平衡颜色偏好
# 8. 窗口改为全屏并按实际分辨率等比例缩放卡片布局
# 9. 实验结束后随机抽取一个正式试次，按真实概率兑现收益（incentive compatible）



# ============================
# 1. 导入库
# ============================

from psychopy import visual, core, event, gui
import pandas as pd
import numpy as np
import os
import random



# ============================
# 2. 被试信息
# ============================

info = {
    "participant": ""
}

dlg = gui.DlgFromDict(info, title="被试信息")

if not dlg.OK:
    core.quit()

participant = info["participant"]

if participant.strip() == "":
    print("被试编号不能为空")
    core.quit()



# ============================
# 3. 文件路径
# ============================

trial_file = os.path.join("trial", "trial_post.xlsx")

save_folder = "data"

if not os.path.exists(save_folder):
    os.makedirs(save_folder)

save_file = os.path.join(
    save_folder,
    participant + "_post.csv"
)



# ============================
# 4. 读取trial
# ============================

try:
    trials = pd.read_excel(trial_file)

except Exception as e:
    print("Excel读取失败:", e)
    core.quit()

print("Trial读取成功，共", len(trials), "个试次")



# ============================
# 5. 检查列
# ============================

required_columns = [
    "trial_id",
    "safe_prob",
    "safe_reward",
    "risk_prob",
    "risk_reward",
    "EV"
]

for col in required_columns:
    if col not in trials.columns:
        print("缺少Excel列:", col)
        core.quit()

# ============================
# 5b. 检查EV列
# ============================

if trials["EV"].isnull().any():

    bad_rows = trials.loc[
        trials["EV"].isnull(),
        "trial_id"
    ].tolist()

    print("以下Trial缺少EV值：", bad_rows)

    core.quit()

else:

    print("EV列读取成功。")
    

# ============================
# 6. 程序内随机化：试次顺序 + 左右位置
# ============================

# 打乱正式试次呈现顺序
trials = trials.sample(frac=1).reset_index(drop=True)

# 生成左右平衡的位置序列（风险选项各占一半，允许总数为奇数时相差1个）
n_trials = len(trials)
sides = (["left"] * (n_trials // 2)) + (["right"] * (n_trials - n_trials // 2))
random.shuffle(sides)
trials["side"] = sides

print(trials[["trial_id", "side"]])



# ============================
# 6b. 配色方案（深色主题）+ 按被试编号奇偶反转
# ============================

COLOR_BG = (18, 18, 20)                 # 背景

COLOR_TEXT_PRIMARY = (240, 240, 245)    # 主文字：卡片内容，字号较大，需要最高可读性
COLOR_TEXT_SECONDARY = (150, 150, 158)  # 次文字：进度提示、操作说明，弱化以突出卡片本身

COLOR_PROGRESS_BG = (45, 45, 50)
COLOR_PROGRESS_FILL = (80, 140, 255)

_PALETTE_A_FILL = (40, 60, 95)      # 蓝
_PALETTE_A_LINE = (110, 175, 255)

_PALETTE_B_FILL = (85, 55, 25)      # 暖橙
_PALETTE_B_LINE = (255, 175, 70)

try:
    participant_num = int(participant)
except ValueError:
    participant_num = sum(ord(ch) for ch in participant)

if participant_num % 2 == 0:
    RISK_FILL, RISK_LINE = _PALETTE_B_FILL, _PALETTE_B_LINE
    SAFE_FILL, SAFE_LINE = _PALETTE_A_FILL, _PALETTE_A_LINE
    color_condition = "orange_risk"
else:
    RISK_FILL, RISK_LINE = _PALETTE_A_FILL, _PALETTE_A_LINE
    SAFE_FILL, SAFE_LINE = _PALETTE_B_FILL, _PALETTE_B_LINE
    color_condition = "blue_risk"

print("颜色条件:", color_condition)



# ============================
# 7. 创建窗口（全屏 + 按实际分辨率缩放 + 深色背景）
# ============================

win = visual.Window(
    fullscr=True,
    color=COLOR_BG,
    colorSpace="rgb255",
    units="pix"
)

# 设计稿基准分辨率为 2560，用实际分辨率与之的比例统一缩放所有像素常量
SCALE = win.size[0] / 2560



# ============================
# 8. 创建视觉刺激
# ============================

FONT = "Microsoft YaHei"


# ------------------------------------------------
# 卡片布局（加宽卡片、加大左右间距，避免金额文字换行）
# ------------------------------------------------

CARD_WIDTH = 780 * SCALE
CARD_HEIGHT = 460 * SCALE

LEFT_X = -520 * SCALE
RIGHT_X = 520 * SCALE

CARD_Y = -170 * SCALE

CARD_LINE_WIDTH = max(2, int(3 * SCALE))


# ------------------------------------------------
# 卡片
# ------------------------------------------------

left_card = visual.Rect(
    win,
    width=CARD_WIDTH,
    height=CARD_HEIGHT,
    fillColor=None,
    lineColor=None,
    lineWidth=CARD_LINE_WIDTH,
    colorSpace="rgb255",
    pos=(LEFT_X, CARD_Y)
)

right_card = visual.Rect(
    win,
    width=CARD_WIDTH,
    height=CARD_HEIGHT,
    fillColor=None,
    lineColor=None,
    lineWidth=CARD_LINE_WIDTH,
    colorSpace="rgb255",
    pos=(RIGHT_X, CARD_Y)
)


# ------------------------------------------------
# A/B（缩小字号，作为卡片顶部弱化标签）
# ------------------------------------------------

left_label = visual.TextStim(
    win, text="A", color=COLOR_TEXT_SECONDARY, colorSpace="rgb255",
    height=42 * SCALE, font=FONT, bold=True, pos=(LEFT_X, CARD_Y + 165 * SCALE)
)

right_label = visual.TextStim(
    win, text="B", color=COLOR_TEXT_SECONDARY, colorSpace="rgb255",
    height=42 * SCALE, font=FONT, bold=True, pos=(RIGHT_X, CARD_Y + 165 * SCALE)
)


# ------------------------------------------------
# 概率（卡片视觉主角，字号最大）
# ------------------------------------------------

left_prob = visual.TextStim(
    win, text="", color=COLOR_TEXT_PRIMARY, colorSpace="rgb255",
    height=66 * SCALE, font=FONT, bold=True,
    pos=(LEFT_X, CARD_Y + 45 * SCALE), wrapWidth=CARD_WIDTH * 0.9
)

right_prob = visual.TextStim(
    win, text="", color=COLOR_TEXT_PRIMARY, colorSpace="rgb255",
    height=66 * SCALE, font=FONT, bold=True,
    pos=(RIGHT_X, CARD_Y + 45 * SCALE), wrapWidth=CARD_WIDTH * 0.9
)


# ------------------------------------------------
# 收益（缩小字号 + 精简文案 + 限制wrapWidth，避免在卡片内换行）
# ------------------------------------------------

left_reward = visual.TextStim(
    win, text="", color=COLOR_TEXT_PRIMARY, colorSpace="rgb255",
    height=48 * SCALE, font=FONT, bold=True,
    pos=(LEFT_X, CARD_Y - 90 * SCALE), wrapWidth=CARD_WIDTH * 0.9
)

right_reward = visual.TextStim(
    win, text="", color=COLOR_TEXT_PRIMARY, colorSpace="rgb255",
    height=48 * SCALE, font=FONT, bold=True,
    pos=(RIGHT_X, CARD_Y - 90 * SCALE), wrapWidth=CARD_WIDTH * 0.9
)


# ------------------------------------------------
# 顶部进度条
# ------------------------------------------------

progress_bg = visual.Rect(
    win, width=1800 * SCALE, height=16 * SCALE, pos=(0, 520 * SCALE),
    fillColor=COLOR_PROGRESS_BG, lineColor=None, colorSpace="rgb255"
)

progress_bar = visual.Rect(
    win, width=60 * SCALE, height=16 * SCALE, pos=(-870 * SCALE, 520 * SCALE),
    fillColor=COLOR_PROGRESS_FILL, lineColor=None, colorSpace="rgb255"
)

trial_text = visual.TextStim(
    win, text="", color=COLOR_TEXT_SECONDARY, colorSpace="rgb255",
    height=40 * SCALE, font=FONT, pos=(0, 400 * SCALE), wrapWidth=2000 * SCALE
)

instruction_text = visual.TextStim(
    win, text="请根据你的偏好选择一张卡片", color=COLOR_TEXT_SECONDARY, colorSpace="rgb255",
    height=38 * SCALE, font=FONT, pos=(0, 280 * SCALE), wrapWidth=2200 * SCALE
)

fixation = visual.TextStim(
    win, text="+", color=COLOR_TEXT_PRIMARY, colorSpace="rgb255",
    height=100 * SCALE, font=FONT, pos=(0, 0)
)



# ============================================================
# 9. 数据保存 / 中止 相关函数
# ============================================================

results = []

def save_data():
    """将当前已收集的数据写入csv（每个trial结束后调用一次，覆盖式保存）"""
    if len(results) == 0:
        return
    result_df = pd.DataFrame(results)
    result_df.to_csv(save_file, index=False, encoding="utf-8-sig")


def quit_experiment():
    """保存已收集数据后安全退出"""
    save_data()
    print("实验中止，已保存当前数据:", save_file)
    win.close()
    core.quit()



# ============================================================
# 10. 开始提示
# ============================================================

start_text = visual.TextStim(
    win,
    text=(
        "欢迎参加本次实验！\n\n"
        "在接下来的任务中，屏幕左右两侧将各呈现一张卡片，每张卡片代表一个备选方案。\n"
        "每个方案都有一定的中奖概率（以百分数表示）和对应的中奖金额。\n\n"
        "请您根据自身偏好，在每轮呈现中选出您认为更合适的方案。\n\n"
        "选择方式：\n"
        "  按 F 键 → 选择左侧卡片\n"
        "  按 J 键 → 选择右侧卡片\n\n"
        "请快速但认真地做出选择，答案没有对错之分。\n"
        "正式开始前会先进行5次练习，练习结果不计入正式数据。\n"
        "实验过程中如需中止，可按 Esc 键。\n\n"
        "准备好后，请按任意键开始练习。"
    ),
    color=COLOR_TEXT_PRIMARY,
    colorSpace="rgb255",
    height=42 * SCALE,
    font=FONT,
    wrapWidth=win.size[0] * 0.8,
    alignText="center",
    anchorHoriz="center",
    anchorVert="center",
    pos=(0, 0)
)

start_text.draw()
win.flip()
event.clearEvents()
event.waitKeys()



# ============================================================
# 11. 单个trial呈现的通用函数
# ============================================================

rt_clock = core.Clock()


def run_trial(trial, current_index, total_n, is_practice):

    # 空屏 + 注视点 500ms
    fixation.draw()
    win.flip()
    core.wait(0.5)

    # 更新进度条（练习阶段不更新正式进度条数值，只提示"练习"）
    if is_practice:
        trial_text.text = "练习试次 {} / 5".format(current_index)
    else:
        trial_text.text = "正在进行第 {} / {} 次选择".format(current_index, total_n)
        progress_width = 1800 * SCALE * current_index / total_n
        progress_bar.width = progress_width
        progress_bar.pos = (-900 * SCALE + progress_width / 2, 520 * SCALE)

    # 判断风险位置
    risk_side = trial.side

    if risk_side == "left":
        left_type = "risk"
        right_type = "safe"
        left_prob_value, left_reward_value = trial.risk_prob, trial.risk_reward
        right_prob_value, right_reward_value = trial.safe_prob, trial.safe_reward
    else:
        left_type = "safe"
        right_type = "risk"
        left_prob_value, left_reward_value = trial.safe_prob, trial.safe_reward
        right_prob_value, right_reward_value = trial.risk_prob, trial.risk_reward

    left_card.fillColor, left_card.lineColor = (SAFE_FILL, SAFE_LINE) if left_type == "safe" else (RISK_FILL, RISK_LINE)
    right_card.fillColor, right_card.lineColor = (SAFE_FILL, SAFE_LINE) if right_type == "safe" else (RISK_FILL, RISK_LINE)

    left_prob.text = "{}%".format(left_prob_value)
    left_reward.text = "获得 {} 元".format(left_reward_value)
    right_prob.text = "{}%".format(right_prob_value)
    right_reward.text = "获得 {} 元".format(right_reward_value)

    # 呈现界面
    if not is_practice:
        progress_bg.draw()
        progress_bar.draw()

    trial_text.draw()
    instruction_text.draw()
    left_card.draw()
    right_card.draw()
    left_label.draw()
    right_label.draw()
    left_prob.draw()
    right_prob.draw()
    left_reward.draw()
    right_reward.draw()

    win.flip()

    # 清空缓冲按键，避免上一试次遗留按键污染RT / 反应
    event.clearEvents()
    rt_clock.reset()

    keys = event.waitKeys(keyList=["f", "j", "escape"], timeStamped=rt_clock)
    key, rt = keys[0][0], keys[0][1]

    if key == "escape":
        quit_experiment()

    if key == "f":
        choice, choice_type = "left", left_type
        choice_prob = left_prob_value
        choice_reward = left_reward_value
    else:
        choice, choice_type = "right", right_type
        choice_prob = right_prob_value
        choice_reward = right_reward_value

    trial_result = {
        "trial_id": trial.trial_id,
        "is_practice": is_practice,
        "choice": choice,
        "choice_type": choice_type,
        "risk_selected": 1 if choice_type == "risk" else 0,
        "risk_side": risk_side,
        "rt": rt,
        "risk_prob": trial.risk_prob,
        "risk_reward": trial.risk_reward,
        "safe_prob": trial.safe_prob, 
        "safe_reward": trial.safe_reward,
        "ev": trial.EV,
        "choice_prob": choice_prob,
        "choice_reward": choice_reward,
        "color_condition": color_condition
    }

    return trial_result



# ============================================================
# 12. 练习试次（从正式trial中抽取，不计入正式数据，不写入results）
# ============================================================

practice_trials = trials.sample(n=min(5, len(trials))).reset_index(drop=True)

for i, prow in practice_trials.iterrows():
    run_trial(prow, i + 1, 5, is_practice=True)

practice_end_text = visual.TextStim(
    win,
    text="练习结束，如有任何问题请联系实验员。\n\n接下来进入正式实验，请按任意键开始。",
    color=COLOR_TEXT_PRIMARY, colorSpace="rgb255",
    height=42 * SCALE, font=FONT, wrapWidth=win.size[0] * 0.8,
    pos=(0, 0)
)
practice_end_text.draw()
win.flip()
event.clearEvents()
event.waitKeys()



# ============================================================
# 13. 正式实验
# ============================================================

total_trials = len(trials)

for index, trial in trials.iterrows():

    trial_result = run_trial(trial, index + 1, total_trials, is_practice=False)
    results.append(trial_result)

    # 逐试次增量保存，防止中途崩溃导致数据全部丢失
    save_data()



# ============================================================
# 14. 数据分析指标
# ============================================================

result_df = pd.DataFrame(results)

# 指标1：Risky Choice Rate
risky_choice_rate = result_df["risk_selected"].mean()

# 指标2：期望效用函数
from scipy.optimize import minimize

def fit_model(result_df):
    P_H=result_df["risk_prob"].values/100
    R_H=result_df["risk_reward"].values
    P_L=result_df["safe_prob"].values/100
    R_L=result_df["safe_reward"].values
    Choice=result_df["risk_selected"].values

    def neg_ll(params):
        alpha,beta=params
        if alpha<=0 or beta<=0:
            return 1e9
        eu_h=P_H*(R_H**alpha)
        eu_l=P_L*(R_L**alpha)
        p=1/(1+np.exp(-beta*(eu_h-eu_l)))
        p=np.clip(p,1e-8,1-1e-8)
        ll=np.sum(
            Choice*np.log(p)+
            (1-Choice)*np.log(1-p)
        )
        return -ll


    result=minimize(
        neg_ll,
        x0=[0.8,1],
        method="Nelder-Mead"
    )
    alpha=result.x[0]
    beta=result.x[1]

    return alpha,beta

alpha,beta=fit_model(result_df)
result_df["CRRA_alpha"]=alpha
result_df["Softmax_beta"]=beta


# ============================================================
# 15. 随机抽取一个正式trial，按真实概率兑现收益（incentive compatible）
# ============================================================

payoff_row = result_df.sample(n=1).iloc[0]

if payoff_row["choice_type"] == "risk":
    roll = random.uniform(0, 100)
    final_payoff = payoff_row["choice_reward"] if roll < payoff_row["choice_prob"] else 0
else:
    final_payoff = payoff_row["choice_reward"]

result_df["Payoff_Trial_Id"] = payoff_row["trial_id"]
result_df["Final_Payoff"] = final_payoff



# ============================================================
# 16. 保存最终数据
# ============================================================

result_df.to_csv(save_file, index=False, encoding="utf-8-sig")

print("数据保存成功:", save_file)
print("Risky Choice Rate:", risky_choice_rate)
print("Risky Choice Rate:",round(risky_choice_rate,3))
print("CRRA alpha:",round(alpha,3))
print("Softmax beta:",round(beta,3))
print("最终兑现试次:", payoff_row["trial_id"], "  兑现金额:", final_payoff)



# ============================================================
# 17. 最终反馈
# ============================================================

end_text = visual.TextStim(
    win,
    text="实验结束，感谢参与！\n",
    color=COLOR_TEXT_PRIMARY,
    colorSpace="rgb255",
    height=50 * SCALE,
    font=FONT,
    wrapWidth=win.size[0] * 0.8,
    pos=(0, 0)
)

end_text.draw()
win.flip()
event.clearEvents()
event.waitKeys()

win.close()
core.quit()
