import streamlit as st
import sys
import os

# --- Page Configuration ---
st.set_page_config(
    page_title="CryptoSight Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Ensure the parent directory containing 'students' is in the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# --- Module Imports ---
try:
    from students import xrp
except ImportError as e:
    st.error(f"Failed to import a student module: {e}. Please ensure files like 'students/bitcoin.py' exist.")

# --- Fallback Functions for Missing Modules ---
def missing_module_fallback(crypto, tab_type):
    """Placeholder function for missing student modules."""
    st.warning(f"⚠️ **{crypto} {tab_type} Tab Not Implemented**")
    st.markdown(
        f"The module for **{crypto}** is missing. A student needs to create "
        f"`students/{crypto.lower()}.py` and define the required functions."
    )

def get_fallback_functions(crypto):
    """Returns fallback functions for a missing module."""
    return (
        lambda c: missing_module_fallback(crypto, "History"),
        lambda c: missing_module_fallback(crypto, "Prediction")
    )

# --- Crypto-Module Mapping ---
CRYPTO_MAP = {
    # "Bitcoin (BTC)": {
    #     "module": bitcoin if 'bitcoin' in locals() else None,
    #     "history": "render_btc_history",
    #     "prediction": "render_btc_prediction",
    # },
    # "Ethereum (ETH)": {
    #     "module": ethereum if 'ethereum' in locals() else None,
    #     "history": "render_eth_history",
    #     "prediction": "render_eth_prediction",
    # },
    "Ripple (XRP)": {
        "module": xrp if 'xrp' in locals() else None,
        "history": "render_xrp_history",
        "prediction": "render_xrp_prediction",
    },
    # "Solana (SOL)": {
    #     "module": solana if 'solana' in locals() else None,
    #     "history": "render_sol_history",
    #     "prediction": "render_sol_prediction",
    # },
}

# --- Global Styling (Light Mode + Typography) ---
st.markdown("""
    <style>
        /* Main Title Styling */
        .main-title {
            text-align: center;
            font-size: 3rem;
            font-weight: 700;
            color: #1E1E1E;
            margin-bottom: 0.2rem;
        }

        /* Tagline Styling */
        .tagline {
            text-align: center;
            font-size: 1.1rem;
            font-family: 'Roboto', sans-serif;
            color: #555;
            margin-top: -5px;
        }

        /* Import Roboto Font */
        @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500&display=swap');
    </style>
""", unsafe_allow_html=True)

# --- Main Function ---
def main():
    """Main function to run the Streamlit application."""

    # Main title and tagline
    st.markdown('<h1 class="main-title">💎 CryptoSight</h1>', unsafe_allow_html=True)
    st.markdown('<p class="tagline">AI-Powered Insights for Smarter Crypto Investing</p>', unsafe_allow_html=True)

    # --- Sidebar Selection ---
    st.sidebar.header("Cryptocurrency Selection")
    crypto_options = list(CRYPTO_MAP.keys())

    selected_crypto_key = st.sidebar.selectbox(
        "Choose a Cryptocurrency:",
        crypto_options
    )

    config = CRYPTO_MAP.get(selected_crypto_key, {})
    module = config.get("module")

    # Fallback handling
    if module:
        render_history = getattr(module, config["history"], get_fallback_functions(selected_crypto_key)[0])
        render_prediction = getattr(module, config["prediction"], get_fallback_functions(selected_crypto_key)[1])
    else:
        render_history, render_prediction = get_fallback_functions(selected_crypto_key)

    # --- Tabs ---
    crypto_abbr = selected_crypto_key.split('(')[-1].strip(')')
    tab_history_title = f"{crypto_abbr} History"
    tab_prediction_title = f"{crypto_abbr} Prediction"

    tab_history, tab_prediction = st.tabs([tab_history_title, tab_prediction_title])

    with tab_history:
        render_history(selected_crypto_key)

    with tab_prediction:
        render_prediction(selected_crypto_key)


if __name__ == "__main__":
    main()
