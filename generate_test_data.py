import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

# ============================================
# GENERATE TEST TRANSACTIONS
# ============================================

n_transactions = 500

# Feature names from the model
feature_names = ['V1', 'V2', 'V3', 'V4', 'V5', 'V6', 'V7', 'V8', 'V9', 'V10', 'V11', 'Amount', 'Time']

# Generate data
data = []

# Define fraud patterns
fraud_scenarios = [
    # Scenario 1: High amount fraud
    {'amount_range': (2000, 10000), 'v_pattern': 'high', 'weight': 0.3},
    # Scenario 2: Multiple small transactions
    {'amount_range': (50, 300), 'v_pattern': 'medium', 'weight': 0.25},
    # Scenario 3: International fraud
    {'amount_range': (500, 5000), 'v_pattern': 'high', 'weight': 0.2},
    # Scenario 4: Unusual hour fraud (3-5 AM)
    {'amount_range': (100, 2000), 'v_pattern': 'medium', 'weight': 0.15},
    # Scenario 5: Rapid succession
    {'amount_range': (10, 500), 'v_pattern': 'low', 'weight': 0.1}
]

for i in range(n_transactions):
    # Determine if fraud (15% fraud rate)
    is_fraud = 1 if random.random() < 0.15 else 0
    
    # Generate features based on type
    if is_fraud == 1:
        # Fraudulent transaction
        scenario = random.choices(
            fraud_scenarios, 
            weights=[s['weight'] for s in fraud_scenarios]
        )[0]
        
        # Amount
        amount = random.uniform(scenario['amount_range'][0], scenario['amount_range'][1])
        
        # V features (fraud patterns)
        if scenario['v_pattern'] == 'high':
            v1 = random.uniform(2.5, 5.0)
            v2 = random.uniform(2.0, 4.5)
            v3 = random.uniform(2.0, 5.0)
            v4 = random.uniform(1.5, 4.0)
        elif scenario['v_pattern'] == 'medium':
            v1 = random.uniform(1.0, 3.5)
            v2 = random.uniform(0.5, 3.0)
            v3 = random.uniform(1.0, 3.5)
            v4 = random.uniform(0.5, 2.5)
        else:
            v1 = random.uniform(-1.0, 1.5)
            v2 = random.uniform(-0.5, 1.5)
            v3 = random.uniform(-1.0, 1.5)
            v4 = random.uniform(-0.5, 1.0)
        
        # Time (unusual hours for fraud)
        if scenario['amount_range'][0] > 1000:
            hour = random.choice([1, 2, 3, 4, 5, 22, 23, 0])
        else:
            hour = random.randint(0, 23)
        
        time_seconds = hour * 3600 + random.randint(0, 3600)
        
    else:
        # Normal transaction
        amount = random.lognormvariate(4.0, 1.0)  # Most transactions under $500
        amount = min(amount, 2000)  # Cap at $2000 for normal
        
        # V features (normal patterns centered around 0)
        v1 = random.gauss(0, 1.0)
        v2 = random.gauss(0, 0.8)
        v3 = random.gauss(0, 1.2)
        v4 = random.gauss(0, 0.9)
        
        # Normal business hours mostly
        hour = random.choices(
            list(range(24)),
            weights=[1,1,1,2,3,5,8,12,15,18,20,20,18,15,12,10,8,8,10,12,10,8,5,3],
            k=1
        )[0]
        
        time_seconds = hour * 3600 + random.randint(0, 3600)
    
    # Generate remaining V features
    if is_fraud == 1:
        v5 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
        v6 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
        v7 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
        v8 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
        v9 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
        v10 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
        v11 = random.uniform(-2.0, 2.0) + random.gauss(0, 0.5)
    else:
        v5 = random.gauss(0, 1.0)
        v6 = random.gauss(0, 1.0)
        v7 = random.gauss(0, 1.0)
        v8 = random.gauss(0, 1.0)
        v9 = random.gauss(0, 1.0)
        v10 = random.gauss(0, 1.0)
        v11 = random.gauss(0, 1.0)
    
    # Round to reasonable precision
    data.append({
        'V1': round(v1, 6),
        'V2': round(v2, 6),
        'V3': round(v3, 6),
        'V4': round(v4, 6),
        'V5': round(v5, 6),
        'V6': round(v6, 6),
        'V7': round(v7, 6),
        'V8': round(v8, 6),
        'V9': round(v9, 6),
        'V10': round(v10, 6),
        'V11': round(v11, 6),
        'Amount': round(amount, 2),
        'Time': time_seconds,
        'Class': is_fraud  # 0=normal, 1=fraud (for testing)
    })

# Create DataFrame
df = pd.DataFrame(data)

# ============================================
# ADD EXTRA COLUMNS FOR DETAILED TESTING
# ============================================

# Location data
locations = ['India', 'USA', 'UK', 'Canada', 'Australia', 'Germany', 'France', 'Japan', 'UAE', 'Singapore']
home_country = 'India'

df['Transaction_Location'] = [random.choice(locations) for _ in range(n_transactions)]
df['Is_International'] = (df['Transaction_Location'] != home_country).astype(int)

# Time of day
df['Hour'] = (df['Time'] // 3600).astype(int)
df['Minute'] = ((df['Time'] % 3600) // 60).astype(int)

# Transaction velocity (simulate multiple transactions in short time)
df['Transactions_Last_Hour'] = 1  # Base value
for i in range(len(df)):
    if i > 0 and abs(df.loc[i, 'Time'] - df.loc[i-1, 'Time']) < 3600:
        df.loc[i, 'Transactions_Last_Hour'] = df.loc[i-1, 'Transactions_Last_Hour'] + 1
    else:
        df.loc[i, 'Transactions_Last_Hour'] = random.randint(1, 5)

# Device ID (simulate different devices)
devices = ['mobile_iphone', 'mobile_android', 'desktop_windows', 'desktop_mac', 'tablet_ipad']
df['Device_ID'] = [random.choice(devices) for _ in range(n_transactions)]

# Timestamp
start_date = datetime(2024, 1, 1)
timestamps = [start_date + timedelta(seconds=random.randint(0, 90*24*3600)) for _ in range(n_transactions)]
df['Transaction_Date'] = timestamps

# ============================================
# SAVE TO CSV
# ============================================

# Save main features for model
df[feature_names].to_csv('test_transactions.csv', index=False)
print(f"✅ Created 'test_transactions.csv' with {n_transactions} transactions")
print(f"   - {df['Class'].sum()} fraudulent transactions")
print(f"   - {n_transactions - df['Class'].sum()} normal transactions")

# Save full dataset with labels for validation
df.to_csv('test_transactions_with_labels.csv', index=False)
print(f"✅ Created 'test_transactions_with_labels.csv' with full details")

# ============================================
# CREATE EDGE CASE TEST FILE
# ============================================

edge_cases = pd.DataFrame({
    'V1': [0, 5.0, -5.0, 3.5, 0, 4.2, 1.5, 2.8, 0, 3.9],
    'V2': [0, 4.5, -4.5, 3.0, 0, 3.8, 1.2, 2.5, 0, 3.5],
    'V3': [0, 5.0, -5.0, 4.0, 0, 4.5, 1.8, 3.0, 0, 4.1],
    'V4': [0, 4.0, -4.0, 2.5, 0, 3.5, 1.0, 2.2, 0, 3.2],
    'V5': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'V6': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'V7': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'V8': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'V9': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'V10': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'V11': [0, 3.0, -3.0, 2.0, 0, 2.8, 0.8, 1.8, 0, 2.5],
    'Amount': [100, 5000, 50, 2500, 500, 10000, 200, 3000, 1000, 7500],
    'Time': [43200, 10800, 75600, 3600, 50400, 18000, 64800, 9000, 54000, 25200],
    'Scenario': [
        'Normal Transaction',
        'High Risk - All High Values',
        'Negative Pattern',
        'Medium-High Risk',
        'Normal Mid Amount',
        'Extreme High Amount',
        'Low Risk',
        'High Amount Medium Risk',
        'Normal Average',
        'Very High Risk'
    ]
})

edge_cases[feature_names].to_csv('edge_case_transactions.csv', index=False)
print(f"✅ Created 'edge_case_transactions.csv' with {len(edge_cases)} edge cases")

# ============================================
# DISPLAY STATISTICS
# ============================================
print("\n" + "="*50)
print("📊 DATASET STATISTICS")
print("="*50)
print(f"\n💰 Amount Statistics:")
print(f"   Min: ${df['Amount'].min():.2f}")
print(f"   Max: ${df['Amount'].max():.2f}")
print(f"   Mean: ${df['Amount'].mean():.2f}")
print(f"   Median: ${df['Amount'].median():.2f}")

print(f"\n📍 Location Distribution:")
print(df['Transaction_Location'].value_counts().head())

print(f"\n🕐 Hour Distribution:")
print(df['Hour'].value_counts().sort_index().head(10))

print(f"\n🔍 Fraud vs Normal:")
print(df['Class'].value_counts())
print(f"   Fraud Rate: {(df['Class'].sum() / len(df)) * 100:.1f}%")

print("\n✅ CSV files ready for testing!")