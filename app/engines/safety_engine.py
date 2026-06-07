from dataclasses import dataclass


@dataclass
class SafetyDecision:
    should_train: bool
    reason: str
    safety_notes: list[str]


class SafetyEngine:
    def check(
        self,
        weather: dict,
        recovery: dict,
        manual_state,
        history_summary: dict | None = None,
    ) -> SafetyDecision:
        notes = ["如出现胸闷、头晕或关节疼痛，请立即停止训练。"]

        # 1. 极端天气 — 最高优先级
        if weather.get("extreme_weather"):
            return SafetyDecision(
                should_train=False,
                reason="当前存在恶劣天气或出行风险，建议改为休息或居家低强度活动。",
                safety_notes=notes,
            )

        # 2. 高酸痛 — 次高优先级
        if manual_state.soreness_level >= 8:
            return SafetyDecision(
                should_train=False,
                reason="当前酸痛程度较高，建议优先恢复，避免加重疲劳。",
                safety_notes=notes,
            )

        # 3. 恢复过差
        if recovery["score"] < 35:
            return SafetyDecision(
                should_train=False,
                reason="当前恢复状态较差，不建议进行正式训练。",
                safety_notes=notes,
            )

        # 4. 疲劳累积检测（新增）
        if history_summary:
            continuous_days = history_summary.get("continuous_training_days", 0)
            recent_high_effort = history_summary.get("recent_high_effort_count", 0)
            total_records = history_summary.get("total_completed_records", 0)

            # 连续训练 ≥5 天 → 建议休息
            if continuous_days >= 5:
                if recovery["score"] < 55:  # 恢复一般 + 连续练太多
                    return SafetyDecision(
                        should_train=False,
                        reason=f"已连续训练 {continuous_days} 天，建议安排一天恢复日，避免疲劳累积。",
                        safety_notes=notes,
                    )

            # 近 7 天高强度训练 ≥3 次 → 建议降低强度
            if recent_high_effort >= 3 and recovery["score"] < 60:
                return SafetyDecision(
                    should_train=True,
                    reason=f"近期高强度训练较频繁（{recent_high_effort}次），建议今日降低强度，优先恢复。",
                    safety_notes=notes + ["近期训练强度偏高，今日务必控制节奏。"],
                )

            # 总训练记录 ≥20 且连续天数 ≥4 → 经验丰富但需要微调
            if total_records >= 20 and continuous_days >= 4 and recovery["score"] < 60:
                return SafetyDecision(
                    should_train=True,
                    reason="近期训练较密集，今日建议适当减量或选择低强度有氧恢复。",
                    safety_notes=notes + ["避免连续高强度训练超过3天。"],
                )

        return SafetyDecision(
            should_train=True,
            reason="当前状态允许进行训练，但应根据恢复情况控制强度。",
            safety_notes=notes,
        )
