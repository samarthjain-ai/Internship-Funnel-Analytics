from __future__ import annotations

import html
from pathlib import Path
from typing import Dict, List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT_DIR / "internship_applications.csv"
CSS_PATH = Path(__file__).resolve().parent / "assets" / "style.css"

STAGE_ORDER = ["Applied", "Task Submitted", "Interview", "Selected", "Joined"]
TASK_SUBMISSION_DATE_COLUMN = "task_submission_date"
LEGACY_TASK_SUBMISSION_DATE_COLUMN = "task_submitted_date"
STAGE_DATE_COLUMNS = {
    "Task Submitted": TASK_SUBMISSION_DATE_COLUMN,
    "Interview": "interview_date",
    "Selected": "selection_date",
    "Joined": "joining_date",
}
REQUIRED_COLUMNS = {
    "applicant_id",
    "college",
    "application_date",
    "track",
    "source",
    "stage_reached",
    "application_status",
    "days_to_join",
    *STAGE_DATE_COLUMNS.values(),
}
COLORS = {
    "background": "#0B1220",
    "surface": "#111C30",
    "card": "#16243A",
    "blue": "#4F8EF7",
    "cyan": "#36CFC9",
    "text": "#F4F7FB",
    "muted": "#94A3B8",
    "border": "#26364F",
}


@st.cache_data(show_spinner="Loading and validating application data…")
def load_data(csv_path: str) -> pd.DataFrame:
    """Load the source CSV and validate its analytical fields."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset not found at {path}. Keep internship_applications.csv "
            "in the project root."
        )

    data = pd.read_csv(path)
    if (
        TASK_SUBMISSION_DATE_COLUMN in data.columns
        and LEGACY_TASK_SUBMISSION_DATE_COLUMN in data.columns
    ):
        raise ValueError(
            "The dataset contains both task submission date columns; "
            "keep only task_submission_date."
        )
    if (
        TASK_SUBMISSION_DATE_COLUMN not in data.columns
        and LEGACY_TASK_SUBMISSION_DATE_COLUMN in data.columns
    ):
        data = data.rename(
            columns={
                LEGACY_TASK_SUBMISSION_DATE_COLUMN: TASK_SUBMISSION_DATE_COLUMN
            }
        )

    missing_columns = sorted(REQUIRED_COLUMNS.difference(data.columns))
    if missing_columns:
        raise ValueError(
            "The dataset is missing required columns: "
            + ", ".join(missing_columns)
        )
    if data.empty:
        raise ValueError("The dataset contains no application records.")
    if data["applicant_id"].isna().any() or data["applicant_id"].duplicated().any():
        raise ValueError("Applicant IDs must be present and unique.")

    data = data.copy()
    date_columns = [
        "application_date",
        "task_assigned_date",
        TASK_SUBMISSION_DATE_COLUMN,
        "interview_date",
        "selection_date",
        "joining_date",
    ]
    for column in date_columns:
        if column not in data.columns:
            continue
        raw_dates = data[column].astype("string").str.strip()
        present_dates = raw_dates.notna() & raw_dates.ne("")
        parsed_dates = pd.to_datetime(raw_dates.where(present_dates), errors="coerce")
        invalid_dates = present_dates & parsed_dates.isna()
        if invalid_dates.any():
            examples = raw_dates[invalid_dates].head(3).tolist()
            raise ValueError(
                f"Invalid dates in {column}: {', '.join(examples)}."
            )
        data[column] = parsed_dates

    if data["application_date"].isna().any():
        raise ValueError("Every application must have a valid application date.")

    unknown_stages = sorted(set(data["stage_reached"].dropna()) - set(STAGE_ORDER))
    if data["stage_reached"].isna().any() or unknown_stages:
        details = f" Unknown stages: {', '.join(unknown_stages)}." if unknown_stages else ""
        raise ValueError(f"Every record must have a recognized funnel stage.{details}")

    stage_rank = data["stage_reached"].map(
        {stage: index for index, stage in enumerate(STAGE_ORDER)}
    )
    for index, stage in enumerate(STAGE_ORDER[1:], start=1):
        milestone_date = data[STAGE_DATE_COLUMNS[stage]]
        reached_stage = stage_rank.ge(index)
        if not milestone_date.notna().equals(reached_stage):
            raise ValueError(
                f"The {stage} milestone dates do not align with stage_reached."
            )

    joined = data["stage_reached"].eq("Joined")
    if not data["application_status"].eq("Joined").equals(joined):
        raise ValueError(
            "Joined stage records and application_status='Joined' do not match."
        )

    days_to_join = pd.to_numeric(data["days_to_join"], errors="coerce")
    invalid_durations = data["days_to_join"].notna() & days_to_join.isna()
    if invalid_durations.any():
        raise ValueError("days_to_join contains non-numeric values.")
    if not days_to_join.notna().equals(joined):
        raise ValueError(
            "days_to_join must be populated only for candidates who joined."
        )
    if (days_to_join.dropna() < 0).any():
        raise ValueError("days_to_join cannot contain negative durations.")
    data["days_to_join"] = days_to_join

    for earlier, later in zip(date_columns, date_columns[1:]):
        if earlier not in data.columns or later not in data.columns:
            continue
        both_present = data[earlier].notna() & data[later].notna()
        if (data.loc[both_present, earlier] > data.loc[both_present, later]).any():
            raise ValueError(f"Milestone dates are out of order: {earlier}, {later}.")

    for column in ["track", "source", "college"]:
        if data[column].isna().any() or data[column].astype("string").str.strip().eq("").any():
            raise ValueError(f"The {column} column contains missing or blank values.")
    return data


def cumulative_stage_counts(data: pd.DataFrame) -> List[int]:
    stage_rank = data["stage_reached"].map(
        {stage: index for index, stage in enumerate(STAGE_ORDER)}
    )
    return [int(stage_rank.ge(index).sum()) for index in range(len(STAGE_ORDER))]


def calculate_metrics(data: pd.DataFrame) -> Dict[str, object]:
    counts = cumulative_stage_counts(data)
    conversions: List[float] = []
    for previous, current in zip(counts, counts[1:]):
        conversions.append(current / previous * 100 if previous else 0.0)

    joined = data.loc[data["application_status"].eq("Joined")]
    average_days = (
        float(joined["days_to_join"].mean()) if not joined.empty else None
    )
    overall_rate = counts[-1] / counts[0] * 100 if counts[0] else 0.0
    return {
        "total_applications": counts[0],
        "selected_candidates": counts[3],
        "joined_candidates": counts[4],
        "overall_conversion": overall_rate,
        "stage_counts": counts,
        "stage_conversions": conversions,
        "average_days_to_join": average_days,
    }


def weekly_applications(data: pd.DataFrame) -> pd.DataFrame:
    weekly = data.assign(
        week_start=data["application_date"].dt.to_period("W-SUN").dt.start_time
    )
    return (
        weekly.groupby("week_start", as_index=False)
        .size()
        .rename(columns={"size": "applications"})
        .sort_values("week_start")
    )


def top_joined_colleges(data: pd.DataFrame) -> pd.DataFrame:
    joined = data.loc[data["application_status"].eq("Joined")]
    return (
        joined.groupby("college", as_index=False)
        .size()
        .rename(columns={"size": "joined_candidates"})
        .sort_values(
            ["joined_candidates", "college"], ascending=[False, True]
        )
        .head(5)
    )


def selected_source_share(data: pd.DataFrame) -> pd.DataFrame:
    selected = data.loc[data["stage_reached"].isin(["Selected", "Joined"])]
    if selected.empty:
        return pd.DataFrame(columns=["source", "selected_candidates", "share_pct"])
    shares = (
        selected.groupby("source", as_index=False)
        .size()
        .rename(columns={"size": "selected_candidates"})
    )
    shares["share_pct"] = shares["selected_candidates"] / len(selected) * 100
    return shares.sort_values(
        ["share_pct", "source"], ascending=[False, True]
    )


def read_stylesheet() -> str:
    if not CSS_PATH.is_file():
        raise FileNotFoundError(f"Dashboard stylesheet not found at {CSS_PATH}.")
    return CSS_PATH.read_text(encoding="utf-8")


def render_kpi(label: str, value: str, detail: str, accent: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card" style="--kpi-accent: {accent}">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="kpi-detail">{html.escape(detail)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plot(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter, Segoe UI, sans-serif", "color": COLORS["text"]},
        margin={"l": 12, "r": 18, "t": 28, "b": 12},
        hoverlabel={
            "bgcolor": COLORS["card"],
            "bordercolor": COLORS["border"],
            "font": {"color": COLORS["text"]},
        },
        legend={"font": {"color": COLORS["muted"]}},
    )
    fig.update_xaxes(
        gridcolor=COLORS["border"],
        zerolinecolor=COLORS["border"],
        linecolor=COLORS["border"],
        tickfont={"color": COLORS["muted"]},
        title_font={"color": COLORS["muted"]},
    )
    fig.update_yaxes(
        gridcolor=COLORS["border"],
        zerolinecolor=COLORS["border"],
        linecolor=COLORS["border"],
        tickfont={"color": COLORS["muted"]},
        title_font={"color": COLORS["muted"]},
    )
    return fig


def render_funnel(data: pd.DataFrame, metrics: Dict[str, object]) -> None:
    counts = metrics["stage_counts"]
    conversions = metrics["stage_conversions"]
    if not counts[0]:
        st.info("No applications match the current filters.")
        return

    labels = [
        "Baseline",
        *[f"{rate:.2f}% from previous stage" for rate in conversions],
    ]
    fig = go.Figure(
        go.Funnel(
            y=STAGE_ORDER,
            x=counts,
            text=labels,
            textposition="inside",
            textfont={"color": COLORS["text"], "size": 12},
            marker={
                "color": [
                    "#4F8EF7",
                    "#4C9CF3",
                    "#43AAE8",
                    "#3DB9DE",
                    "#36CFC9",
                ],
                "line": {"color": COLORS["background"], "width": 1},
            },
            textinfo="value+text",
            customdata=[
                [count, label] for count, label in zip(counts, labels)
            ],
            hovertemplate=(
                "<b>%{y}</b><br>Candidates: %{customdata[0]:,.0f}"
                "<br>Stage progression: %{customdata[1]}<extra></extra>"
            ),
            connector={"line": {"color": COLORS["border"], "width": 1}},
        )
    )
    fig.update_layout(
        funnelmode="stack",
        xaxis_title="Candidates",
        yaxis_title="",
    )
    st.plotly_chart(
        style_plot(fig, 400),
        width="stretch",
        config={"responsive": True, "displayModeBar": False},
    )


def render_weekly_trend(data: pd.DataFrame) -> None:
    weekly = weekly_applications(data)
    if weekly.empty:
        st.info("No application dates are available for the current filters.")
        return

    fig = px.line(
        weekly,
        x="week_start",
        y="applications",
        markers=True,
        custom_data=["week_start"],
    )
    fig.update_traces(
        line={"color": COLORS["blue"], "width": 3},
        marker={"color": COLORS["cyan"], "size": 7},
        fill="tozeroy",
        fillcolor="rgba(79,142,247,0.10)",
        hovertemplate=(
            "Week starting %{x|%b %d, %Y}<br>"
            "Applications: %{y:,}<extra></extra>"
        ),
    )
    fig.update_layout(
        xaxis_title="Week Start",
        yaxis_title="Number of Applications",
        xaxis={"tickformat": "%b %d", "tickangle": -25},
        yaxis={"rangemode": "tozero"},
    )
    st.plotly_chart(
        style_plot(fig, 360),
        width="stretch",
        config={"responsive": True, "displayModeBar": False},
    )


def render_top_colleges(data: pd.DataFrame) -> None:
    colleges = top_joined_colleges(data)
    if colleges.empty:
        st.info("No joined candidates match the current filters.")
        return

    fig = px.bar(
        colleges,
        x="joined_candidates",
        y="college",
        orientation="h",
        text="joined_candidates",
        custom_data=["joined_candidates"],
    )
    fig.update_traces(
        marker={
            "color": colleges["joined_candidates"],
            "colorscale": [[0, "#2878D0"], [1, COLORS["cyan"]]],
            "line": {"width": 0},
        },
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{y}<br>Joined candidates: %{customdata[0]}<extra></extra>",
    )
    fig.update_layout(
        xaxis_title="Joined Candidates",
        yaxis_title="",
        showlegend=False,
        xaxis={"rangemode": "tozero"},
        yaxis={"categoryorder": "total ascending"},
    )
    st.plotly_chart(
        style_plot(fig, max(320, 56 * len(colleges) + 60)),
        width="stretch",
        config={"responsive": True, "displayModeBar": False},
    )


def render_selected_source_share(data: pd.DataFrame) -> None:
    shares = selected_source_share(data)
    if shares.empty:
        st.info("No selected candidates match the current filters.")
        return

    fig = px.bar(
        shares,
        x="share_pct",
        y="source",
        orientation="h",
        text="share_pct",
        custom_data=["selected_candidates"],
    )
    fig.update_traces(
        marker={"color": COLORS["cyan"], "line": {"width": 0}},
        texttemplate="%{x:.1f}%",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "%{y}<br>Share of selected candidates: %{x:.2f}%"
            "<br>Selected candidates: %{customdata[0]}<extra></extra>"
        ),
    )
    fig.update_layout(
        xaxis_title="Share of Selected Candidates",
        yaxis_title="",
        showlegend=False,
        xaxis={"ticksuffix": "%", "rangemode": "tozero"},
        yaxis={"categoryorder": "total ascending"},
    )
    st.plotly_chart(
        style_plot(fig, max(320, 56 * len(shares) + 60)),
        width="stretch",
        config={"responsive": True, "displayModeBar": False},
    )


def reset_filters(sources: List[str], track: str) -> None:
    st.session_state["source_filter"] = sources
    st.session_state["track_filter"] = track


def render_dashboard(data: pd.DataFrame) -> None:
    st.markdown(f"<style>{read_stylesheet()}</style>", unsafe_allow_html=True)

    source_options = sorted(data["source"].unique().tolist())
    track_options = sorted(data["track"].unique().tolist())
    if "source_filter" not in st.session_state:
        st.session_state["source_filter"] = source_options
    if "track_filter" not in st.session_state:
        st.session_state["track_filter"] = track_options[0]

    with st.sidebar:
        st.markdown(
            '<div class="sidebar-brand"><span class="brand-mark">Q</span>'
            '<div><div class="brand-name">QuantNexs</div>'
            '<div class="brand-caption">Talent analytics</div></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="sidebar-heading">FILTERS</div>', unsafe_allow_html=True)
        selected_sources = st.multiselect(
            "Application Source",
            options=source_options,
            key="source_filter",
            help="Choose one or more sources. Clear the selection to show an empty result.",
        )
        selected_track = st.selectbox(
            "Internship Track",
            options=track_options,
            key="track_filter",
        )
        st.button(
            "Reset filters",
            use_container_width=True,
            on_click=reset_filters,
            args=(source_options, track_options[0]),
        )
        st.markdown(
            '<div class="sidebar-note">The available dataset contains one '
            'internship track.</div>',
            unsafe_allow_html=True,
        )

    filtered = data.loc[
        data["source"].isin(selected_sources)
        & data["track"].eq(selected_track)
    ].copy()
    metrics = calculate_metrics(filtered)

    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow"><span class="status-dot"></span> RECRUITMENT INTELLIGENCE</div>
            <h1>Internship Funnel Analytics</h1>
            <div class="hero-subtitle">Recruitment Performance Overview <span>·</span> July–December 2026</div>
            <p class="hero-description">
                A clear view of candidate progression, application activity, and
                joining outcomes across the internship recruitment funnel.
            </p>
            <div class="dataset-badge"><span></span> Synthetic dataset · For analytical demonstration</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-kicker">AT A GLANCE</div>', unsafe_allow_html=True)
    kpi_columns = st.columns(4, gap="medium")
    with kpi_columns[0]:
        render_kpi(
            "Total Applications",
            f"{metrics['total_applications']:,}",
            "In the current filter selection",
            COLORS["blue"],
        )
    with kpi_columns[1]:
        render_kpi(
            "Selected Candidates",
            f"{metrics['selected_candidates']:,}",
            "Reached Selected or Joined stage",
            "#7C83FD",
        )
    with kpi_columns[2]:
        render_kpi(
            "Joined Candidates",
            f"{metrics['joined_candidates']:,}",
            "Completed the recruitment funnel",
            COLORS["cyan"],
        )
    with kpi_columns[3]:
        render_kpi(
            "Overall Conversion",
            f"{metrics['overall_conversion']:.2f}%",
            "Joined candidates ÷ applications",
            "#F2B766",
        )

    st.markdown('<div class="section-heading">Recruitment Funnel</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-caption">Cumulative candidates at each stage. '
        'Each transition rate uses the previous stage as its denominator.</div>',
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        render_funnel(filtered, metrics)

    trend_col, college_col = st.columns([1.15, 1], gap="medium")
    with trend_col:
        st.markdown('<div class="section-heading">Weekly Application Trend</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-caption">Applications by Monday-based week, '
            'sorted chronologically.</div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            render_weekly_trend(filtered)
    with college_col:
        st.markdown('<div class="section-heading">Top Five Colleges</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-caption">Colleges with the most joined candidates.</div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            render_top_colleges(filtered)

    source_col, timing_col = st.columns([1.15, 1], gap="medium")
    with source_col:
        st.markdown(
            '<div class="section-heading">Selected Candidate Share by Source</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="section-caption">Contribution to all selected candidates '
            'in the current filter selection—not source-specific conversion.</div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            render_selected_source_share(filtered)
    with timing_col:
        st.markdown('<div class="section-heading">Average Days to Join</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-caption">Joining timeline for completed journeys.</div>',
            unsafe_allow_html=True,
        )
        average_days = metrics["average_days_to_join"]
        if average_days is None:
            average_value = "—"
            average_detail = "No joined candidates in this filter selection"
        else:
            average_value = f"{average_days:.2f} days"
            average_detail = (
                f"Calculated from {metrics['joined_candidates']:,} joined candidates only"
            )
        with st.container(border=True):
            render_kpi(
                "Average Days to Join",
                average_value,
                average_detail,
                COLORS["cyan"],
            )
            st.markdown(
                '<div class="metric-note">Candidates who did not join are excluded; '
                'their missing durations are not treated as zero.</div>',
                unsafe_allow_html=True,
            )

    st.markdown(
        '<div class="footer-note">All measures reflect the selected filters. '
        'This synthetic dataset is for analytical demonstration and does not '
        'represent real recruitment outcomes.</div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="Internship Funnel Analytics",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    try:
        data = load_data(str(DATA_PATH))
        render_dashboard(data)
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as error:
        st.error(f"Dashboard data validation failed: {error}")
        st.stop()


if __name__ == "__main__":
    main()
