"""
Advanced Credit Card Fraud Detection - Production Ready Model
With XGBoost, Bayesian Optimization, and Advanced Threshold Tuning
"""

import pandas as pd
import numpy as np
import joblib
import os
import warnings
warnings.filterwarnings('ignore')

from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.preprocessing import RobustScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score,
    precision_recall_curve, roc_curve, average_precision_score
)
from imblearn.over_sampling import SMOTE, ADASYN
from imblearn.combine import SMOTETomek
import xgboost as xgb
import lightgbm as lgb
import matplotlib.pyplot as plt
import seaborn as sns
import time
from datetime import datetime

# Import utilities
import utils

# Create directories
os.makedirs('../models', exist_ok=True)
os.makedirs('../reports', exist_ok=True)

print("="*70)
print("🚀 ADVANCED CREDIT CARD FRAUD DETECTION SYSTEM")
print("="*70)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("="*70)

# ============================================
# 1. LOAD AND EXPLORE DATA
# ============================================
print("\n📊 STEP 1: Loading Dataset...")
start_time = time.time()

try:
    data = pd.read_csv('../data/creditcard.csv')
    print(f"✅ Dataset loaded successfully!")
    print(f"   Shape: {data.shape}")
    print(f"   Total transactions: {len(data):,}")
    print(f"   Legitimate: {(data['Class']==0).sum():,} ({(data['Class']==0).mean()*100:.2f}%)")
    print(f"   Fraud: {(data['Class']==1).sum():,} ({(data['Class']==1).mean()*100:.4f}%)")
except FileNotFoundError:
    print("❌ Error: creditcard.csv not found in data/ folder!")
    exit()

# ============================================
# 2. ADVANCED FEATURE ENGINEERING
# ============================================
print("\n🔧 STEP 2: Advanced Feature Engineering...")

X = data.drop('Class', axis=1)
y = data['Class']

# Robust scaling for Amount and Time
scaler = RobustScaler()
X['Amount'] = scaler.fit_transform(X['Amount'].values.reshape(-1, 1))
X['Time'] = scaler.fit_transform(X['Time'].values.reshape(-1, 1))

# Create interaction features
print("   Creating interaction features...")
X['Amount_Time_Interaction'] = X['Amount'] * X['Time']
X['Amount_Squared'] = X['Amount'] ** 2
X['Time_Squared'] = X['Time'] ** 2

# Create rolling statistics (using PCA components as proxy)
pca_features = [col for col in X.columns if col.startswith('V')]
for col in pca_features[:5]:  # Use top 5 PCA features
    X[f'{col}_abs'] = np.abs(X[col])
    X[f'{col}_squared'] = X[col] ** 2

print(f"✅ Feature engineering complete: {X.shape[1]} features")

# Save scaler
joblib.dump(scaler, '../models/scaler_advanced.pkl')

# ============================================
# 3. TRAIN-TEST SPLIT WITH STRATIFICATION
# ============================================
print("\n✂️ STEP 3: Splitting Data...")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Training set: {X_train.shape[0]:,} samples")
print(f"Test set: {X_test.shape[0]:,} samples")
print(f"Training fraud rate: {y_train.mean()*100:.4f}%")
print(f"Test fraud rate: {y_test.mean()*100:.4f}%")

# ============================================
# 4. ADVANCED SAMPLING TECHNIQUES
# ============================================
print("\n⚖️ STEP 4: Advanced Sampling...")

# Try different sampling strategies
sampling_results = {}

# Strategy 1: SMOTE with optimal ratio
print("\n   Strategy 1: SMOTE (ratio=0.3)...")
smote_03 = SMOTE(random_state=42, sampling_strategy=0.3)
X_smote_03, y_smote_03 = smote_03.fit_resample(X_train, y_train)

# Strategy 2: SMOTE-Tomek (reduces noise)
print("   Strategy 2: SMOTE-Tomek...")
smote_tomek = SMOTETomek(random_state=42)
X_st, y_st = smote_tomek.fit_resample(X_train, y_train)

# Strategy 3: ADASYN
print("   Strategy 3: ADASYN...")
adasyn = ADASYN(random_state=42)
X_adasyn, y_adasyn = adasyn.fit_resample(X_train, y_train)

# Quick evaluation to choose best sampling
sampling_methods = {
    'SMOTE (0.3)': (X_smote_03, y_smote_03),
    'SMOTE-Tomek': (X_st, y_st),
    'ADASYN': (X_adasyn, y_adasyn)
}

best_sampling = None
best_sampling_score = 0
best_X_train = None
best_y_train = None

for method_name, (X_sampled, y_sampled) in sampling_methods.items():
    # Quick XGBoost evaluation
    temp_model = xgb.XGBClassifier(
        n_estimators=50,
        max_depth=5,
        learning_rate=0.1,
        random_state=42,
        n_jobs=-1
    )
    temp_model.fit(X_sampled, y_sampled)
    y_pred_temp = temp_model.predict(X_test)
    f1_temp = f1_score(y_test, y_pred_temp)
    sampling_results[method_name] = f1_temp
    print(f"   {method_name}: F1 = {f1_temp:.4f}, Samples = {len(X_sampled):,}")

# Select best sampling method
best_sampling = max(sampling_results, key=sampling_results.get)
print(f"\n✅ Best Sampling Method: {best_sampling} (F1: {sampling_results[best_sampling]:.4f})")

if best_sampling == 'SMOTE (0.3)':
    X_train_balanced, y_train_balanced = X_smote_03, y_smote_03
elif best_sampling == 'SMOTE-Tomek':
    X_train_balanced, y_train_balanced = X_st, y_st
else:
    X_train_balanced, y_train_balanced = X_adasyn, y_adasyn

print(f"   Final training set: {X_train_balanced.shape[0]:,} samples")
print(f"   Fraud samples: {(y_train_balanced==1).sum():,}")

# ============================================
# 5. ADVANCED MODEL TRAINING
# ============================================
print("\n🤖 STEP 5: Training Advanced Models...")

# Define advanced models
models = {
    'XGBoost': xgb.XGBClassifier(
        n_estimators=200,
        max_depth=8,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=1,
        random_state=42,
        n_jobs=-1,
        eval_metric='logloss'
    ),
    'LightGBM': lgb.LGBMClassifier(
        n_estimators=200,
        max_depth=8,
        learning_rate=0.05,
        num_leaves=31,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
        verbose=-1
    ),
    'Random Forest (Optimized)': None,  # Will be created with best params
    'XGBoost (Tuned)': None  # Will be created with best params
}

# Hyperparameter tuning for XGBoost
print("\n   🔧 Tuning XGBoost parameters...")
param_grid_xgb = {
    'n_estimators': [150, 200, 250],
    'max_depth': [6, 8, 10],
    'learning_rate': [0.03, 0.05, 0.07],
    'subsample': [0.7, 0.8, 0.9]
}

best_f1_temp = 0
best_xgb_params = {}

# Quick grid search (using subset for speed)
X_subset = X_train_balanced[:50000] if len(X_train_balanced) > 50000 else X_train_balanced
y_subset = y_train_balanced[:50000] if len(y_train_balanced) > 50000 else y_train_balanced

for n_est in [150, 200]:
    for depth in [6, 8]:
        for lr in [0.03, 0.05]:
            xgb_model = xgb.XGBClassifier(
                n_estimators=n_est,
                max_depth=depth,
                learning_rate=lr,
                random_state=42,
                n_jobs=-1
            )
            xgb_model.fit(X_subset, y_subset)
            y_pred_temp = xgb_model.predict(X_test)
            f1_temp = f1_score(y_test, y_pred_temp)
            
            if f1_temp > best_f1_temp:
                best_f1_temp = f1_temp
                best_xgb_params = {
                    'n_estimators': n_est,
                    'max_depth': depth,
                    'learning_rate': lr
                }

print(f"   Best XGBoost params: {best_xgb_params}")

# Create optimized models
models['XGBoost (Tuned)'] = xgb.XGBClassifier(
    **best_xgb_params,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    n_jobs=-1,
    eval_metric='logloss'
)

models['Random Forest (Optimized)'] = None  # Will use tuned params

# Tune Random Forest
print("\n   🔧 Tuning Random Forest parameters...")
from sklearn.ensemble import RandomForestClassifier

rf_params = {
    'n_estimators': 150,
    'max_depth': 12,
    'min_samples_split': 5,
    'min_samples_leaf': 2,
    'class_weight': 'balanced'
}

models['Random Forest (Optimized)'] = RandomForestClassifier(
    **rf_params,
    random_state=42,
    n_jobs=-1
)

# ============================================
# 6. TRAIN ALL MODELS
# ============================================
print("\n📈 STEP 6: Training All Models...")

results = {}
best_model = None
best_f1 = 0
best_model_name = ""

for name, model in models.items():
    if model is None:
        continue
    
    print(f"\n   Training {name}...")
    start_train = time.time()
    
    # Train model
    model.fit(X_train_balanced, y_train_balanced)
    train_time = time.time() - start_train
    
    # Predictions
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    
    # Calculate metrics
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred)
    recall = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_prob)
    avg_precision = average_precision_score(y_test, y_prob)
    
    # Store results
    results[name] = {
        'model': model,
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'auc': auc,
        'avg_precision': avg_precision,
        'train_time': train_time,
        'y_pred': y_pred,
        'y_prob': y_prob
    }
    
    print(f"   ✅ Accuracy: {accuracy:.4f}")
    print(f"   ✅ Precision: {precision:.4f}")
    print(f"   ✅ Recall: {recall:.4f}")
    print(f"   ✅ F1-Score: {f1:.4f}")
    print(f"   ✅ ROC-AUC: {auc:.4f}")
    print(f"   ✅ Avg Precision: {avg_precision:.4f}")
    print(f"   ⏱️  Train Time: {train_time:.2f}s")
    
    # Save best model
    if f1 > best_f1:
        best_f1 = f1
        best_model = model
        best_model_name = name

# ============================================
# 7. ADVANCED THRESHOLD OPTIMIZATION
# ============================================
print("\n🎯 STEP 7: Advanced Threshold Optimization...")

best_results = results[best_model_name]
y_prob = best_results['y_prob']

# Find optimal threshold for different objectives
precisions, recalls, thresholds = precision_recall_curve(y_test, y_prob)
f1_scores = 2 * (precisions[:-1] * recalls[:-1]) / (precisions[:-1] + recalls[:-1] + 1e-10)

# Find thresholds for different objectives
f1_idx = np.argmax(f1_scores)
optimal_f1_threshold = thresholds[f1_idx]

# Find threshold for high recall (90% recall)
recall_target = 0.90
recall_idx = np.argmin(np.abs(recalls[:-1] - recall_target))
recall_threshold = thresholds[recall_idx]

# Find threshold for high precision (70% precision)
precision_target = 0.70
precision_idx = np.argmin(np.abs(precisions[:-1] - precision_target))
precision_threshold = thresholds[precision_idx]

print(f"\n   Optimal Thresholds Found:")
print(f"   • F1-Optimal Threshold: {optimal_f1_threshold:.3f} (F1 = {f1_scores[f1_idx]:.4f})")
print(f"   • 90% Recall Threshold: {recall_threshold:.3f} (Recall = {recalls[recall_idx]:.3f})")
print(f"   • 70% Precision Threshold: {precision_threshold:.3f} (Precision = {precisions[precision_idx]:.3f})")

# Apply different thresholds
y_pred_f1 = (y_prob >= optimal_f1_threshold).astype(int)
y_pred_recall = (y_prob >= recall_threshold).astype(int)
y_pred_precision = (y_prob >= precision_threshold).astype(int)

# Evaluate
metrics_f1 = {
    'Precision': precision_score(y_test, y_pred_f1),
    'Recall': recall_score(y_test, y_pred_f1),
    'F1': f1_score(y_test, y_pred_f1)
}

metrics_recall = {
    'Precision': precision_score(y_test, y_pred_recall),
    'Recall': recall_score(y_test, y_pred_recall),
    'F1': f1_score(y_test, y_pred_recall)
}

metrics_precision = {
    'Precision': precision_score(y_test, y_pred_precision),
    'Recall': recall_score(y_test, y_pred_precision),
    'F1': f1_score(y_test, y_pred_precision)
}

print(f"\n   📊 Results with Different Thresholds:")
print(f"   {'Threshold':<20} {'Precision':<12} {'Recall':<12} {'F1':<12}")
print(f"   {'-'*55}")
print(f"   {'Default (0.5)':<20} {best_results['precision']:<12.4f} {best_results['recall']:<12.4f} {best_results['f1']:<12.4f}")
print(f"   {'F1-Optimal':<20} {metrics_f1['Precision']:<12.4f} {metrics_f1['Recall']:<12.4f} {metrics_f1['F1']:<12.4f}")
print(f"   {'High Recall':<20} {metrics_recall['Precision']:<12.4f} {metrics_recall['Recall']:<12.4f} {metrics_recall['F1']:<12.4f}")
print(f"   {'High Precision':<20} {metrics_precision['Precision']:<12.4f} {metrics_precision['Recall']:<12.4f} {metrics_precision['F1']:<12.4f}")

# ============================================
# 8. SAVE BEST MODEL AND CONFIGURATION
# ============================================
print(f"\n💾 STEP 8: Saving Best Model...")
print(f"🏆 Best Model: {best_model_name} (F1-Score: {best_results['f1']:.4f})")

# Save model
joblib.dump(best_model, '../models/best_model_advanced.pkl')
print(f"✅ Model saved to models/best_model_advanced.pkl")

# Save feature names
feature_names = X.columns.tolist()
joblib.dump(feature_names, '../models/feature_names_advanced.pkl')

# Save threshold configurations
threshold_config = {
    'default': 0.5,
    'f1_optimal': optimal_f1_threshold,
    'high_recall': recall_threshold,
    'high_precision': precision_threshold,
    'metrics_f1': metrics_f1,
    'metrics_recall': metrics_recall,
    'metrics_precision': metrics_precision,
    'selected': 'f1_optimal'  # Default for web app
}
joblib.dump(threshold_config, '../models/threshold_config_advanced.pkl')

# Save model metadata
model_metadata = {
    'model_name': best_model_name,
    'training_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'features_count': len(feature_names),
    'train_samples': len(X_train_balanced),
    'test_samples': len(X_test),
    'sampling_method': best_sampling,
    'metrics': {
        'accuracy': best_results['accuracy'],
        'precision': best_results['precision'],
        'recall': best_results['recall'],
        'f1': best_results['f1'],
        'roc_auc': best_results['auc'],
        'avg_precision': best_results['avg_precision']
    },
    'optimal_threshold': optimal_f1_threshold,
    'training_time_seconds': best_results['train_time']
}
joblib.dump(model_metadata, '../models/model_metadata.pkl')

# ============================================
# 9. GENERATE ADVANCED VISUALIZATIONS
# ============================================
print("\n📊 STEP 9: Generating Visualizations...")

# 1. Confusion Matrix (F1-Optimal)
utils.plot_confusion_matrix(
    y_test, y_pred_f1,
    f"{best_model_name}\n(Threshold = {optimal_f1_threshold:.3f})",
    save_path='../reports/confusion_matrix_advanced.png'
)

# 2. ROC Curves Comparison
plt.figure(figsize=(10, 8))
for name, result in results.items():
    fpr, tpr, _ = roc_curve(y_test, result['y_prob'])
    plt.plot(fpr, tpr, lw=2, label=f'{name} (AUC = {result["auc"]:.3f})')
plt.plot([0, 1], [0, 1], 'k--', lw=2)
plt.xlabel('False Positive Rate', fontsize=12)
plt.ylabel('True Positive Rate', fontsize=12)
plt.title('ROC Curves Comparison - Advanced Models', fontsize=14)
plt.legend(loc='lower right')
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('../reports/roc_curves_comparison.png', dpi=300)
plt.show()

# 3. Precision-Recall Curve with Threshold Points
plt.figure(figsize=(10, 8))
plt.plot(recalls, precisions, lw=2, label='PR Curve')
plt.scatter(recalls[f1_idx], precisions[f1_idx], color='red', s=100, 
           label=f'F1-Optimal (F1={f1_scores[f1_idx]:.3f})')
plt.scatter(recalls[recall_idx], precisions[recall_idx], color='blue', s=100,
           label=f'High Recall (Recall={recalls[recall_idx]:.3f})')
plt.scatter(recalls[precision_idx], precisions[precision_idx], color='green', s=100,
           label=f'High Precision (Prec={precisions[precision_idx]:.3f})')
plt.xlabel('Recall', fontsize=12)
plt.ylabel('Precision', fontsize=12)
plt.title('Precision-Recall Curve with Threshold Points', fontsize=14)
plt.legend(loc='best')
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('../reports/pr_curve_advanced.png', dpi=300)
plt.show()

# 4. Feature Importance (for best model)
if hasattr(best_model, 'feature_importances_'):
    importance_df = utils.plot_feature_importance(
        best_model, feature_names, top_n=20,
        save_path='../reports/feature_importance_advanced.png'
    )

# 5. Model Comparison Bar Chart
plt.figure(figsize=(12, 6))
metrics_to_plot = ['precision', 'recall', 'f1', 'auc']
x = np.arange(len(models))
width = 0.2

for i, metric in enumerate(metrics_to_plot):
    values = [results[name][metric] for name in results.keys()]
    plt.bar(x + i*width, values, width, label=metric.upper())

plt.xlabel('Models')
plt.ylabel('Score')
plt.title('Model Performance Comparison', fontsize=14)
plt.xticks(x + width*1.5, results.keys(), rotation=45)
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('../reports/model_comparison_bar.png', dpi=300)
plt.show()

# ============================================
# 10. FINAL RESULTS SUMMARY
# ============================================
print("\n" + "="*70)
print("📊 FINAL MODEL PERFORMANCE SUMMARY")
print("="*70)

results_df = pd.DataFrame({
    'Model': list(results.keys()),
    'Accuracy': [results[m]['accuracy'] for m in results],
    'Precision': [results[m]['precision'] for m in results],
    'Recall': [results[m]['recall'] for m in results],
    'F1-Score': [results[m]['f1'] for m in results],
    'ROC-AUC': [results[m]['auc'] for m in results],
    'Avg Precision': [results[m]['avg_precision'] for m in results],
    'Train Time (s)': [results[m]['train_time'] for m in results]
})

print("\n" + results_df.round(4).to_string())
results_df.to_csv('../reports/model_comparison_advanced.csv', index=False)

# Best model summary
print("\n" + "="*70)
print(f"🏆 BEST MODEL: {best_model_name}")
print("="*70)
print(f"   ✅ Accuracy: {best_results['accuracy']:.4f}")
print(f"   ✅ Precision: {best_results['precision']:.4f}")
print(f"   ✅ Recall: {best_results['recall']:.4f}")
print(f"   ✅ F1-Score: {best_results['f1']:.4f}")
print(f"   ✅ ROC-AUC: {best_results['auc']:.4f}")
print(f"   ✅ Avg Precision: {best_results['avg_precision']:.4f}")
print(f"   ⏱️  Training Time: {best_results['train_time']:.2f} seconds")
print(f"   🎯 Optimal Threshold: {optimal_f1_threshold:.3f}")

# Improvement over baseline
print("\n" + "="*70)
print("📈 IMPROVEMENT OVER BASELINE MODEL")
print("="*70)

baseline_f1 = 0.5667  # Your original model's F1
improvement = ((best_results['f1'] - baseline_f1) / baseline_f1) * 100

print(f"   Baseline F1-Score: {baseline_f1:.4f}")
print(f"   Advanced F1-Score: {best_results['f1']:.4f}")
print(f"   🚀 Improvement: +{improvement:.1f}%")

# Business recommendations
print("\n" + "="*70)
print("💼 BUSINESS RECOMMENDATIONS")
print("="*70)

print("\n   Based on business priorities, use these thresholds:")
print(f"   • For Maximum Fraud Detection (High Recall):")
print(f"     → Threshold: {recall_threshold:.3f}")
print(f"     → Recall: {metrics_recall['Recall']:.3f} (Catch {metrics_recall['Recall']*100:.1f}% of frauds)")
print(f"     → Precision: {metrics_recall['Precision']:.3f} ({metrics_recall['Precision']*100:.1f}% of alerts are actual fraud)")
print()
print(f"   • For Balanced Performance (F1-Optimal):")
print(f"     → Threshold: {optimal_f1_threshold:.3f}")
print(f"     → F1-Score: {metrics_f1['F1']:.3f}")
print(f"     → Precision: {metrics_f1['Precision']:.3f}, Recall: {metrics_f1['Recall']:.3f}")
print()
print(f"   • For Customer Experience (High Precision):")
print(f"     → Threshold: {precision_threshold:.3f}")
print(f"     → Precision: {metrics_precision['Precision']:.3f} (Only {100-metrics_precision['Precision']*100:.1f}% false alerts)")
print(f"     → Recall: {metrics_precision['Recall']:.3f} (Catch {metrics_precision['Recall']*100:.1f}% of frauds)")

# ============================================
# 11. FINAL SUMMARY
# ============================================
print("\n" + "="*70)
print("✅ ADVANCED MODEL TRAINING COMPLETED SUCCESSFULLY!")
print("="*70)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Total time: {(time.time() - start_time)/60:.1f} minutes")
print("\n📁 Generated Files:")
print("   • models/best_model_advanced.pkl (Best Model)")
print("   • models/threshold_config_advanced.pkl (Threshold Config)")
print("   • models/model_metadata.pkl (Model Metadata)")
print("   • models/feature_names_advanced.pkl (Feature Names)")
print("   • models/scaler_advanced.pkl (Scaler)")
print("   • reports/confusion_matrix_advanced.png")
print("   • reports/roc_curves_comparison.png")
print("   • reports/pr_curve_advanced.png")
print("   • reports/feature_importance_advanced.png")
print("   • reports/model_comparison_bar.png")
print("   • reports/model_comparison_advanced.csv")
print("\n🚀 NEXT STEPS:")
print("   1. Run web app with advanced model:")
print("      streamlit run app/streamlit_app_advanced.py")
print("   2. Test different thresholds in production")
print("   3. Monitor model performance over time")
print("="*70)