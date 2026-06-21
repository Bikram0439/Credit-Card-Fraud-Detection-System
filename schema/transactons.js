const mongoose = require("mongoose");

const TransactionSchema = new mongoose.Schema({
  transaction_id: {
    type: String,
    required: true,
    unique: true,
  },
  amount: {
    type: Number,
    required: true,
    min: 0,
  },
  probability: {
    type: Number,
    required: true,
    min: 0,
    max: 1,
  },
  result: {
    type: String,
    required: true,
    enum: ["LEGITIMATE", "FRAUD", "FRAUD_VERIFIED", "FRAUD_BLOCKED"],
  },
  risk_level: {
    type: String,
    enum: ["LOW", "MEDIUM", "HIGH"],
    default: "LOW",
  },
  customerId: {
    type: String,
    index: true,
  },
  mobile: {
    type: String,
  },
  email: {
    type: String,
  },
  features: {
    type: Map,
    of: Number,
  },
  timestamp: {
    type: Date,
    default: Date.now,
  },
  createdAt: {
    type: Date,
    default: Date.now,
    index: true,
  },
});

// Indexes for performance
TransactionSchema.index({ customerId: 1, createdAt: -1 });
TransactionSchema.index({ result: 1, createdAt: -1 });
TransactionSchema.index({ probability: -1 });

module.exports = mongoose.model("Transaction", TransactionSchema);