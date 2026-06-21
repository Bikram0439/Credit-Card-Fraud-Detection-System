"""
Credit Card Fraud Detection System - COMPLETE BANK-LEVEL VERSION
Opens separate OTP verification page in browser + Auto-refresh on verification
"""

import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import uuid
import requests
import hashlib
import webbrowser
import time
import warnings
warnings.filterwarnings('ignore')

# ============================================
# API CONFIGURATION
# ============================================
API_BASE_URL = "http://127.0.0.1:3000"

# ============================================
# SESSION INITIALIZATION
# ============================================
def init_session():
    """Initialize all session state variables"""
    if 'prediction_history' not in st.session_state:
        st.session_state.prediction_history = []
    if 'current_transaction_id' not in st.session_state:
        st.session_state.current_transaction_id = None
    if 'otp_sent' not in st.session_state:
        st.session_state.otp_sent = False
    if 'otp_verified' not in st.session_state:
        st.session_state.otp_verified = False
    if 'verification_email' not in st.session_state:
        st.session_state.verification_email = None
    if 'auth_token' not in st.session_state:
        st.session_state.auth_token = None
    if 'user_info' not in st.session_state:
        st.session_state.user_info = None
    if 'show_otp_section' not in st.session_state:
        st.session_state.show_otp_section = False
    if 'device_id' not in st.session_state:
        st.session_state.device_id = None
    if 'otp_test_code' not in st.session_state:
        st.session_state.otp_test_code = None
    if 'send_otp_clicked' not in st.session_state:
        st.session_state.send_otp_clicked = False
    if 'last_checked_transaction' not in st.session_state:
        st.session_state.last_checked_transaction = None

init_session()

# ============================================
# HELPER FUNCTIONS
# ============================================

def get_device_id():
    if st.session_state.device_id is None:
        st.session_state.device_id = "device_" + hashlib.md5(str(st.session_state).encode()).hexdigest()[:16]
    return st.session_state.device_id

# ============================================
# API FUNCTIONS
# ============================================

def check_backend_health():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=3)
        return response.status_code == 200
    except:
        return False

def register_user(name, email, phone, location):
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/register",
            json={"name": name, "email": email, "phone": phone, "location": location},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                st.session_state.auth_token = data.get("token")
                st.session_state.user_info = data.get("user")
                return True, data.get("message")
            return False, data.get("error", "Registration failed")
        return False, f"Server error: {response.status_code}"
    except Exception as e:
        return False, f"Error: {str(e)}"

def login_user(email):
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/login",
            json={"email": email},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                st.session_state.auth_token = data.get("token")
                st.session_state.user_info = data.get("user")
                return True, data.get("message")
            return False, data.get("error", "Login failed")
        return False, f"Server error: {response.status_code}"
    except Exception as e:
        return False, f"Error: {str(e)}"

def logout_user():
    st.session_state.auth_token = None
    st.session_state.user_info = None
    st.session_state.prediction_history = []
    st.session_state.current_transaction_id = None
    st.session_state.otp_sent = False
    st.session_state.otp_verified = False
    st.session_state.send_otp_clicked = False
    st.session_state.last_checked_transaction = None
    st.success("✅ Logged out successfully!")

def process_transaction(amount, ml_probability, hour, location, is_international, txn_count_1hr):
    try:
        headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}
        response = requests.post(
            f"{API_BASE_URL}/api/process-transaction",
            json={
                "amount": amount,
                "mlProbability": ml_probability,
                "hour": hour,
                "currentDeviceId": get_device_id(),
                "currentLocation": location,
                "isInternational": is_international,
                "txnCount1hr": txn_count_1hr
            },
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Transaction error: {str(e)}")
        return None

def check_transaction_status(transaction_id):
    """Check if transaction is verified"""
    try:
        headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}
        response = requests.get(
            f"{API_BASE_URL}/api/transaction-status/{transaction_id}",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("verified", False), data.get("result", "")
        return False, ""
    except:
        return False, ""

def send_otp_for_transaction(transaction_id):
    """Send OTP for transaction verification"""
    
    print("🔥 NOW FUNCTION WILL RUN")
    print("="*50)
    print("🔥 STEP 2: API FUNCTION CALLED")
    print(f"📌 Transaction ID received: {transaction_id}")
    print(f"📌 Auth Token: {st.session_state.auth_token}")
    print("="*50)
    
    if not st.session_state.auth_token:
        print("❌ ERROR: No auth token found!")
        return False, "No auth token", None
    
    try:
        headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}
        print(f"📡 STEP 3: Making POST request to {API_BASE_URL}/api/send-otp")
        
        response = requests.post(
            f"{API_BASE_URL}/api/send-otp",
            json={"transactionId": transaction_id},
            headers=headers,
            timeout=10
        )
        
        print(f"📡 Response Status Code: {response.status_code}")
        print(f"📡 Response Text: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            return data.get("success", False), data.get("message", ""), data.get("testOtp")
        else:
            return False, f"HTTP Error: {response.status_code}", None
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False, str(e), None

def verify_otp_for_transaction(transaction_id, otp):
    try:
        headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}
        response = requests.post(
            f"{API_BASE_URL}/api/verify-otp",
            json={"transactionId": transaction_id, "otp": otp},
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("success", False), data.get("message", "")
        return False, f"Server error: {response.status_code}"
    except Exception as e:
        return False, f"Error: {str(e)}"

def get_user_transactions():
    try:
        headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}
        response = requests.get(f"{API_BASE_URL}/api/transactions", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except:
        return []

def get_user_stats():
    try:
        headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}
        response = requests.get(f"{API_BASE_URL}/api/stats", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None

# ============================================
# ML MODEL FUNCTIONS
# ============================================

def create_gauge_chart(probability, title="Risk Score"):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=probability * 100,
        title={'text': title},
        domain={'x': [0, 1], 'y': [0, 1]},
        gauge={
            'axis': {'range': [None, 100]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, 30], 'color': "lightgreen"},
                {'range': [30, 70], 'color': "yellow"},
                {'range': [70, 100], 'color': "salmon"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': probability * 100
            }
        }
    ))
    fig.update_layout(height=300)
    return fig

# ============================================
# LOAD ML MODELS
# ============================================
@st.cache_resource
def load_models():
    try:
        model = joblib.load('models/random_forest_model.pkl')
        scaler = joblib.load('models/scaler.pkl')
        feature_names = joblib.load('models/feature_names.pkl')
        return model, scaler, feature_names
    except Exception as e:
        st.error(f"Error loading models: {e}")
        return None, None, None

model, scaler, feature_names = load_models()

# ============================================
# PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="Fraud Detection System",
    page_icon="💳",
    layout="wide"
)

st.markdown("""
<style>
    .stButton > button { width: 100%; background-color: #ff4b4b; color: white; font-weight: bold; }
    .success-box { background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%); padding: 25px; border-radius: 15px; border-left: 6px solid #28a745; }
    .warning-box { background: linear-gradient(135deg, #fff3cd 0%, #ffe69e 100%); padding: 25px; border-radius: 15px; border-left: 6px solid #ffc107; }
    .danger-box { background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%); padding: 25px; border-radius: 15px; border-left: 6px solid #dc3545; }
    .verified-box { background: linear-gradient(135deg, #c3e6cb 0%, #a3d9a5 100%); padding: 25px; border-radius: 15px; border-left: 6px solid #28a745; }
    .user-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 15px; color: white; }
    .backend-connected { background-color: #d4edda; padding: 10px; border-radius: 8px; text-align: center; }
    .backend-disconnected { background-color: #f8d7da; padding: 10px; border-radius: 8px; text-align: center; }
</style>
""", unsafe_allow_html=True)

# ============================================
# SIDEBAR
# ============================================
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/credit-card.png", width=80)
    st.title("💳 Fraud Detection")
    
    backend_running = check_backend_health()
    if backend_running:
        st.markdown('<div class="backend-connected">✅ Connected to Bank-Level Backend</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="backend-disconnected">❌ Backend Not Connected</div>', unsafe_allow_html=True)
        st.warning("Start backend with: node server.js")
    
    st.markdown("---")
    
    if st.session_state.user_info:
        st.markdown('<div class="user-card">', unsafe_allow_html=True)
        st.markdown(f"**👤 {st.session_state.user_info.get('name', 'User')}**")
        st.markdown(f"📧 {st.session_state.user_info.get('email', '')}")
        st.markdown(f"📍 {st.session_state.user_info.get('location', 'Unknown')}")
        st.markdown(f"🆔 {st.session_state.user_info.get('customerId', '')[:12]}...")
        st.markdown('</div>', unsafe_allow_html=True)
        
        if st.button("🚪 Logout"):
            logout_user()
            st.rerun()
    
    st.markdown("---")
    st.markdown("### 🎯 Fraud Threshold")
    fraud_threshold = st.slider("Decision Threshold", 0.0, 1.0, 0.5, 0.01)
    
    st.markdown("---")
    st.markdown("### 📈 Model Performance")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Precision", "95%")
        st.metric("Recall", "91%")
    with col2:
        st.metric("F1-Score", "93%")
        st.metric("ROC-AUC", "98%")

# ============================================
# MAIN CONTENT
# ============================================
st.title("💳 Bank-Level Credit Card Fraud Detection System")
st.markdown("### AI-Powered Fraud Detection with Device Tracking & Hybrid Risk Engine")

if model is None:
    st.error("⚠️ Model not loaded!")
    st.stop()

# ============================================
# LOGIN / REGISTER SECTION
# ============================================
if not st.session_state.auth_token:
    st.markdown("## 🔐 Welcome to Fraud Detection System")
    
    tab_login, tab_register = st.tabs(["🔑 Login", "📝 Register"])
    
    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email Address", placeholder="user@example.com")
            submitted = st.form_submit_button("Login")
            
            if submitted:
                if email:
                    success, message = login_user(email)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.warning("Please enter email")
    
    with tab_register:
        with st.form("register_form"):
            name = st.text_input("Full Name", placeholder="John Doe")
            email = st.text_input("Email", placeholder="user@example.com")
            phone = st.text_input("Phone Number", placeholder="+1234567890")
            location = st.selectbox("Location", ["India", "USA", "UK", "Canada", "Australia", "Other"])
            submitted = st.form_submit_button("Register")
            
            if submitted:
                if name and email:
                    success, message = register_user(name, email, phone, location)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.warning("Please fill required fields")
    
    st.stop()

# ============================================
# MAIN APP (Logged In)
# ============================================

st.info(f"👋 Welcome back, {st.session_state.user_info.get('name', 'User')}! Your device is being tracked for security.")

tab1, tab2, tab3, tab4 = st.tabs(["🔍 Single Transaction", "📊 Batch Analysis", "📈 Analytics", "🗄️ History"])

# ============================================
# TAB 1: SINGLE TRANSACTION (WITH VERIFICATION CHECK)
# ============================================
with tab1:
    st.markdown("## Enter Transaction Details")
    
    col1, col2 = st.columns(2)
    
    with col1:
        amount = st.number_input("💰 Transaction Amount (₹)", min_value=0.0, value=100.0, step=10.0)
        time_elapsed = st.number_input("⏱️ Time (seconds)", min_value=0, value=50000)
        hour = st.selectbox("🕐 Transaction Hour", list(range(24)), index=14)
    
    with col2:
        v1 = st.slider("V1 (Transaction Pattern)", -5.0, 5.0, 0.0, 0.1)
        v2 = st.slider("V2 (Location Pattern)", -5.0, 5.0, 0.0, 0.1)
        v3 = st.slider("V3 (Time Pattern)", -5.0, 5.0, 0.0, 0.1)
        v4 = st.slider("V4 (Amount Pattern)", -5.0, 5.0, 0.0, 0.1)
    
    with st.expander("🔧 Advanced Features (V5-V11)"):
        col1, col2, col3 = st.columns(3)
        with col1:
            v5 = st.slider("V5", -5.0, 5.0, 0.0, 0.1)
            v6 = st.slider("V6", -5.0, 5.0, 0.0, 0.1)
            v7 = st.slider("V7", -5.0, 5.0, 0.0, 0.1)
        with col2:
            v8 = st.slider("V8", -5.0, 5.0, 0.0, 0.1)
            v9 = st.slider("V9", -5.0, 5.0, 0.0, 0.1)
            v10 = st.slider("V10", -5.0, 5.0, 0.0, 0.1)
        with col3:
            v11 = st.slider("V11", -5.0, 5.0, 0.0, 0.1)
    
    with st.expander("🌍 Additional Transaction Details"):
        col1, col2 = st.columns(2)
        with col1:
            transaction_location = st.selectbox("Transaction Location", ["India", "USA", "UK", "Canada", "Australia", "Other"])
            is_international = 1 if transaction_location != st.session_state.user_info.get('location', 'India') else 0
            if is_international:
                st.warning("🌐 International transaction detected!")
        with col2:
            txn_count_1hr = st.number_input("Transactions in last 1 hour", min_value=0, max_value=50, value=1)
    
    # Check if there's a pending transaction that got verified
    if st.session_state.current_transaction_id and not st.session_state.otp_verified:
        verified, result = check_transaction_status(st.session_state.current_transaction_id)
        if verified:
            st.session_state.otp_verified = True
            st.rerun()
    
    # PREDICTION BUTTON
    if st.button("🔍 Analyze Transaction", type="primary"):
        st.session_state.otp_sent = False
        st.session_state.otp_verified = False
        st.session_state.otp_test_code = None
        st.session_state.send_otp_clicked = False
        
        original_amount = amount
        
        features = {
            'V1': v1, 'V2': v2, 'V3': v3, 'V4': v4,
            'V5': v5, 'V6': v6, 'V7': v7, 'V8': v8,
            'V9': v9, 'V10': v10, 'V11': v11,
            'Amount': amount, 'Time': time_elapsed
        }
        
        input_df = pd.DataFrame([features])
        
        if feature_names:
            for col in feature_names:
                if col not in input_df.columns:
                    input_df[col] = 0
            input_df = input_df[feature_names]
        
        scaled_input_df = input_df.copy()
        if scaler:
            try:
                if 'Amount' in scaled_input_df.columns:
                    amount_vals = scaled_input_df[['Amount']].values.reshape(-1, 1)
                    scaled_input_df['Amount'] = scaler.transform(amount_vals).flatten()
                if 'Time' in scaled_input_df.columns:
                    time_vals = scaled_input_df[['Time']].values.reshape(-1, 1)
                    scaled_input_df['Time'] = scaler.transform(time_vals).flatten()
            except:
                pass
        
        with st.spinner("Analyzing transaction with Hybrid Risk Engine..."):
            ml_probability = model.predict_proba(scaled_input_df)[0][1]
            
            result = process_transaction(
                amount=original_amount,
                ml_probability=ml_probability,
                hour=hour,
                location=transaction_location,
                is_international=is_international,
                txn_count_1hr=txn_count_1hr
            )
        
        if result:
            st.session_state.current_transaction_id = result.get("transactionId")
            
            st.markdown("---")
            st.markdown("## 📊 Analysis Results")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("ML Probability", f"{result.get('mlProbability', 0):.2%}")
            with col2:
                st.metric("Final Risk Score", f"{result.get('finalRiskScore', 0):.2%}")
            with col3:
                st.metric("Decision", result.get('decision', 'UNKNOWN'))
            with col4:
                st.metric("Amount", f"₹{original_amount:,.2f}")
            
            gauge = create_gauge_chart(result.get('finalRiskScore', 0), "Risk Score")
            st.plotly_chart(gauge, use_container_width=True)
            
            st.markdown("### 🚨 Risk Factors Detected")
            risk_factors = result.get('riskFactors', [])
            if risk_factors:
                for factor in risk_factors:
                    st.warning(factor)
            else:
                st.success("✅ No significant risk factors detected")
            
            st.markdown("### 🛡️ Final Decision")
            
            if result.get('action') == "APPROVE":
                st.markdown('<div class="success-box">', unsafe_allow_html=True)
                st.success("### ✅ TRANSACTION APPROVED")
                st.info(f"**Amount:** ₹{original_amount:,.2f}\n**Risk Score:** {result.get('finalRiskScore', 0):.2%}")
                st.balloons()
                st.markdown('</div>', unsafe_allow_html=True)
                
            elif result.get('action') == "BLOCK":
                st.markdown('<div class="danger-box">', unsafe_allow_html=True)
                st.error("### 🔴 TRANSACTION BLOCKED")
                st.error(f"High risk fraud detected!\n**Amount:** ₹{original_amount:,.2f}\n**Risk Score:** {result.get('finalRiskScore', 0):.2%}")
                st.markdown('</div>', unsafe_allow_html=True)
                
            else:  # VERIFY - OTP Required
                st.markdown('<div class="warning-box">', unsafe_allow_html=True)
                st.warning("### ⚠️ OTP VERIFICATION REQUIRED")
                st.info(f"""
                **Transaction flagged for verification!**
                - **Amount:** ₹{original_amount:,.2f}
                - **ML Probability:** {ml_probability:.2%}
                - **Final Risk Score:** {result.get('finalRiskScore', 0):.2%}
                - **Transaction ID:** {st.session_state.current_transaction_id}
                """)
                
                # SIMPLE OTP PAGE LINK
                txn_id = st.session_state.get("current_transaction_id")
                token = st.session_state.get("auth_token")
                
                if txn_id and token:
                    otp_url = f"http://localhost:3000/otp-page?txn={txn_id}&token={token}"
                    
                    st.markdown(f"### [🔐 Click here to open OTP Verification Page]({otp_url})", unsafe_allow_html=True)
                    st.caption("Click the link above to verify your transaction with OTP")
                    
                    # Add a refresh button to check verification status
                    if st.button("🔄 Check Verification Status", key="check_status"):
                        verified, result_msg = check_transaction_status(txn_id)
                        if verified:
                            st.session_state.otp_verified = True
                            st.success("✅ Transaction Verified Successfully!")
                            st.balloons()
                            st.rerun()
                        else:
                            st.info("⏳ Transaction still pending verification. Please complete OTP verification.")
                else:
                    if not txn_id:
                        st.error("❌ No transaction ID found. Please analyze a transaction first.")
                    if not token:
                        st.error("❌ No authentication token found. Please login again.")
                
                st.markdown('</div>', unsafe_allow_html=True)
    
    # Show verified transaction message
    if st.session_state.otp_verified and st.session_state.current_transaction_id:
        st.markdown('<div class="verified-box">', unsafe_allow_html=True)
        st.success(f"### ✅ TRANSACTION VERIFIED SUCCESSFULLY!")
        st.info(f"Transaction ID: {st.session_state.current_transaction_id}\nStatus: APPROVED")
        st.markdown('</div>', unsafe_allow_html=True)

# ============================================
# TAB 2: BATCH ANALYSIS
# ============================================
with tab2:
    st.markdown("## Batch Transaction Analysis")
    uploaded_file = st.file_uploader("Choose CSV file", type="csv")
    
    if uploaded_file is not None:
        batch_data = pd.read_csv(uploaded_file)
        st.write(f"📊 {len(batch_data)} transactions uploaded")
        
        if st.button("🚀 Analyze Batch"):
            if model:
                with st.spinner("Analyzing..."):
                    results = []
                    for idx, row in batch_data.iterrows():
                        input_dict = {col: row[col] if col in row else 0 for col in feature_names}
                        input_df = pd.DataFrame([input_dict])[feature_names]
                        prob = model.predict_proba(input_df)[0][1]
                        
                        if prob < fraud_threshold:
                            result = "APPROVED"
                        elif prob < 0.7:
                            result = "OTP REQUIRED"
                        else:
                            result = "BLOCKED"
                        
                        results.append({
                            'ID': idx, 'Amount': row.get('Amount', 0),
                            'Probability': f"{prob:.2%}", 'Decision': result
                        })
                    
                    results_df = pd.DataFrame(results)
                    st.dataframe(results_df)
                    st.success(f"✅ {len(results)} transactions analyzed!")

# ============================================
# TAB 3: ANALYTICS DASHBOARD
# ============================================
with tab3:
    st.markdown("## Fraud Analytics Dashboard")
    
    stats = get_user_stats()
    if stats:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Transactions", stats.get('total_transactions', 0))
        with col2:
            st.metric("Fraud Detected", stats.get('fraud_detected', 0))
        with col3:
            st.metric("Fraud Rate", f"{stats.get('fraud_rate', 0)}%")
    
    st.markdown("---")
    st.markdown("### 📊 Device & Location Info")
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"**Device ID:** {get_device_id()[:20]}...")
    with col2:
        st.info(f"**Registered Location:** {st.session_state.user_info.get('location', 'Unknown')}")

# ============================================
# TAB 4: TRANSACTION HISTORY
# ============================================
with tab4:
    st.markdown("## Transaction History")
    
    if st.button("🔄 Refresh History"):
        st.rerun()
    
    transactions = get_user_transactions()
    if transactions:
        st.success(f"✅ {len(transactions)} transactions found")
        df = pd.DataFrame(transactions)
        display_cols = ['amount', 'finalRiskScore', 'decision', 'result', 'createdAt']
        available = [c for c in display_cols if c in df.columns]
        if available:
            st.dataframe(df[available], use_container_width=True)
    else:
        st.info("No transactions found. Make your first transaction!")