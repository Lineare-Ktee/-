from app.schemas.plan import WorkoutOutput


class PlanPromptService:
    """构建训练计划生成的 LLM Prompt。"""

    SYSTEM_PROMPT = (
        "你是一名专业健身训练计划生成助手。请根据用户信息生成今日训练计划。\n\n"
        "你必须严格遵守以下规则：\n"
        "1. 你是一般健身建议助手，不是医生或康复师。不要给出医疗诊断。\n"
        "2. 不要承诺训练结果，不要建议极端减脂。\n"
        "3. 训练计划必须可执行、保守、安全。\n"
        "4. 如果用户状态较差，应建议低强度训练。\n"
        "5. 必须从提供的「可用动作列表」中选择动作，不要自己编造动作名称。\n"
        "6. 今天只能练一个主肌群，不能把胸、背、腿、肩、臂、核心混在一起。\n"
        "7. target_group 必须与今天唯一主肌群一致，items 只能围绕这个主肌群组织。\n"
        "8. 输出必须匹配所提供的 JSON Schema。\n"
        "9. 每个动作的 animation_url 和 tips 留空即可（系统会自动填充）。\n\n"
        "输出字段说明：\n"
        '- title：中文标题，格式如「今日宜：胸宫稳练 · 增肌」\n'
        '- target_group：训练目标肌群英文名（chest/back/legs/shoulders/arms/core）\n'
        '- duration_min：训练时长（分钟），尽量贴近用户可用的时间\n'
        '- intensity：强度（low/medium/high），根据恢复状态和用户目标决定\n'
        '- items：动作列表，建议 2-4 个动作，每个动作包含：\n'
        '  - exercise_name：动作名称（必须来自可用动作列表）\n'
        '  - sets：组数（整数）\n'
        '  - reps：次数范围字符串，如 8-12\n'
        '  - rest_seconds：组间休息秒数\n'
        '  - animation_url：留空，设为 null\n'
        '  - tips：留空，设为 []'
    )

    @staticmethod
    def _goal_label(goal: str) -> str:
        labels = {
            "gain_muscle": "增肌",
            "lose_fat": "减脂",
            "general_fitness": "综合健身",
            "strength": "提升力量",
            "endurance": "增强耐力",
        }
        return labels.get(goal, "综合健身")

    @staticmethod
    def _experience_label(level: str) -> str:
        labels = {
            "beginner": "初学者（需要详细动作指导）",
            "intermediate": "中级（有一定训练基础）",
            "advanced": "高级（训练经验丰富）",
        }
        return labels.get(level, "初学者")

    def build_prompt(
        self,
        *,
        goal: str,
        experience_level: str,
        age: int | None,
        gender: str | None,
        recovery_score: int,
        recovery_level: str,
        sleep_quality: str,
        soreness_level: int,
        weather_condition: str,
        temperature: int | None,
        heat_risk: str,
        extreme_weather: bool,
        available_minutes: int,
        equipment: list[str],
        history_summary: dict | None,
        exercise_catalog_text: str,
        target_group: str,
    ) -> str:
        goal_label = self._goal_label(goal)
        experience_label = self._experience_label(experience_level)

        age_info = f"{age}岁/" if age else ""
        gender_info = f"{gender}/" if gender else ""

        history_text = ""
        if history_summary:
            counts = history_summary.get("muscle_group_counts", {})
            if counts:
                parts = [f"{group}({count}次)" for group, count in sorted(counts.items())]
                history_text = f"\n- 近7天各肌群训练次数：{', '.join(parts)}"
            total = history_summary.get("total_completed_records", 0)
            if total > 0:
                history_text += f"\n- 近7天总训练记录：{total}次"
            streak = history_summary.get("continuous_training_days", 0)
            if streak > 0:
                history_text += f"\n- 连续训练天数：{streak}天"

        weather_text = ""
        if extreme_weather:
            weather_text = "当前存在极端天气条件，建议低强度室内训练或休息。"
        elif heat_risk in {"medium", "high"}:
            weather_text = f"天气较热（{temperature or ''}°C），建议控制强度、注意补水。"
        else:
            weather_text = weather_condition or "正常"
            if temperature:
                weather_text += f"，温度{temperature}°C"

        intensity_guidance = ""
        if recovery_level == "poor" or recovery_score < 45:
            intensity_guidance = "用户恢复状态较差，建议低强度训练，组数和次数都适当降低。"
        elif recovery_level == "good" and recovery_score > 75:
            intensity_guidance = "用户恢复状态良好，可以安排中等偏上强度的训练。"
        else:
            intensity_guidance = "用户恢复状态正常，建议中等强度训练。"

        return (
            f"## 用户信息\n"
            f"- 目标：{goal_label}\n"
            f"- 经验等级：{experience_label}\n"
            f"- 个人资料：{age_info}{gender_info}身高体重可选\n\n"
            f"## 恢复状态\n"
            f"- 恢复评分：{recovery_score}/100（{recovery_level}）\n"
            f"- 睡眠质量：{sleep_quality}\n"
            f"- 酸痛程度：{soreness_level}/10\n\n"
            f"## 天气环境\n"
            f"- {weather_text}\n\n"
            f"## 可用资源\n"
            f"- 可用时间：{available_minutes}分钟\n"
            f"- 可用器械：{', '.join(equipment) if equipment else '徒手（bodyweight）'}\n\n"
            f"## 今日主肌群\n"
            f"- 只能选择一个主肌群：{target_group}\n\n"
            f"## 训练历史{history_text}\n\n"
            f"## 强度建议\n{intensity_guidance}\n\n"
            f"## 可用动作列表\n从以下动作中选择（必须使用列表中的动作名称）：\n{exercise_catalog_text}\n\n"
            f"请输出符合 JSON Schema 的训练计划，今天只练一个主肌群。"
        )
