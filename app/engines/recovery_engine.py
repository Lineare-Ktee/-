from __future__ import annotations


class RecoveryEngine:
    def estimate_recovery(
        self,
        manual_state,
        history_summary: dict | None = None,
    ) -> dict[str, int | str]:
        score = 70

        # 睡眠影响
        if manual_state.sleep_quality == "poor":
            score -= 25
        elif manual_state.sleep_quality == "good":
            score += 10

        # 酸痛衰减
        score -= manual_state.soreness_level * 4

        # 疲劳累积衰减（新增）
        if history_summary:
            continuous_days = history_summary.get("continuous_training_days", 0)
            recent_high_effort = history_summary.get("recent_high_effort_count", 0)
            total_records = history_summary.get("total_completed_records", 0)

            # 连续训练损耗
            if continuous_days >= 3:
                score -= (continuous_days - 2) * 3  # D3→-3, D4→-6, D5→-9

            # 高强度训练累积损耗
            if recent_high_effort >= 2:
                score -= recent_high_effort * 3

            # 总训练经验（新人更容易疲劳积累）
            if total_records < 5 and continuous_days >= 3:
                score -= 5  # 新手连续训练的额外损耗

        score = max(0, min(100, score))

        if score >= 75:
            level = "good"
        elif score >= 45:
            level = "normal"
        else:
            level = "poor"

        return {"score": score, "level": level}
