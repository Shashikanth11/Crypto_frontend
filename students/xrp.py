# students/xrp.py
import json
import time
from urllib import request as urlrequest, parse as urlparse, error as urlerror
import pandas as pd
import streamlit as st
import altair as alt

# ---------------------- #
# Helper Functions
# ---------------------- #
def pct_change_first_last(series):
    try:
        first = float(series.iloc[0])
        last = float(series.iloc[-1])
        if first == 0 or pd.isna(first) or pd.isna(last):
            return last, float("nan")
        return last, (last / first - 1.0) * 100.0
    except Exception:
        return float("nan"), float("nan")


@st.cache_data(ttl=300)
def fetch_ohlc_kraken_xrp(days: int = 30) -> pd.DataFrame:
    """Fetch daily OHLC data for XRP/AUD from Kraken for the past N days."""
    since_unix = int(time.time()) - days * 86400
    params = {"pair": "XRPAUD", "interval": 1440, "since": since_unix}
    url = "https://api.kraken.com/0/public/OHLC?" + urlparse.urlencode(params)

    with urlrequest.urlopen(url, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    if payload.get("error"):
        raise RuntimeError(f"Kraken error: {payload['error']}")

    result = payload["result"]
    pair_key = next(k for k in result.keys() if k != "last")
    cols = ["time", "open", "high", "low", "close", "vwap", "volume", "count"]
    df = pd.DataFrame(result[pair_key], columns=cols)

    # Convert types
    df["time"] = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("UTC").dt.tz_localize(None)
    num_cols = ["open", "high", "low", "close", "vwap", "volume", "count"]
    df[num_cols] = df[num_cols].apply(pd.to_numeric, errors="coerce")
    df = df.sort_values("time").reset_index(drop=True)
    return df

# ---------------------- #
# XRP History Display
# ---------------------- #
def render_xrp_history(selected_crypto=None):
    st.header("📈 Ripple(XRP) Historical Data")
    st.caption("Data source: Kraken OHLC (daily, UTC)")

    period_options = ["Last 7 days", "Last 30 days", "Last quarter", "Last year"]
    default_period = st.session_state.get("xrp_history_period", "Last 7 days")
    try:
        default_idx = period_options.index(default_period)
    except ValueError:
        default_idx = 0

    col1, _ = st.columns([1, 2])
    with col1:
        period = st.radio(
            "Select period",
            options=period_options,
            index=default_idx,
            key="xrp_period",
        )
        fetch_btn = st.button("Fetch", use_container_width=True)
        refresh_btn = st.button("Refresh data", use_container_width=True)

    days_map = {"Last 7 days": 7, "Last 30 days": 30, "Last quarter": 90, "Last year": 365}
    days = days_map[period]
    st.session_state["xrp_history_period"] = period

    if fetch_btn or (refresh_btn and "xrp_history_df" in st.session_state):
        try:
            df_fetched = fetch_ohlc_kraken_xrp(days)
            if df_fetched.empty:
                st.warning("No data returned from Kraken.")
            else:
                st.session_state["xrp_history_df"] = df_fetched
                st.session_state["xrp_history_days"] = days
        except Exception as e:
            st.error(f"Failed to fetch Kraken data: {e}")

    if "xrp_history_df" in st.session_state:
        df = st.session_state["xrp_history_df"].copy()
        df_range = df.tail(days)

        start_date = df_range['time'].iloc[0].date()
        end_date = df_range['time'].iloc[-1].date()
        st.success(f"Showing {len(df_range)} records for {period} — {start_date} → {end_date}")

        metric = st.radio(
            "Select series to plot",
            options=["Close", "High", "Low", "Open"],
            index=0,
            key="xrp_metric",
            horizontal=True
        )

        col_data = df_range[metric.lower()]
        last_val, pct = pct_change_first_last(col_data)
        avg_val = float(col_data.mean()) if not col_data.isna().all() else float("nan")

        c1, c2 = st.columns(2)
        c1.metric(f"{metric} (Last)", f"${last_val:,.4f}", f"{pct:+.2f}% vs start")
        c2.metric(f"{metric} (Avg)", f"${avg_val:,.4f}")

        # Historical chart
        chart = (
            alt.Chart(df_range)
            .mark_area(clip=True, color='rgba(31, 119, 180, 0.2)')
            .encode(
                x=alt.X("time:T", title="Date"),
                y=alt.Y(f"{metric.lower()}:Q", title=f"{metric} Price (AUD)"),
                tooltip=[
                    alt.Tooltip("time:T", title="Date"),
                    alt.Tooltip("open:Q", title="Open"),
                    alt.Tooltip("high:Q", title="High"),
                    alt.Tooltip("low:Q", title="Low"),
                    alt.Tooltip("close:Q", title="Close"),
                ]
            )
        ).interactive()

        line = (
            alt.Chart(df_range)
            .mark_line(color='steelblue', size=2)
            .encode(x="time:T", y=f"{metric.lower()}:Q")
        )

        # Highlight the last point
        last_point = df_range.tail(1)
        highlight = (
            alt.Chart(last_point)
            .mark_circle(color='red', size=100)
            .encode(x="time:T", y=f"{metric.lower()}:Q")
        )
        st.altair_chart(chart + line + highlight, use_container_width=True)

        with st.expander("Preview last rows in window"):
             st.dataframe(df_range.tail(15), use_container_width=True)
    else:
        st.info("Click **Fetch** to load XRP history from Kraken.")

# ---------------------- #
# XRP Prediction
# ---------------------- #
def render_xrp_prediction(selected_crypto=None):
    st.header("🤖 Ripple(XRP) ML Prediction")
    col1, _ = st.columns([1, 2])
    with col1:
        run_btn = st.button("Predict Tomorrow's High", type="primary", use_container_width=True)

    if run_btn:
        api_url = "https://xrp-api.onrender.com/predict/XRP"
        try:
            # Fetch historical data for context window
            if "xrp_history_df" in st.session_state:
                hist_df = st.session_state["xrp_history_df"].copy().tail(15)
            else:
                hist_df = fetch_ohlc_kraken_xrp(15)

            hist_df = hist_df.sort_values("time").reset_index(drop=True)
            as_of_ts = pd.to_datetime(hist_df["time"].iloc[-1])
            start_ts = as_of_ts - pd.Timedelta(days=14)
            pred_for_ts = as_of_ts + pd.Timedelta(days=1)

            # Function to fetch prediction with retries
            def fetch_prediction():
                try:
                    with st.spinner("Contacting prediction server…"):
                        with urlrequest.urlopen(api_url, timeout=25) as resp:
                            return json.loads(resp.read().decode("utf-8"))
                except urlerror.URLError:
                    st.warning("Server may be idle — retrying in a few seconds…")
                    time.sleep(8)
                    return fetch_prediction()
                except Exception:
                    # Ping health endpoint as fallback
                    ok = False
                    with st.status("Warming up the prediction service…", expanded=True) as status:
                        for _ in range(6):
                            try:
                                status.update(label="Pinging health endpoint…", state="running")
                                r = urlrequest.urlopen("https://xrp-api.onrender.com/health/", timeout=10)
                                if getattr(r, "status", 200) == 200:
                                    ok = True
                                    status.update(label="Service awake. Fetching prediction…", state="running")
                                    with urlrequest.urlopen(api_url, timeout=35) as resp:
                                        pred_payload = json.loads(resp.read().decode("utf-8"))
                                    status.update(label="Prediction ready.", state="complete")
                                    return pred_payload
                            except Exception:
                                time.sleep(5)
                    if not ok:
                        status.update(label="Service appears down. Please try again later.", state="error")
                        st.info("Tip: open the API health page to wake it: https://xrp-api.onrender.com/health/")
                        return None

            pred_payload = fetch_prediction()
            if pred_payload is None:
                return

            # Extract prediction
            y_hat = pred_payload.get("next_day_high_prediction")
            target_date = pred_payload.get("target_date")
            status = pred_payload.get("status")

            if status == "success" and y_hat is not None:
                st.metric(
                    label=f"Predicted HIGH Price Tomorrow (Day +1 → {target_date})",
                    value=f"${float(y_hat):,.4f}"
                )

                # Show context window
                st.info(
                    f"Context (UTC):\n"
                    f"• Window: {start_ts.date()} → {as_of_ts.date()}\n"
                    f"• Next-day target: {pred_for_ts.date()}"
                )

            else:
                st.warning("Prediction value not found in API response.")

        except Exception as e:
            st.error(f"Prediction failed: {e}")
