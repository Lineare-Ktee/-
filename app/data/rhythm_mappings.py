from __future__ import annotations

from datetime import date


GROUP_LABELS = {
    "chest": "胸部",
    "back": "背部",
    "legs": "腿部",
    "shoulders": "肩部",
    "arms": "手臂",
    "core": "核心",
}


FIVE_ELEMENT_BY_GROUP = {
    "chest": {"element": "metal", "label": "金行", "trait": "收束与稳定"},
    "back": {"element": "water", "label": "水行", "trait": "蓄力与延展"},
    "legs": {"element": "wood", "label": "木行", "trait": "生发与推进"},
    "shoulders": {"element": "fire", "label": "火行", "trait": "激活与上扬"},
    "arms": {"element": "metal", "label": "金行", "trait": "控制与成形"},
    "core": {"element": "earth", "label": "土行", "trait": "稳固与承接"},
}


THEME_PROFILES = {
    "稳定推进": {
        "tone": "progressive",
        "yi_base": ["按计划推进", "动作标准", "稳定输出"],
        "ji_base": ["盲目冲击极限", "忽略热身"],
    },
    "稳中控制": {
        "tone": "balanced",
        "yi_base": ["控制节奏", "完成计划", "保留余量"],
        "ji_base": ["连续加码", "动作变形硬撑"],
    },
    "稳中轮换": {
        "tone": "balanced",
        "yi_base": ["轮换肌群", "守住质量", "留有余量"],
        "ji_base": ["重复堆同一肌群", "急着上强度"],
    },
    "恢复蓄力": {
        "tone": "protective",
        "yi_base": ["恢复", "拉伸", "补水", "早睡"],
        "ji_base": ["高强度训练", "户外长跑", "硬撑训练"],
    },
}


ZHOUYI_BY_THEME = {
    "稳定推进": {
        "name": "渐卦",
        "slug": "jian",
        "symbol": "风山渐",
        "guidance": "循序而进，积小成稳。",
    },
    "稳中控制": {
        "name": "艮卦",
        "slug": "gen",
        "symbol": "艮为山",
        "guidance": "知止守界，稳住节奏。",
    },
    "稳中轮换": {
        "name": "复卦",
        "slug": "fu",
        "symbol": "地雷复",
        "guidance": "有节奏地回转调整，再图推进。",
    },
    "恢复蓄力": {
        "name": "坤卦",
        "slug": "kun",
        "symbol": "坤为地",
        "guidance": "以静蓄势，以养为先。",
    },
}


WEATHER_TONE_HINTS = {
    "balanced": "天气平稳，可按正常节奏安排训练。",
    "humid_heat": "天气偏闷热，宜控制密度与补水节奏。",
    "rainy": "天气偏湿，宜收束训练节奏，减少额外消耗。",
    "storm": "天气风险偏高，宜收心保守，不做激进安排。",
}


SOLAR_TERM_PROFILES = [
    {"start": (1, 5), "term": "小寒", "slug": "xiaohan", "guidance": "宜藏力护体，重视热身与关节保护。"},
    {"start": (1, 20), "term": "大寒", "slug": "dahan", "guidance": "宜稳住恢复系统，训练不求冒进。"},
    {"start": (2, 4), "term": "立春", "slug": "lichun", "guidance": "宜渐进启动状态，训练以唤醒为主。"},
    {"start": (2, 19), "term": "雨水", "slug": "yushui", "guidance": "宜润而不滞，训练节奏保持流动。"},
    {"start": (3, 5), "term": "惊蛰", "slug": "jingzhe", "guidance": "宜激活全身，动作节奏可以更主动。"},
    {"start": (3, 20), "term": "春分", "slug": "chunfen", "guidance": "宜求平衡，训练强度与恢复并重。"},
    {"start": (4, 4), "term": "清明", "slug": "qingming", "guidance": "宜通畅呼吸与步调，训练保持舒展。"},
    {"start": (4, 20), "term": "谷雨", "slug": "guyu", "guidance": "宜稳住节奏，动作质量重于堆量。"},
    {"start": (5, 5), "term": "立夏", "slug": "lixia", "guidance": "宜稳住心率，训练先求顺畅再求突破。"},
    {"start": (5, 21), "term": "小满", "slug": "xiaoman", "guidance": "宜留有余量，训练做到八分满最稳。"},
    {"start": (6, 5), "term": "芒种", "slug": "mangzhong", "guidance": "宜收心定节奏，先稳再进。"},
    {"start": (6, 21), "term": "夏至", "slug": "xiazhi", "guidance": "宜控热护恢复，训练不求一味堆强度。"},
    {"start": (7, 7), "term": "小暑", "slug": "xiaoshu", "guidance": "宜降躁控热，避免训练过密。"},
    {"start": (7, 22), "term": "大暑", "slug": "dashu", "guidance": "宜减躁守节奏，补水与间歇同样重要。"},
    {"start": (8, 7), "term": "立秋", "slug": "liqiu", "guidance": "宜收敛节奏，动作质量重于堆量。"},
    {"start": (8, 23), "term": "处暑", "slug": "chushu", "guidance": "宜由放转收，训练保持清爽与克制。"},
    {"start": (9, 7), "term": "白露", "slug": "bailu", "guidance": "宜稳住呼吸与恢复，训练节奏不宜飘。"},
    {"start": (9, 23), "term": "秋分", "slug": "qiufen", "guidance": "宜求匀称与平衡，推进与恢复各半。"},
    {"start": (10, 8), "term": "寒露", "slug": "hanlu", "guidance": "宜温和推进，重视活动度与热身。"},
    {"start": (10, 23), "term": "霜降", "slug": "shuangjiang", "guidance": "宜收束训练节奏，先护关节再求输出。"},
    {"start": (11, 7), "term": "立冬", "slug": "lidong", "guidance": "宜藏而不滞，训练以厚基础为主。"},
    {"start": (11, 22), "term": "小雪", "slug": "xiaoxue", "guidance": "宜稳练护体，恢复与保暖都要跟上。"},
    {"start": (12, 7), "term": "大雪", "slug": "daxue", "guidance": "宜养护恢复系统，避免高疲劳堆积。"},
    {"start": (12, 21), "term": "冬至", "slug": "dongzhi", "guidance": "宜蓄势养能，训练以稳为先，以养为本。"},
]


def get_five_element_for_group(group: str | None) -> dict[str, str]:
    if not group:
        return {"element": "earth", "label": "土行", "trait": "稳固与承接"}
    return FIVE_ELEMENT_BY_GROUP.get(group, {"element": "earth", "label": "土行", "trait": "稳固与承接"})


def get_solar_term_profile(target_date: date) -> dict[str, str]:
    month_day = (target_date.month, target_date.day)
    active = SOLAR_TERM_PROFILES[-1]
    for profile in SOLAR_TERM_PROFILES:
        if month_day >= profile["start"]:
            active = profile
        else:
            break
    return {
        "term": active["term"],
        "slug": active["slug"],
        "guidance": active["guidance"],
    }


def get_zhouyi_profile(theme: str) -> dict[str, str]:
    return ZHOUYI_BY_THEME.get(
        theme,
        {
            "name": "艮卦",
            "slug": "gen",
            "symbol": "艮为山",
            "guidance": "知止守界，稳住节奏。",
        },
    )
