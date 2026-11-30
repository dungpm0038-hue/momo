"""Screen 4 – CapyGo AI Advisor (Centered ChatGPT/Claude-Style Conversation Workspace)."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from ui.i18n import fmt_month_label, t
from ui.icons import capygo_logo_html, icon_svg
from ui.layout import open_quick_capture_modal
from ui.service_adapter import (
    ask_advisor,
    compute_overview_metrics,
    effective_period_budget,
    load_fixed_expenses,
)
from ui.theme import apply_plotly_theme, format_vnd, get_palette


def _inject_advisor_scoped_css(theme_mode: str) -> None:
    """Inject `.cg-adv-*` scoped CSS solely for the AI Advisor workspace (Light & Dark)."""
    p = get_palette(theme_mode)
    is_dark = str(theme_mode).lower() == "dark"

    ctx_bg = "#161224" if is_dark else "#FFFFFF"
    hero_bg = (
        "radial-gradient(circle at top center, rgba(236, 72, 153, 0.14) 0%, rgba(22, 18, 36, 0.96) 72%)"
        if is_dark
        else "radial-gradient(circle at top center, #FDF2F8 0%, #FFFFFF 75%)"
    )
    qp_bg = "#1A152B" if is_dark else "#FFFFFF"
    qp_hover_bg = "#251B3A" if is_dark else "#FDF2F8"
    qp_border = "#35284D" if is_dark else "#E8DFEE"
    qp_hover_border = "#F472B6" if is_dark else "#DB2777"

    user_bubble_bg = (
        "linear-gradient(135deg, rgba(219, 39, 119, 0.24) 0%, rgba(157, 23, 77, 0.16) 100%)"
        if is_dark
        else "linear-gradient(135deg, #FDF2F8 0%, #FCE7F3 100%)"
    )
    user_bubble_border = "rgba(244, 114, 182, 0.44)" if is_dark else "#F5B6D2"
    ai_card_shadow = (
        "0 6px 22px -8px rgba(0, 0, 0, 0.52)"
        if is_dark
        else "0 2px 10px -4px rgba(24, 16, 36, 0.06)"
    )

    st.markdown(
        f"""
        <style>
        /* Hide structural CSS target markers cleanly */
        div[data-testid="stElementContainer"]:has(.cg-adv-marker) {{
            display: none !important;
            margin: 0 !important;
            height: 0 !important;
        }}

        /* Centered ~920px conversation column matching the bottom stChatInput dock */
        div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .cg-adv-stage-marker) {{
            max-width: 920px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            width: 100% !important;
            padding-bottom: 18px !important;
        }}

        /* Header Title Row + Live Pill */
        .cg-adv-title-row {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }}
        .cg-adv-live-badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            background: {p['primary_soft']};
            border: 1px solid {p['primary_border']};
            color: {p['primary']};
        }}

        /* Slim Compact Live Financial Context Strip */
        .cg-adv-ctx-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 10px 16px;
            padding: 10px 15px;
            border-radius: 13px;
            background: {ctx_bg};
            border: 1px solid {p['border']};
            border-left: 3.5px solid {p['primary']};
            margin: 10px 0 14px 0;
            box-shadow: {ai_card_shadow};
        }}
        .cg-adv-ctx-period {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            font-size: 0.80rem;
            font-weight: 700;
            color: {p['primary']};
            white-space: nowrap;
        }}
        .cg-adv-ctx-metrics {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 6px 12px;
        }}
        .cg-adv-stat {{
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3px 9px;
            border-radius: 999px;
            background: {p['surface_alt']};
            border: 1px solid {p['border']};
            font-size: 0.77rem;
            color: {p['muted']};
            white-space: nowrap;
        }}
        .cg-adv-stat strong {{
            color: {p['ink']};
            font-weight: 700;
        }}

        /* Welcome Hero Card (Empty / New Chat State) */
        .cg-adv-hero {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 26px 22px 22px 22px;
            margin: 6px 0 16px 0;
            border-radius: 18px;
            background: {hero_bg};
            border: 1px solid {p['border']};
            box-shadow: {ai_card_shadow};
            animation: mlFadeUp 280ms ease both;
        }}
        .cg-adv-hero-title {{
            font-size: 1.24rem;
            font-weight: 700;
            color: {p['ink']};
            letter-spacing: -0.02em;
            margin: 12px 0 5px 0;
            line-height: 1.3;
        }}
        .cg-adv-hero-sub {{
            font-size: 0.85rem;
            color: {p['muted']};
            max-width: 580px;
            line-height: 1.5;
            margin: 0;
        }}
        .cg-adv-qp-heading {{
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {p['muted']};
            margin: 2px 0 8px 2px;
        }}

        /* 2x3 Suggestion Prompt Cards */
        div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .cg-adv-qp-grid-marker) button {{
            background: {qp_bg} !important;
            border: 1px solid {qp_border} !important;
            border-radius: 13px !important;
            min-height: 58px !important;
            height: auto !important;
            padding: 10px 13px !important;
            justify-content: flex-start !important;
            text-align: left !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, {0.22 if is_dark else 0.03}) !important;
            transition: transform 160ms ease, border-color 160ms ease, background-color 160ms ease, box-shadow 160ms ease !important;
        }}
        div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .cg-adv-qp-grid-marker) button:hover {{
            background: {qp_hover_bg} !important;
            border-color: {qp_hover_border} !important;
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 18px -6px rgba(219, 39, 119, 0.22) !important;
        }}
        div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .cg-adv-qp-grid-marker) button p {{
            white-space: normal !important;
            text-align: left !important;
            line-height: 1.35 !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            color: {p['ink']} !important;
        }}
        div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .cg-adv-qp-grid-marker) button span[data-testid="stIconMaterial"] {{
            color: {p['primary']} !important;
            font-size: 1.05rem !important;
            flex-shrink: 0 !important;
        }}

        /* Role-Separated Chat Stream (User Right Bubble vs Assistant Card) */
        div[data-testid="stChatMessage"]:has(.cg-adv-role-user) {{
            flex-direction: row-reverse !important;
            background: {user_bubble_bg} !important;
            border: 1px solid {user_bubble_border} !important;
            border-radius: 18px 18px 4px 18px !important;
            max-width: 78% !important;
            width: fit-content !important;
            margin-left: auto !important;
            margin-bottom: 12px !important;
            padding: 11px 16px !important;
            gap: 10px !important;
            box-shadow: none !important;
        }}
        div[data-testid="stChatMessage"]:has(.cg-adv-role-user) [data-testid="stChatMessageAvatarCustom"] {{
            background: #C2185B !important;
            color: #FFFFFF !important;
            border-radius: 50% !important;
        }}
        div[data-testid="stChatMessage"]:has(.cg-adv-role-user) [data-testid="stChatMessageAvatarCustom"] * {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}
        div[data-testid="stChatMessage"]:has(.cg-adv-role-user) [data-testid="stMarkdownContainer"] p:last-child {{
            margin-bottom: 0 !important;
        }}
        div[data-testid="stChatMessage"]:has(.cg-adv-role-ai) {{
            background-color: {p['surface']} !important;
            border: 1px solid {p['border']} !important;
            border-radius: 16px !important;
            padding: 15px 18px !important;
            margin-bottom: 14px !important;
            gap: 12px !important;
            box-shadow: {ai_card_shadow} !important;
        }}
        div[data-testid="stChatMessage"]:has(.cg-adv-role-ai) [data-testid="stChatMessageAvatarCustom"] {{
            background: linear-gradient(135deg, #EC4899 0%, #AD1457 100%) !important;
            color: #FFFFFF !important;
            border-radius: 10px !important;
            box-shadow: 0 3px 10px rgba(194, 24, 91, 0.28) !important;
        }}
        div[data-testid="stChatMessage"]:has(.cg-adv-role-ai) [data-testid="stChatMessageAvatarCustom"] * {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}
        @media (max-width: 720px) {{
            div[data-testid="stChatMessage"]:has(.cg-adv-role-user) {{
                max-width: 92% !important;
            }}
        }}
        div[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p {{
            line-height: 1.62 !important;
        }}
        .cg-adv-source-row {{
            display: flex;
            align-items: center;
            margin-top: 10px;
            padding-top: 8px;
            border-top: 1px solid {p['border']};
        }}
        .cg-adv-source-pill {{
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 2px 9px;
            border-radius: 999px;
            background: {p['surface_alt']};
            border: 1px solid {p['border']};
            font-size: 0.72rem;
            font-weight: 500;
            color: {p['muted']};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _quick_prompts_for_lang(lang: str) -> list[tuple[str, str]]:
    """Return 6 structured `(material_icon, prompt_text)` suggestion cards."""
    if lang == "vi":
        return [
            (":material/donut_large:", "Tôi tiêu nhiều nhất vào đâu?"),
            (":material/laptop_mac:", "Nếu tháng sau tôi mua laptop 15 triệu thì sao?"),
            (":material/event_repeat:", "Tháng này tôi có khoản chi định kỳ nào dễ quên không?"),
            (":material/trending_up:", "Danh mục nào của tôi đang tăng bất thường?"),
            (":material/savings:", "Làm sao để tôi tiết kiệm thêm 2 triệu mỗi tháng?"),
            (":material/analytics:", "Tóm tắt tình hình tài chính của tôi hiện tại"),
        ]
    return [
        (":material/donut_large:", "Where do I spend the most money?"),
        (":material/laptop_mac:", "What if I buy a 15M laptop next month?"),
        (":material/event_repeat:", "Which recurring bills might I forget?"),
        (":material/trending_up:", "Which spending category is spiking?"),
        (":material/savings:", "How can I save an extra 2M per month?"),
        (":material/analytics:", "Summarize my current financial health"),
    ]


def _render_quick_prompt_grid(
    quick_prompts: list[tuple[str, str]],
    key_prefix: str = "adv_qp",
) -> str | None:
    """Render 2x3 interactive suggestion cards and return the clicked prompt text if any."""
    chosen: str | None = None
    with st.container():
        st.markdown('<span class="cg-adv-marker cg-adv-qp-grid-marker"></span>', unsafe_allow_html=True)
        for row_start in (0, 3):
            cols = st.columns(3, gap="small")
            for offset, col in enumerate(cols):
                idx = row_start + offset
                ic, label = quick_prompts[idx]
                with col:
                    if st.button(label, icon=ic, key=f"{key_prefix}_{idx}", width="stretch"):
                        chosen = label
    return chosen


def _render_assistant_payload(
    content: str,
    chart: object,
    source: str | None,
    chart_key: str,
    theme_mode: str,
    lang: str,
) -> None:
    """Shared renderer for assistant message prose, inline Plotly chart, and grounded-source chip."""
    p = get_palette(theme_mode)
    st.markdown('<span class="cg-adv-marker cg-adv-role-ai"></span>', unsafe_allow_html=True)
    st.markdown(content)
    if chart is not None:
        apply_plotly_theme(
            chart,
            height=int(chart.layout.height or 270),
            show_legend=bool(chart.layout.showlegend),
            theme_mode=theme_mode,
        )
        st.plotly_chart(chart, key=chart_key, theme=None, config={"displayModeBar": False})
    if source:
        src_ic = icon_svg("shield_check", color=p["primary"], size=13)
        prefix = t("adv_grounded_prefix", lang)
        st.markdown(
            f'<div class="cg-adv-source-row">'
            f'<span class="cg-adv-source-pill">{src_ic}<span>{html.escape(prefix)}: {html.escape(str(source))}</span></span>'
            f'</div>',
            unsafe_allow_html=True,
        )


def render(
    df: pd.DataFrame,
    selected_month: str,
    monthly_budget: float,
    theme_mode: str = "light",
    lang: str = "vi",
    user: dict | None = None,
) -> None:
    p = get_palette(theme_mode)
    _inject_advisor_scoped_css(theme_mode)
    gemini_key = str(st.session_state.get("gemini_api_key", "")).strip()
    ai_provider = str(st.session_state.get("ai_provider", "auto"))
    period_label = fmt_month_label(selected_month, lang=lang)
    disp_name = (user.get("full_name") or user.get("email") or "bạn") if user else "bạn"

    with st.container():
        st.markdown('<span class="cg-adv-marker cg-adv-stage-marker"></span>', unsafe_allow_html=True)

        # 1. Slim Top Header + New Chat Pill
        h1, h2 = st.columns([3.8, 1.15], vertical_alignment="center")
        with h1:
            dot_svg = '<span class="ml-live-dot"></span>'
            st.markdown(
                f"""
                <div class="cg-adv-title-row">
                    <h1 class="ml-page-title">{html.escape(t('adv_title', lang))}</h1>
                    <span class="cg-adv-live-badge">{dot_svg}<span>{html.escape(t('adv_badge_live', lang))}</span></span>
                </div>
                <div class="ml-page-subtitle">{html.escape(t('adv_sub', lang))}</div>
                """,
                unsafe_allow_html=True,
            )
        with h2:
            if st.button(t("new_chat", lang), icon=":material/add_comment:", key="adv_reset_chat", width="stretch"):
                st.session_state["chat_messages"] = [
                    {
                        "role": "assistant",
                        "content": (
                            f"Đã làm mới hội thoại cho **{disp_name}**. Bạn muốn CapyGo phân tích điều gì từ dữ liệu tài chính của bạn?"
                            if lang == "vi"
                            else f"Chat reset for **{disp_name}**! What would you like CapyGo to analyze from your transactions?"
                        ),
                        "chart": None,
                        "source": "CapyGo",
                    }
                ]
                st.toast(t("adv_reset_toast", lang), icon=":material/refresh:")
                st.rerun()

        if df.empty:
            with st.container(border=True):
                st.info(
                    "Tài khoản của bạn chưa có giao dịch nào. Hãy bấm **Ghi nhanh** để ghi nhận thu chi trước khi phân tích cùng Trợ lý AI!"
                    if lang == "vi"
                    else "No transactions yet. Click **Quick Log** to add transactions for AI analysis!"
                )
                if st.button(
                    t("quick_capture_cta", lang),
                    icon=":material/bolt:",
                    type="primary",
                    key="adv_empty_quick_capture_btn",
                ):
                    open_quick_capture_modal("quick")
                    st.rerun()

        # 2. Compact Single-Bar Live Financial Context Strip
        fixed_expenses = load_fixed_expenses(user["id"]) if user else []
        metrics = compute_overview_metrics(df, selected_month)
        eff_budget = effective_period_budget(df, selected_month, monthly_budget)
        db_ic = icon_svg("database", color=p["primary"], size=15)
        bal_val = float(metrics["cumulative_balance"])
        bal_col = p["success"] if bal_val >= 0 else p["danger"]

        st.markdown(
            f"""
            <div class="cg-adv-ctx-bar">
                <div class="cg-adv-ctx-period">
                    {db_ic}
                    <span>{html.escape(t('adv_ctx_period', lang))} · {html.escape(period_label)}</span>
                </div>
                <div class="cg-adv-ctx-metrics">
                    <span class="cg-adv-stat"><strong>{metrics['tx_count']}</strong> {html.escape(t('tx_short', lang))}</span>
                    <span class="cg-adv-stat">{html.escape(t('income_opt', lang))}: <strong class="ml-num" style="color:{p['success']};">{html.escape(format_vnd(metrics['income']))}</strong></span>
                    <span class="cg-adv-stat">{html.escape(t('expense_opt', lang))}: <strong class="ml-num" style="color:{p['danger']};">{html.escape(format_vnd(metrics['expense']))}</strong></span>
                    <span class="cg-adv-stat">{html.escape(t('kpi_balance', lang))}: <strong class="ml-num" style="color:{bal_col};">{html.escape(format_vnd(bal_val))}</strong></span>
                    <span class="cg-adv-stat">{html.escape(t('budget_lbl', lang))}: <strong class="ml-num">{html.escape(format_vnd(eff_budget))}</strong></span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 3. Welcome Hero + 2x3 Suggestion Cards (Empty State) OR Collapsed Quick Drawer (Active Chat)
        messages: list[dict] = list(st.session_state.get("chat_messages") or [])
        has_user_turns = any(m.get("role") == "user" for m in messages)
        quick_prompts = _quick_prompts_for_lang(lang)
        pending_prompt: str | None = None

        if not has_user_turns:
            hero_title = t("adv_hero_title", lang).format(name=disp_name)
            hero_sub = t("adv_hero_sub", lang).format(n=metrics["tx_count"])
            st.markdown(
                f"""
                <div class="cg-adv-hero">
                    {capygo_logo_html(64, variant="hero", theme_mode=theme_mode)}
                    <div class="cg-adv-hero-title">{html.escape(hero_title)}</div>
                    <p class="cg-adv-hero-sub">{html.escape(hero_sub)}</p>
                </div>
                <div class="cg-adv-qp-heading">{html.escape(t('quick_prompts_lbl', lang))}</div>
                """,
                unsafe_allow_html=True,
            )
            pending_prompt = _render_quick_prompt_grid(quick_prompts, key_prefix="adv_qp")
        else:
            with st.expander(t("adv_quick_drawer_lbl", lang), expanded=False, icon=":material/tips_and_updates:"):
                pending_prompt = _render_quick_prompt_grid(quick_prompts, key_prefix="adv_qp")

        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

        # 4. Role-Separated Chat Stream (User Right Pill vs Assistant Elevated Card)
        if has_user_turns:
            for i, msg in enumerate(messages):
                # Skip the static auto-greeting once real Q&A has started
                if i == 0 and msg.get("role") == "assistant" and msg.get("source") == "CapyGo":
                    continue
                if msg["role"] == "user":
                    with st.chat_message("user", avatar=":material/person:"):
                        st.markdown('<span class="cg-adv-marker cg-adv-role-user"></span>', unsafe_allow_html=True)
                        st.markdown(msg["content"])
                else:
                    with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                        _render_assistant_payload(
                            content=msg["content"],
                            chart=msg.get("chart"),
                            source=msg.get("source"),
                            chart_key=f"advisor_chart_{i}",
                            theme_mode=theme_mode,
                            lang=lang,
                        )

        user_typed = st.chat_input(t("chat_placeholder", lang))
        final_prompt = pending_prompt or user_typed

        if final_prompt:
            prev_hist = list(st.session_state["chat_messages"])
            st.session_state["chat_messages"].append(
                {"role": "user", "content": final_prompt, "chart": None, "source": None}
            )
            with st.chat_message("user", avatar=":material/person:"):
                st.markdown('<span class="cg-adv-marker cg-adv-role-user"></span>', unsafe_allow_html=True)
                st.markdown(final_prompt)

            with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                with st.spinner("Đang phân tích dữ liệu của bạn..." if lang == "vi" else "Analyzing your financial data..."):
                    result = ask_advisor(
                        question=final_prompt,
                        df=df,
                        selected_month=selected_month,
                        monthly_budget=monthly_budget,
                        api_key=gemini_key,
                        history=prev_hist,
                        lang=lang,
                        fixed_expenses=fixed_expenses,
                        provider=ai_provider,
                    )
                c_idx = len(st.session_state["chat_messages"])
                _render_assistant_payload(
                    content=result["answer"],
                    chart=result.get("chart"),
                    source=result.get("source"),
                    chart_key=f"advisor_chart_live_{c_idx}",
                    theme_mode=theme_mode,
                    lang=lang,
                )

            st.session_state["chat_messages"].append(
                {
                    "role": "assistant",
                    "content": result["answer"],
                    "chart": result.get("chart"),
                    "source": result.get("source"),
                }
            )
            st.rerun()

        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
