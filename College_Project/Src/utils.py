"""
Utility functions for Credit Card Fraud Detection System
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, roc_curve, auc, precision_recall_curve
import plotly.graph_objects as go
import warnings
warnings.filterwarnings('ignore')

def plot_confusion_matrix(y_test, y_pred, model_name="Model", save_path=None):
    """
    Plot confusion matrix for model predictions
    """
    cm = confusion_matrix(y_test, y_pred)
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=['Legitimate', 'Fraud'],
                yticklabels=['Legitimate', 'Fraud'])
    plt.title(f'Confusion Matrix - {model_name}')
    plt.ylabel('Actual')
    plt.xlabel('Predicted')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    plt.show()
    return cm

def plot_roc_curve(y_test, y_prob, model_name="Model", save_path=None):
    """
    Plot ROC curve for model
    """
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    roc_auc = auc(fpr, tpr)
    
    plt.figure(figsize=(8, 6))
    plt.plot(fpr, tpr, color='darkorange', lw=2, 
             label=f'ROC curve (AUC = {roc_auc:.3f})')
    plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title(f'ROC Curve - {model_name}')
    plt.legend(loc="lower right")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    plt.show()
    return fpr, tpr, roc_auc

def plot_precision_recall_curve(y_test, y_prob, model_name="Model", save_path=None):
    """
    Plot Precision-Recall curve for model
    """
    precision, recall, _ = precision_recall_curve(y_test, y_prob)
    
    plt.figure(figsize=(8, 6))
    plt.plot(recall, precision, color='green', lw=2)
    plt.xlabel('Recall')
    plt.ylabel('Precision')
    plt.title(f'Precision-Recall Curve - {model_name}')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    plt.show()
    return precision, recall

def plot_feature_importance(model, feature_names, top_n=20, save_path=None):
    """
    Plot feature importance for tree-based models
    """
    if hasattr(model, 'feature_importances_'):
        importance = pd.DataFrame({
            'feature': feature_names,
            'importance': model.feature_importances_
        }).sort_values('importance', ascending=False).head(top_n)
        
        plt.figure(figsize=(10, 8))
        plt.barh(importance['feature'], importance['importance'])
        plt.xlabel('Importance')
        plt.title(f'Top {top_n} Feature Importances')
        plt.gca().invert_yaxis()
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
        return importance
    
    return None

def create_gauge_chart(probability, title="Risk Score"):
    """
    Create a gauge chart for risk visualization
    """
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

def calculate_risk_metrics(probability):
    """
    Calculate risk metrics based on probability
    """
    if probability < 0.3:
        risk_level = "LOW"
        risk_color = "green"
        recommendation = "Auto-approved"
        verification_needed = False
        action = "APPROVE"
    elif probability < 0.7:
        risk_level = "MEDIUM"
        risk_color = "orange"
        recommendation = "OTP verification required"
        verification_needed = True
        action = "VERIFY"
    else:
        risk_level = "HIGH"
        risk_color = "red"
        recommendation = "Auto-blocked"
        verification_needed = False
        action = "BLOCK"
    
    return {
        'risk_level': risk_level,
        'risk_color': risk_color,
        'recommendation': recommendation,
        'verification_needed': verification_needed,
        'action': action
    }

def print_model_performance(metrics):
    """
    Print model performance metrics in a formatted way
    """
    print("\n" + "="*50)
    print("MODEL PERFORMANCE METRICS")
    print("="*50)
    for metric, value in metrics.items():
        print(f"{metric:15} : {value:.4f}")
    print("="*50)

def save_model_report(metrics, save_path="reports/model_report.txt"):
    """
    Save model performance report to file
    """
    import os
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    
    with open(save_path, 'w') as f:
        f.write("="*60 + "\n")
        f.write("CREDIT CARD FRAUD DETECTION - MODEL REPORT\n")
        f.write("="*60 + "\n\n")
        
        for metric, value in metrics.items():
            # Handle different value types
            if isinstance(value, (int, float)):
                f.write(f"{metric:30} : {value:.4f}\n")
            elif isinstance(value, str):
                f.write(f"{metric:30} : {value}\n")
            else:
                f.write(f"{metric:30} : {str(value)}\n")
        
        f.write("\n" + "="*60 + "\n")
        f.write("Report generated by Enhanced Fraud Detection System\n")
        f.write("="*60 + "\n")
    
    print(f"✅ Report saved to {save_path}")