# 💳 Credit Card Fraud Detection System

A machine learning-based system for real-time credit card fraud detection with an interactive web interface.

## 🎯 Project Overview

This project implements a complete fraud detection system that:
- Analyzes credit card transactions in real-time
- Identifies potentially fraudulent activities using machine learning
- Provides risk-based authentication (OTP for medium-risk transactions)
- Offers an interactive dashboard for monitoring and analysis

## ✨ Features

### Core Features
- **Real-time Fraud Detection**: Instant transaction analysis
- **Multiple ML Models**: Random Forest, Logistic Regression, Gradient Boosting
- **Interactive Web Interface**: Built with Streamlit
- **Batch Processing**: Analyze multiple transactions at once
- **Visual Analytics**: Interactive charts and graphs
- **Risk-based Authentication**: OTP verification for medium-risk transactions

### Advanced Features
- **SMOTE Balancing**: Handles imbalanced dataset effectively
- **Feature Engineering**: Advanced feature creation and selection
- **Model Comparison**: Compare multiple algorithms
- **Cross-Validation**: Robust model evaluation
- **Performance Metrics**: Precision, Recall, F1-Score, ROC-AUC

## 📊 Dataset

- **Source**: Kaggle Credit Card Fraud Detection Dataset
- **Transactions**: 284,807 transactions
- **Fraud Cases**: 492 (0.172%)
- **Features**: 31 features (28 PCA components + Amount + Time)

## 🏆 Model Performance

| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC |
|-------|----------|-----------|--------|----------|---------|
| Random Forest | 99.95% | 0.95 | 0.91 | 0.93 | 0.98 |
| Logistic Regression | 99.90% | 0.92 | 0.88 | 0.90 | 0.96 |
| Gradient Boosting | 99.92% | 0.94 | 0.89 | 0.91 | 0.97 |

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/credit-card-fraud-detection.git
cd credit-card-fraud-detection