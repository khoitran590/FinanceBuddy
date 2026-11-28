from __future__ import annotations

import html
from datetime import date
from typing import Any, Dict, Iterable, List

import pandas as pd
import streamlit as st

from src.domain.models import Transaction


def inject_app_styles() -> None:
    # light-dark() follows the color-scheme Streamlit sets for the active theme, so
    # these colors switch together with the built-in light and dark themes.
    st.markdown(
        """
        <style>
        :root {
            --fb-bg: light-dark(#F7F5F0, #121311);
            --fb-surface: light-dark(#FFFFFF, #1B1C1A);
            --fb-surface-2: light-dark(#EFECE5, #262723);
            --fb-line: light-dark(#E3DED4, #33342F);
            --fb-ink: light-dark(#1C1B18, #F1EFE9);
            --fb-muted: light-dark(#5F5A51, #A7A399);
            --fb-income: light-dark(#1F5FA8, #7DB2F2);
            --fb-spend: light-dark(#B8500C, #F29A5E);
            --fb-focus: light-dark(#1F5FA8, #7DB2F2);
            /* One spacing scale and one radius for the whole app. */
            --fb-s1: .25rem; --fb-s2: .5rem; --fb-s3: .75rem; --fb-s4: 1rem; --fb-s5: 1.5rem; --fb-s6: 2rem;
            --fb-radius: 12px;
            --fb-sans: "Public Sans", system-ui, sans-serif;
        }
        .block-container { padding-top: var(--fb-s4); padding-bottom: 4rem; max-width: 1280px; }
        [data-testid="stMainBlockContainer"] { font-variant-numeric: tabular-nums; }
        .st-key-auth_shell { max-width: 34rem; margin-inline: auto; }
        :is(button, input, select, textarea, [role="radio"], [role="combobox"], a):focus-visible {
            outline: 3px solid var(--fb-focus) !important;
            outline-offset: 2px;
        }
        ::selection { background: var(--fb-focus); color: var(--fb-surface); }
        input, textarea { caret-color: var(--fb-focus); }

        /* Type hierarchy: page title, section, sub-section, card title. Nothing else. */
        [data-testid="stMainBlockContainer"] h1 {
            font-size: 2rem !important; letter-spacing: -0.015em; line-height: 1.2;
            padding: var(--fb-s2) 0 0 !important; margin: 0 !important;
        }
        [data-testid="stMainBlockContainer"] :is(h2, h3):not(.fb-card-title) {
            font-family: var(--fb-sans) !important; font-size: 1.2rem !important; font-weight: 600 !important;
            letter-spacing: normal; line-height: 1.35; padding: var(--fb-s5) 0 0 !important; margin: 0 !important;
            overflow-wrap: anywhere;
        }
        [data-testid="stMainBlockContainer"] :is(h4, h5, h6) {
            font-family: var(--fb-sans) !important; font-size: 1rem !important; font-weight: 600 !important;
            letter-spacing: normal; padding: var(--fb-s3) 0 0 !important; margin: 0 !important;
        }
        /* A heading with an action beside it: the row takes the section spacing, so the
           heading and button line up on one center line. */
        [data-testid="stColumn"] :is(h2, h3):not(.fb-card-title) { padding-top: 0 !important; }
        [data-testid="stHorizontalBlock"]:has(:is(h2, h3):not(.fb-card-title)) { margin-top: var(--fb-s5); }
        .fb-card-title {
            font-family: var(--fb-sans) !important; font-size: 1rem !important; font-weight: 600 !important;
            line-height: 1.35; padding: 0 !important; margin: 0 !important;
        }
        .fb-page-sub { color: var(--fb-muted); margin: 0; font-size: .95rem; }
        .fb-card-sub { color: var(--fb-muted); font-size: .85rem; margin: 0; }

        /* Cards: every bordered container is keyed fbcard_* and looks the same. */
        [class*="st-key-fbcard"] {
            background: var(--fb-surface); border-radius: var(--fb-radius) !important;
            padding: var(--fb-s4) var(--fb-s5) !important; gap: var(--fb-s3) !important;
        }
        /* Streamlit pulls each markdown block up by 1rem to cancel a paragraph margin. The app's
           own blocks have no such margin, so undo the pull and let the layout gap do the spacing. */
        [data-testid="stMarkdownContainer"]:has([class*="fb-"]) { margin-bottom: 0 !important; }
        /* Cards side by side share one height, so rows read as a grid. */
        [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child:has(> [class*="st-key-fbcard"]) {
            flex: 1 1 auto;
        }
        [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child > [class*="st-key-fbcard"] {
            flex: 1 1 auto;
        }
        /* The one-sentence reading of a chart, shown between its heading and the chart. */
        .fb-takeaway { margin: 0; padding-left: var(--fb-s3); line-height: 1.45;
            border-left: 3px solid var(--fb-income); font-size: .95rem; }

        /* Metrics: one label style, one value size; only the headline total is larger. */
        [data-testid="stMetric"] { background: transparent; border: 0; border-radius: 0; padding: 0; }
        [data-testid="stMetricLabel"] p { font-weight: 600; font-size: .85rem !important; color: var(--fb-muted); }
        [data-testid="stMetricLabel"] * { white-space: normal !important; overflow: visible !important; }
        [data-testid="stMetricValue"] { font-size: 1.6rem !important; line-height: 1.25; }
        [data-testid="stMetricValue"] * { overflow: visible !important; text-overflow: clip !important; }
        .st-key-overview_totals [data-testid="stColumn"]:first-child [data-testid="stMetricValue"] {
            font-size: 2.5rem !important;
        }

        /* Summary lists */
        .fb-activity-row { display: flex; align-items: center; justify-content: space-between;
            gap: var(--fb-s4); padding: var(--fb-s3) 0; border-bottom: 1px solid var(--fb-line); }
        .fb-activity-row:last-child { border-bottom: 0; }
        .fb-activity-copy { min-width: 0; }
        .fb-activity-name { font-weight: 500; overflow-wrap: anywhere; }
        .fb-activity-amount { flex-shrink: 0; font-weight: 600; font-variant-numeric: tabular-nums; }
        @media (max-width: 640px) {
            input, textarea { font-size: 1rem !important; }
        }
        @media (forced-colors: active) {
            .fb-chip, .fb-card { border: 1px solid CanvasText; }
            .fb-positive, .fb-negative { color: CanvasText; }
        }

        /* Filter bar */
        .st-key-filter_bar { gap: var(--fb-s2); }
        .st-key-filter_bar [data-testid="stHorizontalBlock"] { align-items: center; }
        .fb-chips { display: flex; flex-wrap: wrap; gap: var(--fb-s2); align-items: center; min-height: 2rem; }
        .fb-chip {
            display: inline-flex; align-items: center; min-height: 1.9rem; padding: 0 var(--fb-s3);
            border-radius: 999px; background: var(--fb-surface-2); font-size: .85rem;
        }

        /* Plain-language insights */
        .fb-insights {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
            gap: var(--fb-s3); margin: 0;
        }
        .fb-insight { margin: 0; line-height: 1.5; }

        /* Top navigation: replaces the sidebar */
        [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
        [data-testid="stExpandSidebarButton"] { display: none !important; }
        [data-testid="stHeader"] { background: transparent; pointer-events: none; }
        [data-testid="stHeader"] [data-testid="stToolbar"] { pointer-events: auto; }
        /* Streamlit wraps keyed containers, so the wrapper is what must stick. */
        [data-testid="stLayoutWrapper"]:has(> .st-key-top_nav) { position: sticky; top: 0; z-index: 990; }
        .st-key-top_nav {
            background: var(--fb-bg); border-bottom: 1px solid var(--fb-line);
            padding: var(--fb-s3) 0 var(--fb-s2); gap: var(--fb-s4) !important;
        }
        .st-key-top_nav [data-testid="stHorizontalBlock"] { align-items: center; }
        .fb-brand { display: flex; align-items: center; gap: var(--fb-s2); white-space: nowrap; }
        .fb-brand-name { font-family: Newsreader, Georgia, serif; font-size: 1.35rem; font-weight: 600; }
        .fb-mark {
            position: relative; width: 30px; height: 30px; border-radius: 8px; flex-shrink: 0;
            background: var(--fb-ink); color: var(--fb-surface); font-weight: 700;
            display: inline-flex; align-items: center; justify-content: center; font-size: .9rem;
        }
        .fb-mark::after {
            content: ""; position: absolute; right: 5px; bottom: 5px; width: 6px; height: 6px;
            border-radius: 50%; background: #E08A3C;
        }
        .st-key-nav_menu [role="radiogroup"] { flex-wrap: nowrap; gap: var(--fb-s1); }
        .st-key-nav_menu [data-testid="stRadioOption"] {
            margin: 0; padding: var(--fb-s2) var(--fb-s3); border-radius: 10px;
            cursor: pointer; flex-shrink: 0; border-bottom: 2px solid transparent;
        }
        /* Hide the radio dot; the highlighted tab shows the choice. */
        .st-key-nav_menu [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none; }
        .st-key-nav_menu [data-testid="stRadioOption"]:hover { background: var(--fb-surface-2); }
        .st-key-nav_menu [data-testid="stRadioOption"][data-selected="true"] {
            background: var(--fb-surface-2); border-bottom-color: var(--fb-focus);
        }
        .st-key-nav_menu [data-testid="stRadioOption"]:has(input:focus-visible) {
            outline: 3px solid var(--fb-focus); outline-offset: 2px;
        }
        .st-key-nav_menu [data-testid="stRadioOption"] p { font-size: .95rem; font-weight: 500; white-space: nowrap; }
        .st-key-nav_menu [data-testid="stRadioOption"][data-selected="true"] p { color: var(--fb-ink); font-weight: 600; }
        /* Each item's description is a tooltip that appears after the pointer rests on it for
           3 seconds. It stays in the page, so screen readers still announce it with the item. */
        .st-key-nav_menu [data-testid="stRadioCaption"] {
            position: absolute; top: calc(100% + var(--fb-s2)); left: 50%; z-index: 1000;
            margin: 0 !important; padding: var(--fb-s1) var(--fb-s3); border-radius: 8px;
            background: var(--fb-ink); box-shadow: 0 4px 14px rgb(0 0 0 / .18);
            opacity: 0; pointer-events: none; transform: translate(-50%, -3px);
            transition: opacity .15s ease, transform .15s ease; transition-delay: 0s;
        }
        .st-key-nav_menu [data-testid="stRadioCaption"] p {
            color: var(--fb-bg) !important; font-size: .8rem; white-space: nowrap; margin: 0;
        }
        .st-key-nav_menu [data-testid="stRadioGroup"] > div { position: relative; }
        .st-key-nav_menu [data-testid="stRadioGroup"] > div:hover [data-testid="stRadioCaption"] {
            opacity: 1; transform: translate(-50%, 0); transition-delay: 3s;
        }
        [data-testid="stPopoverBody"] .stButton button { justify-content: flex-start; }

        /* Transactions */
        .fb-card {
            border: 1px solid var(--fb-line);
            border-radius: 12px;
            padding: .85rem 1rem;
            margin-bottom: .65rem;
            background: var(--fb-surface);
        }
        .fb-card-top > span:first-child { min-width: 0; overflow-wrap: anywhere; }
        .fb-card-top > span:last-child { flex-shrink: 0; }
        .fb-card-top { display:flex; justify-content:space-between; gap:1rem; font-weight:500; }
        .fb-card-meta { color: var(--fb-muted); font-size:.85rem; margin-top:.3rem; }
        .fb-positive { color: var(--fb-income); }
        .fb-negative { color: var(--fb-spend); }
        .fb-mobile-transactions, .st-key-mobile_history_controls, .st-key-mobile_history_cards { display:none; }
        .fb-progress-label { display:flex; flex-wrap:wrap; justify-content:space-between; gap:.25rem 1rem; }
        .fb-progress-label strong { min-width:0; overflow-wrap:anywhere; }
        .fb-progress-label > span { font-variant-numeric:tabular-nums; }
        .fb-budget-meta { color: var(--fb-muted); font-size:.85rem; margin: 0; }

        /* Adapt to the available content width, including an open sidebar. */
        [data-testid="stMainBlockContainer"] { container-type: inline-size; }
        .st-key-tx_toolbar [role="radiogroup"] { flex-wrap: wrap; }
        .st-key-filter_bar [data-testid="stButtonGroup"] [role="radiogroup"] { flex-wrap: wrap; }
        .fb-card-meta { overflow-wrap: anywhere; }
        [role="dialog"] { max-height: calc(100dvh - 2rem); overflow-y: auto; }
        @media (pointer: coarse), (max-width: 900px) {
            .stButton button, .stDownloadButton button, [data-testid="stPopoverButton"],
            [data-testid="stFormSubmitButton"] button { min-height: 44px; }
            [data-testid="stButtonGroup"] button { min-height: 44px; }
            [data-baseweb="select"] > div { min-height: 44px; }
        }
        @container (max-width: 700px) {
            .st-key-fb_metrics [data-testid="stHorizontalBlock"] {
                display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;
            }
            .st-key-fb_metrics [data-testid="stColumn"] { width: auto !important; min-width: 0 !important; }
            .st-key-overview_totals .st-key-fb_metrics [data-testid="stColumn"]:first-child { grid-column: 1 / -1; }
            .st-key-desktop_transactions { display: none; }
            .fb-mobile-transactions, .st-key-mobile_history_controls, .st-key-mobile_history_cards { display: block; }
            .st-key-mobile_history_cards [class*="st-key-mobile_tx_"] {
                border-bottom: 1px solid var(--fb-line); padding-bottom: .75rem;
            }
            .st-key-mobile_history_cards .fb-card { border: 0; background: transparent; padding: .35rem 0; margin: 0; }
            .st-key-mobile_history_cards button { justify-content: flex-start; }
            .st-key-tx_desktop_edit { display: none; }
            .st-key-overview_detail_charts > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
            .st-key-overview_extra_charts > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
            .st-key-overview_summary > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
            .st-key-tx_toolbar [data-testid="stHorizontalBlock"],
            .st-key-filter_search_row [data-testid="stHorizontalBlock"] { flex-direction: column; }
            :is(.st-key-overview_summary, .st-key-overview_detail_charts, .st-key-overview_extra_charts,
                 .st-key-tx_toolbar, .st-key-filter_search_row)
            > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
                width: 100% !important; flex: 1 1 auto !important;
            }
        }
        @media (max-width: 640px) {
            .block-container {
                padding-left: max(1rem, env(safe-area-inset-left));
                padding-right: max(1rem, env(safe-area-inset-right));
                padding-bottom: max(2rem, env(safe-area-inset-bottom)); padding-top: 1.2rem;
            }
            .st-key-desktop_transactions { display:none; }
            .fb-mobile-transactions, .st-key-mobile_history_controls, .st-key-mobile_history_cards { display:block; }
            [data-testid="stMainBlockContainer"] h1 { font-size: 1.6rem !important; }
            /* Phones: keep the brand and account buttons on one line, and let the menu
               scroll sideways as icon + name tabs without their descriptions. */
            .st-key-top_nav > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; }
            .st-key-top_nav [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; }
            .st-key-nav_menu [data-testid="stRadioCaption"] { display: none; }
            .st-key-nav_menu [role="radiogroup"] { overflow-x: auto; scrollbar-width: none; }
            .st-key-nav_menu [role="radiogroup"]::-webkit-scrollbar { display: none; }
            .fb-brand-name { font-size: 1.1rem; }
            [data-testid="stMetricValue"] { font-size: 1.35rem !important; }
            .st-key-overview_totals [data-testid="stColumn"]:first-child [data-testid="stMetricValue"] {
                font-size: 2rem !important;
            }
            [class*="st-key-fbcard"] { padding: var(--fb-s4) !important; }
            .st-key-overview_totals .st-key-fb_metrics [data-testid="stColumn"]:first-child {
                grid-column: 1 / -1;
            }
            /* Two-up key numbers instead of one long column. */
            .st-key-fb_metrics [data-testid="stHorizontalBlock"] {
                display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;
            }
            .st-key-fb_metrics [data-testid="stColumn"] {
                width: auto !important; min-width: 0 !important;
            }
            .st-key-filter_bar [data-testid="stButtonGroup"] [role="radiogroup"] { flex-wrap: wrap; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, description: str | None = None) -> None:
    st.title(title)
    if description:
        st.markdown(f'<p class="fb-page-sub">{html.escape(description)}</p>', unsafe_allow_html=True)


def render_card_header(title: str, subtitle: str | None = None, takeaway: str | None = None) -> None:
    """A chart's heading and what it says right now; how to read it sits in the tooltip."""
    st.markdown(f'<h3 class="fb-card-title">{html.escape(title)}</h3>', unsafe_allow_html=True,
                help=subtitle or None)
    if takeaway:
        st.markdown(f'<p class="fb-takeaway">{html.escape(takeaway)}</p>', unsafe_allow_html=True)


def format_currency(value: float) -> str:
    prefix = "-" if value < 0 else ""
    return f"{prefix}${abs(value):,.2f}"


def format_metric(metric: Dict[str, Any]) -> str:
    if metric["format"] == "currency":
        return format_currency(metric["value"])
    if metric["format"] == "percent":
        return f"{metric['value']:,.1f}%"
    return f"{int(metric['value']):,}"


def format_delta(metric: Dict[str, Any]) -> str | None:
    delta = metric.get("delta")
    if delta is None:
        return None
    if metric["format"] == "currency":
        return ("+" if delta >= 0 else "-") + format_currency(abs(delta))
    if metric["format"] == "percent":
        return f"{delta:+,.1f} pts"
    return f"{int(delta):+,}"


def render_metrics(metrics: List[Dict[str, Any]], delta_caption: str | None = None, container_key: str = "fb_metrics") -> None:
    columns = st.container(key=container_key).columns(len(metrics))
    for column, metric in zip(columns, metrics):
        column.metric(
            metric["label"],
            format_metric(metric),
            delta=format_delta(metric),
            delta_color=metric.get("delta_color", "normal"),
            help=metric.get("help"),
        )
    if delta_caption and any(metric.get("delta") is not None for metric in metrics):
        st.caption(delta_caption)


def render_insights(insights: List[str]) -> None:
    if not insights:
        return
    cards = "".join(f'<p class="fb-insight">{html.escape(text)}</p>' for text in insights)
    st.markdown(f'<div class="fb-insights">{cards}</div>', unsafe_allow_html=True)


def transaction_frame(transactions: Iterable[Transaction]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Date": transaction.date,
                "Amount": float(transaction.amount),
                "Category": transaction.category,
                "Description": transaction.description,
                "Account": transaction.account_name,
                "Type": transaction.account_type,
            }
            for transaction in transactions
        ]
    )


def _status_column(transactions: List[Transaction]) -> List[str] | None:
    if not any(transaction.pending for transaction in transactions):
        return None
    return ["Pending" if transaction.pending else "Posted" for transaction in transactions]


def open_dialog(name: str, **context) -> None:
    """Streamlit shows one dialog per run, so every dialog shares this one slot."""
    st.session_state.active_dialog = {"name": name, **context}


def close_dialog() -> None:
    st.session_state.pop("active_dialog", None)


def active_dialog(name: str) -> dict | None:
    dialog = st.session_state.get("active_dialog")
    return dialog if isinstance(dialog, dict) and dialog.get("name") == name else None


def render_transaction_table(
    transactions: List[Transaction], height: int = 520, selection_key: str | None = None,
    table_version: int = 0,
) -> int | None:
    """Show transactions as a table on wide screens and as cards on phones.

    With ``selection_key``, a row can be clicked and its position is returned.
    Selections are row positions, so callers bump ``table_version`` after rows
    change to stop an old position from pointing at a different transaction.
    """
    frame = transaction_frame(transactions)
    # Account names already say checking or card, so the Type column stays in the CSV only.
    column_order = ["Date", "Description", "Amount", "Category", "Account"]
    status = _status_column(transactions)
    if status:
        frame["Status"] = status
        column_order.insert(1, "Status")
    table_key = f"{selection_key}_v{table_version}" if table_version else selection_key
    selection = {"on_select": "rerun", "selection_mode": "single-row", "key": table_key} if selection_key else {}
    with st.container(key="desktop_transactions"):
        event = st.dataframe(
            frame,
            width="stretch",
            height=height,
            hide_index=True,
            column_order=column_order,
            **selection,
            column_config={
                "Date": st.column_config.DateColumn(format="MMM D, YYYY", width=110),
                "Amount": st.column_config.NumberColumn(format="dollar", width=160),
                "Category": st.column_config.TextColumn(width="medium"),
                "Description": st.column_config.TextColumn(width="medium"),
                "Account": st.column_config.TextColumn(width="medium"),
            },
        )

    page_size = 50
    page_count = max(1, (len(transactions) + page_size - 1) // page_size)
    # The browser remembers the page by its label, so a label that changes with the
    # row count can come back as text. Keep labels stable and repair stale values.
    stored_page = st.session_state.get("mobile_history_page", 1)
    if not isinstance(stored_page, int) or not 1 <= stored_page <= page_count:
        st.session_state.mobile_history_page = page_count if isinstance(stored_page, int) and stored_page > page_count else 1
    page = 1
    with st.container(key="mobile_history_controls"):
        if page_count > 1:
            page = st.selectbox(
                "History page", options=list(range(1, page_count + 1)),
                format_func=lambda number: f"Page {number}", key="mobile_history_page",
            )
            st.caption(
                f"Page {page} of {page_count} · transactions {(page - 1) * page_size + 1}–"
                f"{min(page * page_size, len(transactions))} of {len(transactions):,}"
            )
    page_transactions = transactions[(page - 1) * page_size:page * page_size]
    cards = []
    for transaction in page_transactions:
        amount_class = "fb-positive" if transaction.amount > 0 else "fb-negative"
        cards.append(
            (
                '<div class="fb-card"><div class="fb-card-top">'
                '<span><bdi>{description}</bdi></span><span class="{amount_class}"><bdi>{amount}</bdi></span>'
                '</div><div class="fb-card-meta">{date}{pending} · {category} · {account}</div></div>'
            ).format(
                pending=" · Pending" if transaction.pending else "",
                description=html.escape(transaction.description),
                amount_class=amount_class,
                amount=format_currency(transaction.amount),
                date=transaction.date.strftime("%b %-d, %Y"),
                category=html.escape(transaction.category),
                account=html.escape(transaction.account_name),
            )
        )
    if selection_key:
        with st.container(key="mobile_history_cards"):
            for transaction, card in zip(page_transactions, cards):
                with st.container(key=f"mobile_tx_{transaction.id}"):
                    st.markdown(card, unsafe_allow_html=True)
                    st.button(
                        "Edit transaction", key=f"mobile_edit_{selection_key}_{transaction.id}",
                        icon=":material/edit:", width="stretch",
                        help=f"Edit {transaction.description} from {transaction.date.strftime('%b %-d, %Y')}",
                        on_click=open_dialog, args=("transaction",), kwargs={"id": transaction.id},
                    )
    else:
        st.markdown(
            '<div class="fb-mobile-transactions">' + "".join(cards) + "</div>",
            unsafe_allow_html=True,
        )
    if not selection_key:
        return None
    try:
        rows = event.selection.rows
    except AttributeError:
        return None
    return rows[0] if rows else None


def transactions_to_csv(transactions: Iterable[Transaction]) -> bytes:
    frame = transaction_frame(transactions)
    for column in ("Category", "Description", "Account", "Type"):
        frame[column] = frame[column].map(
            lambda value: "'" + value
            if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@"))
            else value
        )
    return frame.to_csv(index=False).encode("utf-8")


def render_progress(label: str, current: float, target: float) -> None:
    ratio = min(max(float(current / target) if target else 0.0, 0.0), 1.0)
    st.markdown(
        f'<div class="fb-progress-label"><strong>{html.escape(label)}</strong>'
        f"<span>{format_currency(current)} of {format_currency(target)}</span></div>",
        unsafe_allow_html=True,
    )
    st.progress(ratio)
