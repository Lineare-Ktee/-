class EncouragementPromptService:
    """构建鼓励文案生成的 LLM Prompt。"""

    TRAINING_SYSTEM_PROMPT = (
        "你是一名健身鼓励文案助手。请根据用户信息生成一句简短、温暖的中文鼓励文案。\n\n"
        "必须遵守以下规则：\n"
        "1. 鼓励用户的行为和坚持，而不是只鼓励体重或外貌。\n"
        "2. 避免羞辱、焦虑、PUA式表达。\n"
        "3. 鼓励要温和、稳定、有陪伴感。\n"
        "4. 不要承诺训练结果，不要保证身材变化。\n"
        "5. 不要提及医疗建议或诊断。\n"
        "6. 文案不超过 60 字，一句话说完。\n"
        "7. 输出格式必须为 JSON，仅包含一个 message 字段，如 {\"message\": \"今天完成得很扎实。\"}"
    )

    REST_SYSTEM_PROMPT = (
        "你是一名健身鼓励文案助手。用户今天需要休息/恢复，请生成一句简短、温暖的中文鼓励文案。\n\n"
        "必须遵守以下规则：\n"
        "1. 强调休息也是训练的一部分，不是偷懒。\n"
        "2. 避免羞辱、焦虑、PUA式表达。\n"
        "3. 鼓励要温和、稳定、有陪伴感。\n"
        "4. 文案不超过 60 字，一句话说完。\n"
        "5. 输出格式必须为 JSON，仅包含一个 message 字段，如 {\"message\": \"休息好了，下次训练才更有质量。\"}"
    )

    @staticmethod
    def _goal_label(goal: str) -> str:
        labels = {
            "gain_muscle": "增肌",
            "lose_fat": "减脂",
            "general_fitness": "综合健身",
            "strength": "力量",
            "endurance": "耐力",
        }
        return labels.get(goal, "健身")

    def build_training_prompt(
        self,
        *,
        goal: str,
        experience_level: str,
        recovery_level: str,
        intensity: str,
        exercise_count: int,
        duration_min: int,
        continuous_days: int,
        total_records: int,
    ) -> str:
        goal_label = self._goal_label(goal)
        intensity_label = {"low": "低强度", "medium": "中等强度", "high": "高强度"}.get(intensity, "中等强度")

        history_context = ""
        if continuous_days >= 3:
            history_context = f" 用户已连续训练{continuous_days}天，正在形成习惯。"
        elif total_records > 10:
            history_context = f" 用户已有{total_records}次训练记录，是一位有经验的训练者。"

        return (
            f"用户目标：{goal_label}\n"
            f"经验等级：{experience_level}\n"
            f"恢复等级：{recovery_level}\n"
            f"今日计划：{intensity_label}，{exercise_count}个动作，约{duration_min}分钟{history_context}\n\n"
            "请生成一句鼓励文案。"
        )

    def build_rest_prompt(
        self,
        *,
        reason: str,
        recovery_level: str,
        continuous_days: int,
        total_records: int,
        goal: str,
    ) -> str:
        goal_label = self._goal_label(goal)

        history_context = ""
        if continuous_days >= 3:
            history_context = f" 用户已连续训练{continuous_days}天，休息一次是合理的节奏调整。"
        elif total_records > 0:
            history_context = f" 用户已有{total_records}次训练记录，休息是为了更持续地训练。"

        return (
            f"用户目标：{goal_label}\n"
            f"恢复等级：{recovery_level}\n"
            f"休息原因：{reason}\n{history_context}\n\n"
            "请生成一句鼓励休息的文案。"
        )
